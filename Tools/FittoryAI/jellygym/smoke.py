"""Clearly marked synthetic fixtures; never evidence of recognition accuracy."""
import copy
import json
import math
from pathlib import Path
from .storage import write_json


def synthetic_frame(t, wrist_y=0.8, pose=True, width=640, height=480):
    landmarks = [{"x": 0.5, "y": 0.5, "z": 0.0, "visibility": 1.0, "presence": 1.0} for _ in range(33)]
    for j, x, y in ((11,.4,.45),(12,.6,.45),(13,.35,(.45+wrist_y)/2),(14,.65,(.45+wrist_y)/2),(15,.3,wrist_y),(16,.7,wrist_y),(23,.43,.85),(24,.57,.85)):
        landmarks[j].update(x=x,y=y)
    return {"timestamp_s": t, "frame_index": round(t*20), "width": width, "height": height,
            "pose_detected": pose, "landmarks": landmarks if pose else [], "missing_joint_indices": [] if pose else list(range(33))}


def create_synthetic_dataset(root, config, participants=3, sessions=1):
    root = Path(root)
    for person in range(participants):
        for session in range(sessions):
            clip = f"SYNTHETIC_p{person}_s{session}"
            path = root / clip
            path.mkdir(parents=True, exist_ok=False)
            sequence = ["ready", "raising", "holding", "lowering", "ready", "other"]
            segments = [{"start": i*2.0, "end": (i+1)*2.0, "label": label} for i, label in enumerate(sequence)]
            frames = []
            for i in range(240):
                t = i/20
                phase = sequence[min(int(t//2), 5)]
                u = (t % 2)/2
                y = {"ready": .82, "raising": .82-.67*u, "holding": .15, "lowering": .15+.67*u, "other": .55+.05*math.sin(t*6)}[phase]
                f = synthetic_frame(t, y + person*.002 + session*.001)
                if phase == "other":
                    f["landmarks"][16]["y"] = .85
                f.update(participant_id=f"SYNTHETIC_{person}", session_id=f"session_{session}", original_clip_id=clip)
                frames.append(f)
            (path / "frames.jsonl").write_text("".join(json.dumps(f)+"\n" for f in frames))
            write_json(path / "meta.json", {"schema_version": 1, "clip_id": clip, "original_clip_id": clip,
                       "participant_id": f"SYNTHETIC_{person}", "session_id": f"session_{session}", "exercise": config["exercise"],
                       "duration_s": 12.0, "frame_count": len(frames), "synthetic": True, "video_file": None})
            write_json(path / "annotations.json", {"schema_version": 1, "segments": segments, "rep_ends": [8.0], "evaluation_ranges": [{"start":0,"end":10}]})


def smoke(config, output):
    from .split import make_split
    from .train import train
    from .evaluate import evaluate
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    (output / "SYNTHETIC_ONLY.txt").write_text("코드 실행 확인용 가짜 관절 데이터와 가중치. 실제 운동 인식 모델/성능이 아닙니다.\n")
    config = copy.deepcopy(config)
    config["training"].update(epochs=2, batch_size=32, patience=2)
    create_synthetic_dataset(output / "clips", config)
    make_split(output / "clips", output / "split.json", config)
    checkpoint = train(config, output / "split.json", output / "train", allow_synthetic=True)
    evaluate(checkpoint, output / "split.json", output / "evaluation", allow_synthetic=True)
    print("SYNTHETIC SMOKE ONLY: pipeline executed; no real exercise performance has been measured.")
