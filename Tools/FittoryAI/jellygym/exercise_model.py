"""Research action + exercise-specific quality heads on common 2D skeletons.

UI-PRMD A01 squat, A03 inline lunge, remaining eight exercises = known other.
Unknown everyday movements and webcam deployment are NOT validated by this set.
Standing/rep boundaries belong to the runtime, not invented training labels.
"""
import argparse
from collections import Counter
import copy
import hashlib
import json
from pathlib import Path
import re
import zipfile

import numpy as np

from .public_squat import ARCHIVE_SHA, SPLITS, common_sequence, read_ui_skeleton
from .storage import digest, write_json

FORMAT = "fittory-exercise-v1"
CLASSES = ("squat", "lunge", "other")
CHECKPOINT = "runs/exercise_v1/model.pt"


def prepare(archive, squat_data, output):
    out = Path(output)
    if out.exists():
        raise FileExistsError(out)
    if digest(archive) != ARCHIVE_SHA:
        raise ValueError("UI archive checksum mismatch")
    rows, sequences = [], []
    with zipfile.ZipFile(archive) as z:
        for name in sorted(z.namelist()):
            match = re.fullmatch(r"skl_whole/A(\d{2})S(\d{2})E(\d{2})C0([12])\.skeleton", name)
            if not match:
                continue
            action, person, _, label = match.groups()
            if not 1 <= int(action) <= 10:
                raise ValueError("Unexpected exercise ID")
            raw = z.read(name)
            sequences.append(read_ui_skeleton(raw))
            rows.append(dict(sample_id="ui_prmd:" + Path(name).stem, dataset="ui_prmd",
                             person="ui_prmd:" + person, source_action=action,
                             action=0 if action == "01" else 1 if action == "03" else 2,
                             quality=int(label == "1") if action in ("01", "03") else -1,
                             split=next(k for k, v in SPLITS["ui_prmd"].items() if person in v),
                             source_sha256=hashlib.sha256(raw).hexdigest()))
    if len(rows) != 1326:
        raise ValueError("Unexpected UI reduced dataset size")
    with np.load(squat_data, allow_pickle=False) as d:
        for i in np.flatnonzero(d["datasets"] == "rehab24"):
            sequences.append(d["sequences"][i])
            rows.append(dict(sample_id=str(d["sample_ids"][i]), dataset="rehab24",
                             person=str(d["people"][i]), source_action="squat_camera17",
                             action=0, quality=int(d["labels"][i]), split=str(d["splits"][i])))
    hashes = [hashlib.sha256(x.tobytes()).hexdigest() for x in sequences]
    if len(set(hashes)) != len(hashes):
        raise ValueError("Duplicate sequences; inspect before assigning splits")
    out.mkdir(parents=True)
    np.savez_compressed(out / "sequences.npz", sequences=np.stack(sequences),
                        **{k: np.asarray([r[k] for r in rows]) for k in
                           ("sample_id", "dataset", "person", "action", "quality", "split")})
    report = dict(format=FORMAT, samples=len(rows),
                  counts=dict(Counter(f'{r["dataset"]}/{r["split"]}/{CLASSES[r["action"]]}' for r in rows)),
                  ui_archive_sha256=digest(archive), squat_data_sha256=digest(squat_data),
                  classes=list(CLASSES), fixed_person_splits=SPLITS,
                  sources=["https://pmc.ncbi.nlm.nih.gov/articles/PMC5773117/", "https://github.com/bruceyo/EGCN"],
                  limitations=["A03 is dataset inline lunge, not validation of all lunge variants",
                               "Other contains eight known rehab exercises, not all everyday motion",
                               "REHAB Camera17 only; existing participant splits reused",
                               "No verified sex/body-shape balance; no webcam validation",
                               "Combined data is for non-commercial research"], rows=rows)
    write_json(out / "manifest.json", report)
    return {k: v for k, v in report.items() if k != "rows"}


