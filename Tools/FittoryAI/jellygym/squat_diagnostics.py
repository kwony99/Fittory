"""Opt-in local diagnostics. Predictions are never saved as training labels."""
import argparse
from datetime import datetime, timezone
import gzip
import json
from pathlib import Path
import uuid

from .squat_segmenter import AutoSquat


class SquatDiagnostics:
    def __init__(self, root, detector, save_poses=False):
        self.directory = Path(root) / (datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:8])
        self.directory.mkdir(parents=True, exist_ok=False)
        self.events = self.poses = None
        try:
            manifest = {"schema": "fittory.squat.diagnostics.v1", "created_at": datetime.now(timezone.utc).isoformat(),
                        "sensitivity": detector.sensitivity, "settings": detector.telemetry()["settings"],
                        "contains_video": False, "contains_landmarks": save_poses,
                        "labels": None, "purpose": "debugging; human annotation required before training"}
            (self.directory/"manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
            self.events = (self.directory/"events.jsonl").open("x", encoding="utf-8")
            if save_poses:
                self.poses = gzip.open(self.directory/"poses.jsonl.gz", "xt", encoding="utf-8")
        except BaseException:
            self.close()
            raise
        self.last_sample = -float("inf")
        self.last_state = None

    @staticmethod
    def _write(stream, value):
        stream.write(json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":"))+"\n")

    def frame(self, frame, detector, event=None, result=None):
        now = frame["timestamp_s"]
        if self.poses:
            self._write(self.poses, {k: frame[k] for k in ("timestamp_s", "width", "height", "landmarks")})
        state = (detector.state, detector.observation)
        if event is not None or state != self.last_state or now-self.last_sample >= .2:
            # Explicit whitelist: never embed the raw frames from a rep event.
            self._write(self.events, {"type": "repetition" if event is not None else "tracking",
                                     "timestamp_s": now, "motion": detector.telemetry(),
                                     "result": result if event is not None else None, "human_label": None})
            self.events.flush()
            self.last_sample, self.last_state = now, state

    def control(self, action, timestamp):
        self._write(self.events, {"type": "control", "action": action, "timestamp_s": timestamp})
        self.events.flush()

    def close(self):
        try:
            if self.poses: self.poses.close()
        finally:
            if self.events: self.events.close()


def replay(directory, sensitivity=None):
    """Re-run timestamps and controls with no camera, model inference or training."""
    directory = Path(directory)
    manifest = json.loads((directory/"manifest.json").read_text(encoding="utf-8"))
    if manifest.get("schema") != "fittory.squat.diagnostics.v1" or not manifest.get("contains_landmarks"):
        raise ValueError("관절 기록이 없습니다. --diagnostics 폴더 --save-poses 로 기록하세요.")
    detector = AutoSquat(sensitivity or manifest["sensitivity"])
    if sensitivity is None and detector.telemetry()["settings"] != manifest["settings"]:
        raise ValueError("기록 후 설정이 변경되었습니다. 비교할 --sensitivity 를 지정하세요.")
    with (directory/"events.jsonl").open(encoding="utf-8") as stream:
        controls = iter([v for line in stream if (v := json.loads(line))["type"] == "control"])
    control = next(controls, None)
    counts, samples = {}, 0
    with gzip.open(directory/"poses.jsonl.gz", "rt", encoding="utf-8") as stream:
        for line in stream:
            frame = json.loads(line)
            while control and control["timestamp_s"] < frame["timestamp_s"]:
                if control["action"] == "pause_toggle": detector.toggle_pause()
                elif control["action"] == "reset": detector.reset(paused=detector.state == "paused")
                control = next(controls, None)
            event = detector.push(frame)
            samples += 1
            if event:
                key = "counted" if "frames" in event else event["rejection"]["reason"]
                counts[key] = counts.get(key, 0)+1
    return {"sensitivity": detector.sensitivity, "frames": samples,
            "completed": detector.completed, "events": counts,
            "is_accuracy_evaluation": False}


def main():
    parser = argparse.ArgumentParser(description="기록된 스쿼트 관절로 감지 설정 비교 (학습/카메라 실행 없음)")
    parser.add_argument("directory")
    parser.add_argument("--sensitivity", choices=("balanced", "steady", "sensitive"))
    args = parser.parse_args()
    print(json.dumps(replay(args.directory, args.sensitivity), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
