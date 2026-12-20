"""Human-reviewed webcam repetitions -> training data and continuous evaluation.

Never infer truth from capture task names or model predictions. Source clips,
annotations, existing checkpoints and public participant splits are read-only.
"""
import argparse
from collections import Counter
import json
from pathlib import Path

import numpy as np

from .exercise_model import CLASSES, ExercisePredictor, load_training_data, validate_data
from .exercise_session import ExerciseSession, classify, frame_sequence
from .storage import digest, label_at, load_clip, read_json, safe_id, write_json


def clips(root):
    for meta_path in sorted(Path(root).rglob("meta.json")):
        path = meta_path.parent
        meta = read_json(meta_path)
        config = meta.get("config_snapshot")
        if not config:
            name = {"squat": "squat", "lunge": "lunge", "bilateral_arm_raise": "arm_raise"}.get(meta.get("exercise"))
            if not name:
                raise ValueError(f"Unsupported capture task: {path}")
            config = read_json(Path(__file__).resolve().parents[1] / "configs" / f"{name}.json")
        yield path, meta, config


def inventory(root):
    rows = []
    for path, meta, config in clips(root):
        row = dict(clip=str(path), participant=meta.get("participant_id"), task=meta.get("exercise"),
                   completed=meta.get("completed") is True, synthetic=bool(meta.get("synthetic")))
        try:
            _, _, ann = load_clip(path, config)
            reps = ann.get("repetitions", [])
            row.update(reviewed_repetitions=len(reps), usable_labels=sum(r["quality"] != "exclude" for r in reps),
                       evaluation_ranges=len(ann.get("evaluation_ranges", [])))
        except (ValueError, OSError, KeyError, TypeError) as exc:
            row["error"] = str(exc)
        rows.append(row)
    return dict(clips=len(rows), reviewed_repetitions=sum(r.get("reviewed_repetitions", 0) for r in rows),
                automatically_labeled=False, rows=rows)


def person_splits(path):
    source = read_json(path)
    if source.get("schema_version") != 1 or set(source.get("splits", {})) != {"train", "val", "test"}:
        raise ValueError("Expected schema_version=1 and explicit train/val/test participant lists")
    splits, assigned = {}, {}
    for part, people in source["splits"].items():
        if not isinstance(people, list):
            raise ValueError("Participant lists required")
        splits[part] = []
        for person in people:
            safe_id(person)
            if person in assigned:
                raise ValueError("Same person in multiple splits or duplicate ID")
            assigned[person] = part
            splits[part].append("webcam:"+person)
    return splits, assigned


