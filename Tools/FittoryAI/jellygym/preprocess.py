"""Single causal implementation shared by training, evaluation and webcam inference."""
from collections import deque
from dataclasses import dataclass
import numpy as np


@dataclass
class Window:
    features: np.ndarray  # [channels = joints * 5, time]
    tracking_valid: bool
    ready: bool
    valid_fraction: float


def normalize_frame(frame, cfg):
    joints = cfg["joints"]
    xyz = np.zeros((len(joints), 3), dtype=np.float32)
    mask = np.zeros(len(joints), dtype=bool)
    landmarks = frame.get("landmarks", [])
    if not frame.get("pose_detected", False) or len(landmarks) != 33:
        return xyz, mask
    aspect = frame["width"] / frame["height"]
    for k, j in enumerate(joints):
        lm = landmarks[j]
        if lm is None:
            continue
        values = [lm.get(v, float("nan")) for v in ("x", "y", "z", "visibility", "presence")]
        if not np.isfinite(values).all():
            continue
        x, y, z, visibility, presence = values
        if visibility >= cfg["visibility_threshold"] and presence >= cfg["presence_threshold"] and 0 <= x <= 1 and 0 <= y <= 1:
            xyz[k] = [x * aspect, y, z * aspect]
            mask[k] = True
    left, right = joints.index(11), joints.index(12)
    scale = float(np.linalg.norm(xyz[left, :2] - xyz[right, :2]))
    if not (mask[left] and mask[right]) or scale < cfg["min_shoulder_width"]:
        return np.zeros_like(xyz), np.zeros_like(mask)
    center = (xyz[left] + xyz[right]) / 2
    xyz = np.clip((xyz - center) / scale, -5, 5)
    xyz[~mask] = 0
    return xyz, mask


class CausalPreprocessor:
    def __init__(self, cfg):
        self.cfg = cfg
        self.n = round(cfg["fps"] * cfg["window_seconds"]) + 1
        self.history = deque()
        self.last_t = None
        self.required = [cfg["joints"].index(j) for j in cfg["required_joints"]]

    def push(self, frame):
        t = float(frame["timestamp_s"])
        if not np.isfinite(t) or t < 0 or (self.last_t is not None and t <= self.last_t):
            raise ValueError("Input timestamps must be finite, nonnegative and strictly increasing")
        if self.last_t is not None and t - self.last_t > self.cfg["max_gap_seconds"]:
            self.history.clear()
        self.last_t = t
        xyz, mask = normalize_frame(frame, self.cfg)
        self.history.append((t, xyz, mask))
        earliest = t - (self.n - 1) / self.cfg["fps"]
        # Keep enough earlier observations for bounded backward fill.
        while len(self.history) > 1 and self.history[1][0] < earliest - self.cfg["max_fill_seconds"]:
            self.history.popleft()
        times = np.array([r[0] for r in self.history])
        positions = np.stack([r[1] for r in self.history])
        masks = np.stack([r[2] for r in self.history])
        grid = t - np.arange(self.n - 1, -1, -1) / self.cfg["fps"]
        out = np.zeros((self.n, len(mask), 5), dtype=np.float32)
        out[:, :, 4] = 1  # age fraction, 1 means stale / unavailable
        for i, g in enumerate(grid):
            end = np.searchsorted(times, g + 1e-9, side="right")
            if end == 0:
                continue
            fresh = g - times[end - 1] <= self.cfg["max_fill_seconds"] + 1e-9
            for j in range(len(mask)):
                valid_indices = np.flatnonzero(masks[:end, j])
                if len(valid_indices):
                    k = valid_indices[-1]
                    age = max(0, g - times[k])
                    if age <= self.cfg["max_fill_seconds"] + 1e-9:
                        out[i, j, :3] = positions[k, j]
                        out[i, j, 4] = min(1, age / self.cfg["max_fill_seconds"])
                out[i, j, 3] = float(fresh and masks[end - 1, j])
        fraction = float(out[:, self.required, 3].mean())
        ready = times[0] <= earliest + 1e-8 and fraction >= self.cfg["min_valid_fraction"]
        features = out.reshape(self.n, -1).T.copy()
        return Window(features, bool(mask[self.required].all()), bool(ready), fraction)


def stream_windows(frames, config):
    pre = CausalPreprocessor(config)
    for frame in frames:
        yield pre.push(frame)
