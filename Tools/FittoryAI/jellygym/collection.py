"""Capture provenance and descriptive quality statistics, never ground-truth labels."""
import math
import platform
from importlib.metadata import PackageNotFoundError, version

import numpy as np


CONTEXT_FIELDS = {
    "protocol_id", "condition", "camera_name", "camera_view", "distance_m",
    "camera_height_m", "lighting", "clothing", "notes", "front_leg",
}


def validate_context(context):
    if not isinstance(context, dict) or set(context) - CONTEXT_FIELDS:
        raise ValueError("Collection context must be an object with documented fields only")
    for key, value in context.items():
        if key == "front_leg" and value not in ("left", "right", "unspecified"):
            raise ValueError("front_leg must be left, right or unspecified")
        if key in {"distance_m", "camera_height_m"}:
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
                raise ValueError(f"context.{key} must be a finite positive number")
        elif not isinstance(value, str) or not value.strip() or len(value) > 1000:
            raise ValueError(f"context.{key} must be nonempty text, at most 1000 characters")
    return dict(context)


def runtime_versions():
    result = {"python": platform.python_version(), "system": platform.system(), "machine": platform.machine()}
    for package in ("jellygym-ai", "numpy", "mediapipe", "opencv-contrib-python", "torch", "av", "websockets"):
        try:
            result[package] = version(package)
        except PackageNotFoundError:
            result[package] = None
    return result


class CaptureQuality:
    def __init__(self):
        self.times = []
        self.detected = 0
        self.valid = 0
        self.missing = np.zeros(33, dtype=int)
        self.processing_ms = []

    def add(self, frame):
        self.times.append(frame["timestamp_s"])
        self.detected += bool(frame["pose_detected"])
        self.valid += bool(frame["tracking_valid"])
        self.missing[frame["missing_joint_indices"]] += 1
        self.processing_ms.append(frame["capture_processing_ms"])

    def report(self, max_gap_seconds):
        n = len(self.times)
        intervals = np.diff(self.times)
        return {
            "frame_count": n,
            "pose_detected_fraction": self.detected / n if n else None,
            "tracking_valid_fraction": self.valid / n if n else None,
            "missing_joint_frames": self.missing.tolist(),
            "frame_interval_ms_p50": float(np.median(intervals) * 1000) if len(intervals) else None,
            "frame_interval_ms_p95": float(np.percentile(intervals, 95) * 1000) if len(intervals) else None,
            "max_frame_gap_s": float(intervals.max()) if len(intervals) else None,
            "gap_threshold_s": max_gap_seconds,
            "gaps_above_threshold": int((intervals > max_gap_seconds).sum()),
            "capture_processing_ms_p95": float(np.percentile(self.processing_ms, 95)) if n else None,
            "interpretation": "Observed frames only; not action accuracy or camera dropped-frame count. Tracking validity uses saved config; missing joints use extractor thresholds. Processing excludes display/wait and some file I/O; not end-to-end latency.",
        }