def create_model():
    import torch
    from torch import nn

    class ExerciseNet(nn.Module):
        def __init__(self):
            super().__init__()
            self.encoder = nn.Sequential(nn.Conv1d(16, 48, 5, padding=2), nn.GELU(),
                                         nn.Conv1d(48, 48, 3, padding=1), nn.GELU(), nn.Dropout(.2),
                                         nn.Conv1d(48, 48, 3, padding=1), nn.GELU())
            self.action = nn.Sequential(nn.Linear(144, 48), nn.GELU(), nn.Dropout(.2), nn.Linear(48, 3))
            self.quality = nn.Sequential(nn.Linear(144, 48), nn.GELU(), nn.Dropout(.2), nn.Linear(48, 2))

        def forward(self, x):
            z = self.encoder(x)
            z = torch.cat((z.mean(-1), z.amax(-1), z[:, :, -1]), dim=1)
            return self.action(z), self.quality(z)

    return ExerciseNet()


def validate_data(d, person_splits=None):
    n = len(d["action"])
    for key in ("sample_id", "dataset", "person", "action", "quality", "split"):
        if d[key].shape != (n,):
            raise ValueError(f"Invalid sample field length/shape: {key}")
    if d["sequences"].shape != (n, 48, 16) or not np.isfinite(d["sequences"]).all():
        raise ValueError("Invalid pose sequences")
    if len(set(d["sample_id"])) != n or set(d["action"]) != {0, 1, 2}:
        raise ValueError("Duplicate IDs or missing action classes")
    assigned = {}
    if person_splits is not None:
        if set(person_splits) != {"train", "val", "test"}:
            raise ValueError("Person split manifest requires train/val/test")
        for part, people in person_splits.items():
            if not isinstance(people, list):
                raise ValueError("Person split manifest requires participant lists")
            for person in people:
                if person in assigned or not isinstance(person, str) or not person.startswith("webcam:"):
                    raise ValueError("Person split mismatch/leakage")
                assigned[person] = part
    seen = {}
    for domain, person, split, action, quality in zip(d["dataset"], d["person"], d["split"], d["action"], d["quality"]):
        public_ok = domain in SPLITS and split in SPLITS[domain] and person in [domain+":"+p for p in SPLITS[domain][split]]
        local_ok = domain == "webcam" and assigned.get(person) == split
        if not (public_ok or local_ok) or (person in seen and seen[person] != split):
            raise ValueError("Person split mismatch/leakage")
        seen[person] = split
        allowed = (-1, 0, 1) if domain == "webcam" else (0, 1)
        if (action == 2 and quality != -1) or (action < 2 and quality not in allowed):
            raise ValueError("Wrong quality label")


def load_training_data(data):
    root = Path(data)
    with np.load(root / "sequences.npz", allow_pickle=False) as source:
        d = {k: source[k] for k in source.files}
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8")) if (root / "manifest.json").exists() else {}
    if "webcam" in d["dataset"]:
        if manifest.get("sequences_sha256") != digest(root / "sequences.npz"):
            raise ValueError("Reviewed dataset/manifest hash mismatch")
    validate_data(d, manifest.get("person_splits"))
    for part in ("train", "val", "test"):
        if set(d["action"][d["split"] == part]) != {0, 1, 2}:
            raise ValueError(f"{part} requires squat, lunge and other samples; merge with the public baseline")
    return d


def metrics(d, ix, action_prob, quality_prob):
    from .rehab24_quality import evaluate_metrics
    labels = d["action"][ix]
    pred = action_prob.argmax(1)
    confusion = np.zeros((3, 3), dtype=int)
    np.add.at(confusion, (labels, pred), 1)
    recalls = [float(np.mean(pred[labels == c] == c)) for c in range(3) if np.any(labels == c)]
    result = dict(samples=len(ix), action_accuracy=float(np.mean(pred == labels)),
                  action_macro_recall=float(np.mean(recalls)), confusion=confusion.tolist(), quality={})
    for domain in sorted(set(d["dataset"][ix])):
        for c in (0, 1):
            mask = (labels == c) & (d["dataset"][ix] == domain) & (d["quality"][ix] >= 0)
            if not mask.any():
                continue
            y, score = d["quality"][ix][mask], quality_prob[mask, c]
            q = evaluate_metrics(y, score)
            # Actual runtime policy, incl. action gate. Thresholds fixed before training.
            p = action_prob[mask]
            sorted_p = np.sort(p, axis=1)
            known = (p.argmax(1) == c) & (p[:, c] >= .7) & (sorted_p[:, -1]-sorted_p[:, -2] >= .2)
            accepted = known & (score >= .65)
            rejected = known & (score <= .35)
            q["gated"] = dict(accepted=int(accepted.sum()), rejected=int(rejected.sum()),
                              abstained=int((~(accepted | rejected)).sum()),
                              incorrect_accepted=int(((y == 0) & accepted).sum()),
                              correct_rejected=int(((y == 1) & rejected).sum()))
            result["quality"][domain + "/" + CLASSES[c]] = q
    return result


