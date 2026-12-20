"""Versioned, human-readable local clip and annotation storage."""
import hashlib
import json
import math
import re
from pathlib import Path


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    tmp.replace(path)


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def safe_id(value):
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", value):
        raise ValueError("ID는 영문/숫자/_/- 1~80자로 입력하세요")
    return value


def load_frames(clip):
    frames = [json.loads(line) for line in (Path(clip) / "frames.jsonl").read_text().splitlines() if line.strip()]
    previous = -1.0
    for frame in frames:
        t = frame["timestamp_s"]
        if not math.isfinite(t) or t < 0 or t <= previous:
            raise ValueError(f"Non-increasing frame time in {clip}")
        if frame["width"] <= 0 or frame["height"] <= 0:
            raise ValueError("Invalid frame dimensions")
        previous = t
    if not frames:
        raise ValueError(f"Empty clip: {clip}")
    return frames


def label_at(annotations, t):
    for seg in annotations["segments"]:
        if seg["start"] <= t < seg["end"]:
            return None if seg["label"] == "exclude" else seg["label"]
    return None


def validate_annotations(a, labels, duration):
    if a.get("schema_version") != 1:
        raise ValueError("Annotation schema_version must be 1")
    previous = 0.0
    for s in sorted(a["segments"], key=lambda s: s["start"]):
        start, end = s["start"], s["end"]
        if not all(math.isfinite(x) for x in (start, end)) or not 0 <= start < end <= duration + 0.002 or start < previous - 1e-8:
            raise ValueError("Label intervals overlap or lie outside the clip")
        if s["label"] not in labels + ["exclude"]:
            raise ValueError("Unknown label")
        previous = end
    a["segments"] = sorted(a["segments"], key=lambda s: s["start"])
    previous = 0.0
    for r in sorted(a.get("evaluation_ranges", []), key=lambda r: r["start"]):
        lo, hi = r["start"], r["end"]
        if not all(math.isfinite(v) for v in (lo, hi)) or not 0 <= lo < hi <= duration + 0.002 or lo < previous:
            raise ValueError("Invalid/overlapping evaluation ranges")
        cursor = lo
        for s in a["segments"]:
            if s["end"] <= cursor or s["start"] >= hi:
                continue
            if s["start"] > cursor + 1e-8 or s["label"] == "exclude":
                raise ValueError("Evaluation ranges need complete reviewed labels; no exclude/gaps")
            cursor = min(hi, s["end"])
        if cursor < hi - 1e-8:
            raise ValueError("Evaluation range not fully annotated")
        previous = hi
    events = a.get("rep_ends", [])
    if any(not math.isfinite(t) or not 0 <= t < duration for t in events) or len(events) != len(set(events)):
        raise ValueError("Invalid/duplicate repetition completion time")
    a["rep_ends"] = sorted(events)
    # Optional human-reviewed whole repetitions for the action/form model.
    # They are independent of the legacy frame-by-frame phase labels.
    repetitions = a.get("repetitions", [])
    if not isinstance(repetitions, list):
        raise ValueError("repetitions must be a list")
    previous = 0.
    for rep in sorted(repetitions, key=lambda r: r["start"]):
        start, end = rep["start"], rep["end"]
        if (not all(type(v) in (int, float) and math.isfinite(v) for v in (start, end))
                or not 0 <= start < end <= duration + .002 or start < previous):
            raise ValueError("Repetition intervals overlap or lie outside the clip")
        if rep.get("exercise") not in ("squat", "lunge", "other"):
            raise ValueError("Unknown reviewed exercise")
        if rep.get("quality") not in ("correct", "incorrect", "uncertain", "exclude"):
            raise ValueError("Unknown reviewed quality")
        if rep["exercise"] == "other" and rep["quality"] not in ("uncertain", "exclude"):
            raise ValueError("Other exercise cannot receive a squat/lunge quality label")
        for key in ("reviewer", "criteria"):
            value = rep.get(key)
            if not isinstance(value, str) or not value.strip() or len(value) > 200:
                raise ValueError("Reviewer and criteria are required (at most 200 characters)")
        if not isinstance(rep.get("note", ""), str) or len(rep.get("note", "")) > 2000:
            raise ValueError("Repetition note must be text, at most 2000 characters")
        previous = end
    if "repetitions" in a:
        a["repetitions"] = sorted(repetitions, key=lambda r: r["start"])
    return a


def load_clip(path, config, *, allow_incomplete=False):
    path = Path(path)
    meta = read_json(path / "meta.json")
    if meta.get("completed") is False and not allow_incomplete:
        raise ValueError(f"Incomplete capture/import: {path}; retain for diagnosis, reimport/recapture before training")
    if not math.isfinite(meta["duration_s"]) or meta["duration_s"] <= 0:
        raise ValueError("Invalid clip duration")
    if meta.get("schema_version") != 1 or meta["exercise"] != config["exercise"]:
        raise ValueError(f"Wrong schema/exercise: {path}")
    frames = load_frames(path)
    if meta["frame_count"] != len(frames):
        raise ValueError(f"Frame count differs from metadata (possibly interrupted capture): {path}")
    for frame in frames:
        for key in ("participant_id", "session_id", "original_clip_id"):
            if frame.get(key) != meta[key]:
                raise ValueError(f"Frame/clip {key} mismatch: {path}")
    if frames[-1]["timestamp_s"] >= meta["duration_s"]:
        raise ValueError("duration_s must extend beyond final frame")
    a = validate_annotations(read_json(path / "annotations.json"), config["labels"], meta["duration_s"])
    return meta, frames, a