def prepare(root, splits, output, base="data_external/exercise_v1"):
    out = Path(output)
    if out.exists():
        raise FileExistsError(out)
    mapping, assigned = person_splits(splits)
    public = load_training_data(base)
    if "webcam" in public["dataset"]:
        raise ValueError("--base must be the public dataset; rebuild all reviewed clips from source")
    rows, sequences, excluded, sources = [], [], [], []
    for path, meta, config in clips(root):
        if meta.get("synthetic") or meta.get("completed") is not True:
            excluded.append(dict(clip=str(path), reason="synthetic_or_incomplete")); continue
        _, frames, ann = load_clip(path, config)
        labels = [r for r in ann.get("repetitions", []) if r["quality"] != "exclude"]
        if not labels:
            excluded.append(dict(clip=str(path), reason="no_reviewed_repetitions")); continue
        person = safe_id(meta["participant_id"])
        if person not in assigned:
            raise ValueError(f"Explicit participant split missing: {person}")
        original = safe_id(meta["original_clip_id"])
        source = dict(clip=str(path), original_clip_id=original, participant=person,
                      meta_sha256=digest(path / "meta.json"), frames_sha256=digest(path / "frames.jsonl"),
                      annotations_sha256=digest(path / "annotations.json"),
                      collection_context=meta.get("collection_context", {}))
        sources.append(source)
        for number, rep in enumerate(ann.get("repetitions", [])):
            if rep["quality"] == "exclude":
                excluded.append(dict(clip=original, repetition=number, reason="human_exclude")); continue
            selected = [f for f in frames if rep["start"] <= f["timestamp_s"] <= rep["end"]]
            try:
                if not 1 <= rep["end"]-rep["start"] <= 13:
                    raise ValueError("duration")
                sequence = frame_sequence(selected)
            except ValueError as exc:
                excluded.append(dict(clip=original, repetition=number, reason=str(exc))); continue
            quality = {"correct": 1, "incorrect": 0, "uncertain": -1}[rep["quality"]]
            rows.append(dict(sample_id=f"webcam:{original}:{number}", dataset="webcam", person="webcam:"+person,
                             action=CLASSES.index(rep["exercise"]), quality=quality, split=assigned[person],
                             original_clip_id=original, start=rep["start"], end=rep["end"],
                             reviewer=rep["reviewer"], criteria=rep["criteria"], note=rep.get("note", "")))
            sequences.append(sequence)
    if not rows:
        raise ValueError("No usable human-reviewed webcam repetitions. Run inventory and review clips first.")
    import hashlib
    hashes = {}
    for name, sequence in zip(list(public["sample_id"])+[r["sample_id"] for r in rows],
                              list(public["sequences"])+sequences):
        sha = hashlib.sha256(np.round(sequence, 5).astype(np.float32).tobytes()).hexdigest()
        if sha in hashes:
            raise ValueError(f"Duplicate normalized repetition: {hashes[sha]} and {name}; inspect source/splits")
        hashes[sha] = name
    d = {"sequences": np.concatenate((public["sequences"], np.stack(sequences)))}
    for key in ("sample_id", "dataset", "person", "action", "quality", "split"):
        d[key] = np.concatenate((public[key], np.asarray([r[key] for r in rows])))
    validate_data(d, mapping)
    out.mkdir(parents=True)
    np.savez_compressed(out / "sequences.npz", **d)
    manifest = dict(format="fittory-reviewed-exercise-v1", classes=list(CLASSES),
                    sequences_sha256=digest(out / "sequences.npz"), base_sha256=digest(Path(base) / "sequences.npz"),
                    split_file_sha256=digest(splits), person_splits=mapping, webcam_samples=len(rows),
                    total_samples=len(d["action"]), rows=rows, sources=sources, exclusions=excluded,
                    quality_unknown_policy="action label used; quality -1 excluded from quality loss and metrics",
                    online_learning=False, commercial_use_allowed=False,
                    counts=dict(Counter(f'{r["split"]}/{CLASSES[r["action"]]}' for r in rows)))
    write_json(out / "manifest.json", manifest)
    return {k: v for k, v in manifest.items() if k not in ("rows", "sources")}


def match_completions(truth, predicted, tolerance=.8):
    """Ordered one-to-one matching; one nearby event cannot explain two reps."""
    truth, predicted = sorted(truth), sorted(predicted)
    i = j = 0
    errors = []
    while i < len(truth) and j < len(predicted):
        delta = predicted[j]-truth[i]
        if delta < -tolerance:
            j += 1
        elif delta > tolerance:
            i += 1
        else:
            errors.append(delta); i += 1; j += 1
    return dict(expected=len(truth), counted=len(predicted), matched=len(errors),
                false_counts=len(predicted)-len(errors), missed_counts=len(truth)-len(errors),
                absolute_count_error=abs(len(predicted)-len(truth)), timing_errors_s=errors,
                matching_tolerance_s=tolerance)