def train(data, output, epochs=100):
    import torch
    from torch import nn
    if not 1 <= epochs <= 500:
        raise ValueError("epochs must be 1..500")
    torch.set_num_threads(1)
    torch.manual_seed(42)
    torch.use_deterministic_algorithms(True)
    rng = np.random.default_rng(42)
    d = load_training_data(data)
    out = Path(output)
    out.mkdir(parents=True, exist_ok=False)
    x = torch.tensor(d["sequences"].transpose(0, 2, 1).copy())
    a = torch.tensor(d["action"], dtype=torch.long)
    q = torch.tensor(d["quality"], dtype=torch.float32)
    tr = np.flatnonzero(d["split"] == "train")
    va = np.flatnonzero(d["split"] == "val")
    groups = [(str(d["dataset"][i]), str(d["person"][i]), int(a[i]), int(q[i])) for i in tr]
    counts = Counter(groups)
    w = torch.zeros(len(a))
    w[tr] = torch.tensor([1/counts[g] for g in groups])
    w[tr] /= w[tr].mean()
    model = create_model()
    optimizer = torch.optim.AdamW(model.parameters(), lr=.001, weight_decay=.02)
    best, best_key, stale, history = None, (-1., -float("inf")), 0, []
    for epoch in range(1, epochs + 1):
        model.train()
        order = rng.permutation(tr)
        for start in range(0, len(order), 32):
            ix = order[start:start+32]
            batch = x[ix].clone()
            batch += torch.randn_like(batch)*.012
            batch *= torch.empty(len(ix), 1, 1).uniform_(.95, 1.05)
            logits, quality = model(batch)
            loss = (nn.functional.cross_entropy(logits, a[ix], reduction="none")*w[ix]).mean()
            mask = (a[ix] < 2) & (q[ix] >= 0)
            if mask.any():
                chosen = quality[mask, a[ix][mask]]
                loss += (nn.functional.binary_cross_entropy_with_logits(chosen, q[ix][mask], reduction="none")*w[ix][mask]).mean()
            optimizer.zero_grad()
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), 2.)
            optimizer.step()
        model.eval()
        with torch.inference_mode():
            al, ql = model(x[va])
            p, s = al.softmax(1).numpy(), ql.sigmoid().numpy()
            val_loss = float(nn.functional.cross_entropy(al, a[va]))
        report = metrics(d, va, p, s)
        selection = float(np.mean([report["action_macro_recall"]] +
                                 [v["balanced_accuracy"] for v in report["quality"].values()]))
        history.append(dict(epoch=epoch, selection=selection, validation=report))
        key = (selection, -val_loss)
        if key > best_key:
            best, best_key, best_epoch, stale = copy.deepcopy(model.state_dict()), key, epoch, 0
        else:
            stale += 1
        if epoch % 10 == 0:
            print(f"epoch={epoch} validation_selection={selection:.4f}", flush=True)
        if stale >= 25:
            break
    model.load_state_dict(best)
    model.eval()
    torch.save(dict(format=FORMAT, classes=list(CLASSES), state_dict=best), out / "model.pt")
    report = dict(format=FORMAT, selected_epoch=best_epoch, epochs_completed=len(history), seed=42,
                  training_samples=len(tr), training_people=len(set(d["person"][tr])),
                  training_person_ids=sorted(set(d["person"][tr].tolist())),
                  validation_person_ids=sorted(set(d["person"][va].tolist())),
                  checkpoint_sha256=digest(out / "model.pt"), data_sha256=digest(Path(data) / "sequences.npz"),
                  webcam_accuracy_validated=False, commercial_use_allowed=False,
                  policy=dict(action_min=.7, action_margin=.2, quality_accept=.65, quality_reject=.35),
                  selection="validation-only mean(action macro recall, each domain/exercise quality balanced accuracy); action CE tie-break",
                  test_reused_people=True)
    predictions = []
    with torch.inference_mode():
        for part in ("val", "test"):
            ix = np.flatnonzero(d["split"] == part)
            al, ql = model(x[ix])
            p, s = al.softmax(1).numpy(), ql.sigmoid().numpy()
            report[part] = metrics(d, ix, p, s)
            report[part]["by_person"] = {str(person): metrics(d, ix[d["person"][ix] == person],
                p[d["person"][ix] == person], s[d["person"][ix] == person]) for person in sorted(set(d["person"][ix]))}
            for i, ap, qp in zip(ix, p, s):
                predictions.append(dict(sample_id=str(d["sample_id"][i]), person=str(d["person"][i]), split=part,
                                        action=int(a[i]), quality=int(q[i]), action_scores=ap.tolist(), quality_scores=qp.tolist()))
    write_json(out / "evaluation.json", report)
    write_json(out / "history.json", history)
    write_json(out / "predictions.json", predictions)
    return report


