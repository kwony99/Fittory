"""Check the installed runtime on the teammate's PC; camera/voice are opt-in."""
import argparse
import importlib.metadata
import json
from pathlib import Path
import platform
import struct
import sys


def check(camera=False, voice=False):
    from .exercise_model import ExercisePredictor
    from .pose import PoseExtractor
    import numpy as np
    report = dict(platform=platform.platform(), python=sys.version.split()[0], bits=struct.calcsize("P")*8,
                  windows_runtime=platform.system() == "Windows", checks={}, errors={},
                  unreal_build_verified=False, webcam_accuracy_validated=False)
    def run(name, fn):
        try:
            report["checks"][name] = fn()
        except Exception as exc:
            report["errors"][name] = str(exc)
    run("packages", lambda: {name: importlib.metadata.version(name) for name in
                              ("torch", "mediapipe", "numpy", "opencv-contrib-python", "av", "websockets", "Pillow")})
    sample = np.tile(np.array([-.3,-1,.3,-1,-.2,0,.2,0,-.2,1,.2,1,-.2,2,.2,2], dtype=np.float32), (48, 1))
    for name in ("exercise_v1", "exercise_stgcnpp_v1"):
        run(name, lambda name=name: ExercisePredictor(f"runs/{name}/model.pt").predict(sample))
    def pose_check():
        pose = PoseExtractor("models/pose_landmarker_lite.task")
        try:
            result = pose.extract(np.zeros((480, 640, 3), dtype=np.uint8), 0.)
            return dict(loaded=True, blank_image_inference=True, pose_detected=result["pose_detected"])
        finally:
            pose.close()
    run("mediapipe_pose", pose_check)
    if camera:
        def camera_check():
            from .camera import LatestFrameCamera
            device = LatestFrameCamera()
            try:
                frame = device.read(timeout=5.)
                return dict(width=frame.image.shape[1], height=frame.image.shape[0], saved=False)
            finally:
                device.close()
        run("camera", camera_check)
    if voice:
        from .speech import probe
        run("korean_voice", probe)
    report["passed"] = not report["errors"]
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--camera", action="store_true", help="카메라 0을 잠깐 열어 프레임 확인, 저장 없음")
    parser.add_argument("--voice", action="store_true", help="한국어 음성 엔진 확인, 재생 없음")
    parser.add_argument("--output", help="진단 JSON 저장 경로")
    args = parser.parse_args()
    result = check(args.camera, args.voice)
    text = json.dumps(result, ensure_ascii=False, indent=2)
    print(text)
    if args.output:
        Path(args.output).write_text(text+"\n", encoding="utf-8")
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
