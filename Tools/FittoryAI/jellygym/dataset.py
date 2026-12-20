from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
import torch
from torch.utils.data import Dataset
from .preprocess import CausalPreprocessor
from .storage import load_clip, label_at


def fully_reviewed(annotations, start, end):
    """Excluded/unlabeled history is not allowed into a supervised window."""
    cursor = start
    for s in annotations["segments"]:
        if s["end"] <= cursor:
            continue
        if s["start"] > cursor + 1e-8 or s["label"] == "exclude":
            return False
        cursor = s["end"]
        if cursor > end:
            return True
    return False


class WindowDataset(Dataset):
    def __init__(self, manifest, split_name, config):
        self.x, self.y, self.endpoints = [], [], []
        self.counts = Counter({label: 0 for label in config["labels"]})
        self.skipped = Counter()
        cfg = config["preprocess"]
        span = round(cfg["fps"] * cfg["window_seconds"]) / cfg["fps"]
        for entry in manifest["splits"][split_name]:
            _, frames, ann = load_clip(Path(manifest["root"]) / entry["path"], config)
            pre = CausalPreprocessor(cfg)
            next_t = 0
            for frame in frames:
                w = pre.push(frame)
                t = frame["timestamp_s"]
                if t + 1e-9 < next_t:
                    continue
                next_t = t + config["training"]["stride_seconds"]
                label = label_at(ann, t)
                if label is None or not fully_reviewed(ann, t - span, t):
                    self.skipped["unreviewed_or_excluded_window"] += 1
                    continue
                if not w.ready or not w.tracking_valid:
                    self.skipped["tracking_or_warmup"] += 1
                    continue
                self.x.append(w.features)
                self.y.append(config["labels"].index(label))
                self.endpoints.append((entry["original_clip_id"], t))
                self.counts[label] += 1
        channels = len(cfg["joints"]) * 5
        n = round(cfg["fps"] * cfg["window_seconds"]) + 1
        self.x = np.stack(self.x) if self.x else np.empty((0, channels, n), dtype=np.float32)
        self.y = np.array(self.y, dtype=np.int64)

    def __len__(self):
        return len(self.y)

    def __getitem__(self, idx):
        return torch.from_numpy(self.x[idx]), torch.tensor(self.y[idx], dtype=torch.long)


def collection_stats(root, config):
    result = defaultdict(lambda: {"clips": 0, "seconds": 0, "pose_detected_frames": 0, "frames": 0, "labels_seconds": Counter(), "unlabeled_seconds": 0})
    for p in sorted(Path(root).glob("*/meta.json")):
        meta, frames, ann = load_clip(p.parent, config)
        row = result[meta["participant_id"]]
        row["clips"] += 1
        row["seconds"] += meta["duration_s"]
        row["frames"] += len(frames)
        row["pose_detected_frames"] += sum(bool(f["pose_detected"]) for f in frames)
        labeled = 0
        for s in ann["segments"]:
            row["labels_seconds"][s["label"]] += s["end"] - s["start"]
            labeled += s["end"] - s["start"]
        row["unlabeled_seconds"] += meta["duration_s"] - labeled
    return dict(result)