class ExercisePredictor:
    def __init__(self, checkpoint=CHECKPOINT):
        import torch
        path = Path(checkpoint)
        self.report = json.loads(path.with_name("evaluation.json").read_text())
        if digest(path) != self.report["checkpoint_sha256"]:
            raise ValueError("Model/report hash mismatch")
        saved = torch.load(path, map_location="cpu", weights_only=True)
        self.format = saved.get("format")
        if saved.get("classes") != list(CLASSES) or self.report.get("format") != self.format:
            raise ValueError("Unsupported exercise model")
        torch.set_num_threads(1)
        self.is_transfer = self.format == "fittory-stgcnpp-v1"
        if self.is_transfer:
            from .stgcnpp import ADAPTER, ExerciseSTGCN
            if saved.get("adapter") != ADAPTER or self.report.get("adapter") != ADAPTER:
                raise ValueError("Unsupported transfer input adapter")
            self.model = ExerciseSTGCN()
        elif self.format == FORMAT:
            self.model = create_model()
        else:
            raise ValueError("Unsupported exercise model")
        self.model.load_state_dict(saved["state_dict"], strict=True)
        self.model.eval()

    def predict(self, sequence):
        import torch
        x = np.asarray(sequence, dtype=np.float32)
        if x.shape != (48, 16) or not np.isfinite(x).all():
            raise ValueError("Expected finite 48x16 sequence")
        with torch.inference_mode():
            inputs = x[None].copy() if self.is_transfer else x.T.copy()[None]
            action, quality = self.model(torch.from_numpy(inputs))
            p, s = action.softmax(1)[0].numpy(), quality.sigmoid()[0].numpy()
        return dict(action=CLASSES[int(p.argmax())], action_scores=dict(zip(CLASSES, map(float, p))),
                    quality_scores=dict(zip(CLASSES[:2], map(float, s))), model_version=self.format)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("--archive", default="data_external/ui_prmd_egcn/raw/ui_prmd.zip")
    p.add_argument("--squat-data", default="data_external/public_squat_v1/repetitions.npz")
    p.add_argument("--output", default="data_external/exercise_v1")
    p = sub.add_parser("train")
    p.add_argument("--data", default="data_external/exercise_v1")
    p.add_argument("--output", default="runs/exercise_v1")
    p.add_argument("--epochs", type=int, default=100)
    args = parser.parse_args()
    result = prepare(args.archive, args.squat_data, args.output) if args.command == "prepare" else train(args.data, args.output, args.epochs)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