def evaluate(root, checkpoint, output):
    """Replay full clips; score counts ONLY in completely human-reviewed ranges."""
    out = Path(output)
    if out.exists():
        raise FileExistsError(out)
    predictor = ExercisePredictor(checkpoint)
    provenance = predictor.report
    used_people = set(provenance.get("training_person_ids", [])) | set(provenance.get("validation_person_ids", []))
    provenance_known = all(k in provenance for k in ("training_person_ids", "validation_person_ids"))
    confusion = np.zeros((3, 4), dtype=int)
    rows, continuous, skipped = [], [], []
    for path, meta, config in clips(root):
        if meta.get("synthetic") or meta.get("completed") is not True:
            skipped.append(dict(clip=str(path), reason="synthetic_or_incomplete")); continue
        _, frames, ann = load_clip(path, config)
        if not ann.get("repetitions") and not ann.get("evaluation_ranges"):
            skipped.append(dict(clip=str(path), reason="no_reviewed_labels")); continue
        if "webcam:"+meta["participant_id"] in used_people:
            raise ValueError(f"Evaluation person used for training/selection: {meta['participant_id']}")
        for rep in ann.get("repetitions", []):
            if rep["quality"] == "exclude":
                continue
            chosen = [f for f in frames if rep["start"] <= f["timestamp_s"] <= rep["end"]]
            error = None
            try:
                if not 1 <= rep["end"]-rep["start"] <= 13:
                    raise ValueError("duration")
                result = predictor.predict(frame_sequence(chosen))
                prediction = classify(result)
            except ValueError as exc:
                prediction, error = "unknown", str(exc)
            truth = CLASSES.index(rep["exercise"])
            confusion[truth, list(CLASSES+("unknown",)).index(prediction)] += 1
            rows.append(dict(clip=str(path), participant=meta["participant_id"], truth=rep["exercise"],
                             prediction=prediction, start=rep["start"], end=rep["end"], input_error=error))
        if not ann.get("evaluation_ranges") or meta["exercise"] not in ("squat", "lunge"):
            continue
        # Restart the scene after target=100 if needed, without imposing a
        # mission completion cap on long evaluation clips.
        session = ExerciseSession(predictor, exercise=meta["exercise"], target=100)
        accepted = []
        last_event = 0
        for frame in frames:
            if session.stage == "complete":
                session.target += 100
                session.stage = "active"
            state = session.step(frame)
            for event in state["events"]:
                if event["sequence"] > last_event and event["type"] == "repetition_accepted":
                    accepted.append(event["timestamp_s"])
            last_event = state["last_event_sequence"]
        for region in ann["evaluation_ranges"]:
            lo, hi = region["start"], region["end"]
            if label_at(ann, lo) != "ready" or label_at(ann, hi-1e-6) != "ready":
                raise ValueError("Count evaluation ranges must start/end in reviewed ready pose")
            truth = [t for t in ann["rep_ends"] if lo <= t < hi]
            pred = [t for t in accepted if lo <= t < hi]
            continuous.append(dict(clip=str(path), participant=meta["participant_id"], exercise=meta["exercise"],
                                   start=lo, end=hi, **match_completions(truth, pred)))
    n = int(confusion.sum())
    report = dict(checkpoint_sha256=digest(checkpoint), format=predictor.format,
                  reviewed_repetitions=n, confusion=confusion.tolist(), rows_truth=list(CLASSES),
                  columns_prediction=list(CLASSES)+["unknown"],
                  classification_accuracy=float(np.trace(confusion[:, :3])/n) if n else None,
                  repetition_results=rows, continuous_ranges=continuous, skipped=skipped,
                  count_evaluation_status="reviewed" if continuous else "not_evaluated_no_reviewed_ranges",
                  count_totals={key: sum(r[key] for r in continuous) for key in
                                ("expected", "counted", "matched", "false_counts", "missed_counts")},
                  participant_independence="checked_against_training_and_validation" if provenance_known else "unknown_legacy_checkpoint",
                  webcam_accuracy_validated=False,
                  limitation="Recorded landmark replay, not live camera/FPS validation. Use people excluded from training; old checkpoints may lack person provenance.")
    write_json(out, report)
    return {k: v for k, v in report.items() if k != "repetition_results"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("inventory"); p.add_argument("--root", default="data/collection")
    p = sub.add_parser("prepare"); p.add_argument("--root", default="data/collection")
    p.add_argument("--splits", required=True); p.add_argument("--output", required=True)
    p.add_argument("--base", default="data_external/exercise_v1")
    p = sub.add_parser("evaluate"); p.add_argument("--root", default="data/collection")
    p.add_argument("--checkpoint", default="runs/exercise_v1/model.pt"); p.add_argument("--output", required=True)
    args = vars(parser.parse_args()); command = args.pop("command")
    print(json.dumps(dict(inventory=inventory, prepare=prepare, evaluate=evaluate)[command](**args), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
