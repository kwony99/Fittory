import csv
import json
from pathlib import Path
import numpy as np
from .inference import Recognizer
from .model import load_checkpoint
from .postprocess import CycleCounter
from .storage import load_clip, label_at, write_json, digest
from .split import verify_manifest
from .metrics import classification_metrics, timing_summary
from .collection import runtime_versions


def continuous_metrics(frames, annotations, results, config):
    reports = []
    for region in annotations.get("evaluation_ranges", []):
        lo, hi = region["start"], region["end"]
        # Fully completed cycles only; start/end in the rest phase to avoid partial-cycle ambiguity.
        rest = config["counter"]["cycle"][0]
        if label_at(annotations, lo) != rest or label_at(annotations, hi - 1e-6) != rest:
            raise ValueError("Each continuous evaluation range must start and end in ready/rest")
        selected = [r for r in results if lo <= r["timestamp_s"] < hi]
        counter = CycleCounter(config)
        for r in selected:
            counter.update(r["timestamp_s"], r["phase"])
        truth_reps = sum(lo <= t < hi for t in annotations.get("rep_ends", []))
        expected = []
        segments = annotations["segments"]
        for prev, s in zip(segments, segments[1:]):
            if lo < s["start"] < hi and abs(prev["end"] - s["start"]) < 1e-8 and prev["label"] != s["label"]:
                expected.append((s["start"], s["label"], min(s["end"], hi)))
        events = [(r["timestamp_s"], r["phase"]) for prev, r in zip(selected, selected[1:])
                  if prev["phase"] != r["phase"] and r["phase"] in config["labels"]]
        delays, missed, used = [], 0, set()
        for t, label, end in expected:
            match = next((i for i, (pt, phase) in enumerate(events) if i not in used and phase == label and t <= pt < min(end, t + 1.5)), None)
            if match is None:
                missed += 1
            else:
                used.add(match)
                delays.append(events[match][0] - t)
        reports.append({"start": lo, "end": hi, "true_repetitions": truth_reps, "predicted_repetitions": counter.repetitions,
                        "repetition_error": counter.repetitions - truth_reps, "absolute_repetition_error": abs(counter.repetitions - truth_reps),
                        "transition_count": len(expected), "matched_transitions": len(delays), "missed_transitions": missed,
                        "unmatched_predicted_transitions": len(events) - len(used),
                        "transition_delay_seconds": delays,
                        "mean_transition_delay_s": float(np.mean(delays)) if delays else None})
    return reports


def evaluate(checkpoint, manifest_path, output, split_name="test", allow_synthetic=False):
    if split_name not in ("val", "test"):
        raise ValueError("Evaluation subset must be val or test")
    _, config, metadata = load_checkpoint(checkpoint, allow_synthetic)
    manifest = verify_manifest(manifest_path, config)
    if digest(manifest_path) != metadata["split_sha256"]:
        raise ValueError("Evaluate with the exact split manifest used for training")
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    report = {"split": split_name, "claim": manifest["claim"], "synthetic": metadata.get("synthetic", False),
              "model_version": metadata["model_version"], "models": {},
              "checkpoint_sha256": digest(checkpoint), "split_sha256": digest(manifest_path),
              "runtime": runtime_versions(),
              "device": "cpu", "warmup": "exclude first 10 classifier calls and first 10 recognizer frames per clip from timing only",
              "config": config,
              "timing_scope": "CPU replay of stored landmarks; excludes MediaPipe, camera, display and disk read. Webcam timing measured separately."}
    for name in ("cnn", "baseline"):
        ys, ps, raw_ps, ms, recognizer_ms, continuous = [], [], [], [], [], []
        with (output / f"{name}_predictions.jsonl").open("w") as f, (output / f"{name}_errors.csv").open("w", newline="") as errors_file:
            errors_writer = csv.DictWriter(errors_file, fieldnames=["clip","timestamp_s","truth","phase","raw_phase","tracking_valid","model_score"])
            errors_writer.writeheader()
            for clip in manifest["splits"][split_name]:
                _, frames, ann = load_clip(Path(manifest["root"]) / clip["path"], config)
                recognizer = Recognizer(checkpoint, allow_synthetic=allow_synthetic) if name == "cnn" else Recognizer(baseline_config=config)
                results = []
                calls = 0
                for frame_number, frame in enumerate(frames):
                    result = recognizer.push(frame)
                    results.append(result)
                    y = label_at(ann, frame["timestamp_s"])
                    f.write(json.dumps({"clip": clip["path"], "truth": y, **result}, allow_nan=False) + "\n")
                    if y is not None and (result["phase"] != y or result["raw_phase"] != y):
                        errors_writer.writerow({"clip":clip["path"], "truth":y, **{k:result[k] for k in ("timestamp_s","phase","raw_phase","tracking_valid","model_score")}})
                    if y is not None:
                        ys.append(y)
                        ps.append(result["phase"])
                        raw_ps.append(result["raw_phase"] if result["tracking_valid"] else "tracking_lost")
                    if result["model_inference_ms"] is not None:
                        calls += 1
                        if calls > 10: ms.append(result["model_inference_ms"])
                    if frame_number >= 10: recognizer_ms.append(result["recognizer_ms"])
                continuous.extend({"clip": clip["path"], **r} for r in continuous_metrics(frames, ann, results, config))
        if not ys:
            raise ValueError("No reviewed target labels in this evaluation split")
        metrics = classification_metrics(ys, ps, config["labels"])
        report["models"][name] = {"decision_metrics": metrics, "raw_metrics": classification_metrics(ys, raw_ps, config["labels"]),
                                  "classifier_timing": timing_summary(ms), "recognizer_timing": timing_summary(recognizer_ms),
                                  "continuous": continuous, "continuous_status": "annotated" if continuous else "not evaluated: no reviewed evaluation_ranges",
                                  "repetition_mae": float(np.mean([r["absolute_repetition_error"] for r in continuous])) if continuous else None}
        with (output / f"{name}_confusion.csv").open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["truth/prediction"] + metrics["columns_prediction"])
            w.writerows([label] + row for label, row in zip(config["labels"], metrics["confusion_matrix"]))
    write_json(output / "report.json", report)
    lines = ["# Evaluation report", "", "SYNTHETIC — code verification only" if report["synthetic"] else "Real recorded data evaluation", "", report["claim"], "", "| Method | macro-F1 | unknown rate | tracking lost rate | repetition MAE |", "|---|---:|---:|---:|---:|"]
    for name, row in report["models"].items():
        m = row["decision_metrics"]
        lines.append(f"| {name} | {m['macro_f1']:.4f} | {m['unknown_rate']:.4f} | {m['tracking_lost_rate']:.4f} | {row['repetition_mae']} |")
    lines.extend(["", "Raw metrics are confidence-gated raw_phase before temporal smoothing, not unrestricted argmax.",
                  "Timing: CPU stored-landmark replay. No camera/MediaPipe/display timing. First 10 calls/frames excluded per clip; sample counts are reported.",
                  "See report.json for per-class precision/recall/F1/support, missing classes, confusion, transition misses/delays and count errors.",
                  "See *_errors.csv and *_predictions.jsonl for clip/time-specific review. Do not retune on held-out test errors."])
    (output / "report.md").write_text("\n".join(lines)+"\n", encoding="utf-8")
    print(json.dumps({"output":str(output),"synthetic":report["synthetic"],"subset":split_name}, ensure_ascii=False))
    return report
