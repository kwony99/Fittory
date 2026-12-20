"""MediaPipe Tasks adapter; imports kept out of training and annotation paths."""
import time
from pathlib import Path
import numpy as np
from .storage import digest


POSE_URL = "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_lite/float16/1/pose_landmarker_lite.task"


class PoseExtractor:
    def __init__(self, model_path):
        import mediapipe as mp
        self.mp = mp
        if not Path(model_path).is_file():
            raise FileNotFoundError("Pose asset missing; run jellygym download-pose")
        self.metadata = {"package": "mediapipe", "version": mp.__version__, "asset_sha256": digest(model_path),
                         "asset_name": Path(model_path).name, "running_mode": "VIDEO", "num_poses": 1,
                         "min_pose_detection_confidence": 0.5, "min_pose_presence_confidence": 0.5, "min_tracking_confidence": 0.5}
        options = mp.tasks.vision.PoseLandmarkerOptions(
            base_options=mp.tasks.BaseOptions(model_asset_path=str(model_path), delegate=mp.tasks.BaseOptions.Delegate.CPU),
            running_mode=mp.tasks.vision.RunningMode.VIDEO, num_poses=1,
            min_pose_detection_confidence=0.5, min_pose_presence_confidence=0.5, min_tracking_confidence=0.5)
        self.landmarker = mp.tasks.vision.PoseLandmarker.create_from_options(options)
        self.last_ms = -1

    def extract(self, bgr, timestamp_s, frame_index=0):
        import cv2
        start = time.perf_counter()
        rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        ms = max(self.last_ms + 1, round(timestamp_s * 1000))
        self.last_ms = ms
        result = self.landmarker.detect_for_video(self.mp.Image(image_format=self.mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb)), ms)
        landmarks = []
        if result.pose_landmarks:
            for lm in result.pose_landmarks[0]:
                values = {k: float(getattr(lm, k)) if getattr(lm, k, None) is not None else 0.0 for k in ("x", "y", "z", "visibility", "presence")}
                landmarks.append(values if np.isfinite(list(values.values())).all() else None)
        world_landmarks = []
        if result.pose_world_landmarks:
            for lm in result.pose_world_landmarks[0]:
                values = {k: float(getattr(lm, k)) if getattr(lm, k, None) is not None else 0.0
                          for k in ("x", "y", "z", "visibility", "presence")}
                world_landmarks.append(values if np.isfinite(list(values.values())).all() else None)
        h, w = bgr.shape[:2]
        missing = [i for i in range(33) if not landmarks or landmarks[i] is None or landmarks[i]["visibility"] < 0.5 or landmarks[i]["presence"] < 0.5]
        return {"frame_index": frame_index, "timestamp_s": float(timestamp_s), "pose_timestamp_ms": ms,
                "width": w, "height": h, "pose_detected": bool(result.pose_landmarks), "landmarks": landmarks,
                "world_landmarks": world_landmarks, "missing_joint_indices": missing, "pose_inference_ms": (time.perf_counter() - start) * 1000}

    def close(self):
        self.landmarker.close()


def draw_pose(image, frame):
    import cv2
    landmarks = frame["landmarks"]
    if not landmarks:
        return
    points = {}
    for j in (11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28):
        lm = landmarks[j]
        if lm and lm["visibility"] >= 0.5 and lm["presence"] >= 0.5:
            points[j] = (int(lm["x"] * image.shape[1]), int(lm["y"] * image.shape[0]))
            cv2.circle(image, points[j], 5, (0, 230, 255), -1)
    for a, b in ((11, 12), (11, 13), (13, 15), (12, 14), (14, 16), (11, 23), (12, 24), (23, 24), (23, 25), (25, 27), (24, 26), (26, 28)):
        if a in points and b in points:
            cv2.line(image, points[a], points[b], (60, 240, 100), 2)
