"""Experimental webcam adapter for the saved repetition-quality CNN.

Standing calibration and down/up detection delimit each squat by default.
Manual timed recording is also available. The CNN runs after each repetition, with
the REHAB Camera17/front-or-oblique metadata as an explicit transfer assumption.
No training, ground-truth annotation, or automatic technique coaching occurs.
"""
import argparse
from collections import deque
import json
import math
from pathlib import Path
import time

import numpy as np

from .camera import CameraOptions, LatestFrameCamera
from .pose import PoseExtractor, draw_pose
from .rehab24_quality import JOINTS, SEQ_LEN, RepQualityNet, repetition_sequence
from .storage import digest
from .squat_segmenter import AutoSquat
from .quality_ui import SquatScreen
from .squat_diagnostics import SquatDiagnostics

CHECKPOINT = "runs/rehab24_squat_v6/rehab24_quality.pt"
POSE_MODEL = "models/pose_landmarker_lite.task"
REQUIRED = (11, 12, 23, 24, 25, 26, 27, 28)


def unavailable(reason, message):
    return {"status": "unavailable", "reason": reason, "message": message,
            "prediction": None, "model_score_correct": None}


class QualityPredictor:
    def __init__(self, checkpoint=CHECKPOINT):
        import torch
        checkpoint = Path(checkpoint)
        report = json.loads(checkpoint.with_name("quality_evaluation.json").read_text())
        if digest(checkpoint) != report["checkpoint_sha256"]:
            raise ValueError("모델 파일이 학습 보고서의 해시와 다릅니다.")
        self.public_predictor = None
        if report.get("format") == "public-squat-common2d-v1":
            from .public_squat import PublicSquatPredictor
            self.public_predictor = PublicSquatPredictor(checkpoint)
            return
        saved = torch.load(checkpoint, map_location="cpu", weights_only=True)
        if (saved.get("format") != "rehab24-repetition-quality-v1"
                or saved.get("joints") != list(JOINTS) or saved.get("sequence_frames") != SEQ_LEN):
            raise ValueError("지원하지 않는 스쿼트 품질 모델입니다.")
        torch.set_num_threads(1)
        self.model = RepQualityNet.create()
        self.model.load_state_dict(saved["state_dict"], strict=True)
        self.model.eval()

    def predict_sequence(self, sequence, orientation="front"):
        if self.public_predictor is not None:
            return self.public_predictor.predict_sequence(sequence, orientation)
        import torch
        if orientation not in ("front", "half-profile"):
            raise ValueError("정면 또는 45도 구도만 지원합니다.")
        sequence = np.asarray(sequence, dtype=np.float32)
        if sequence.shape != (SEQ_LEN, len(JOINTS)*3) or not np.isfinite(sequence).all():
            raise ValueError("잘못된 관절 시계열입니다.")
        metadata = np.zeros((1, 5), dtype=np.float32)
        metadata[0, 0 if orientation == "front" else 1] = 1
        metadata[0, 3] = 1  # Explicit REHAB Camera17 transfer assumption.
        with torch.inference_mode():
            score = float(torch.sigmoid(self.model(
                torch.from_numpy(sequence.T.copy()[None]), torch.from_numpy(metadata))).item())
        if not math.isfinite(score):
            raise ValueError("모델이 유효하지 않은 값을 반환했습니다.")
        return {"status": "predicted", "prediction": "correct" if score >= .5 else "incorrect",
                "model_score_correct": score, "threshold": .5,
                "research_only": True, "webcam_accuracy_validated": False,
                "metadata_assumption": {"camera": "17", "orientation": orientation}}


def live_sequence(frames):
    """Validate real capture timing/visibility before using training features.

    Hidden joints cause abstention rather than becoming negative form labels.
    Host receive timestamps are resampled uniformly before the training transform.
    The movement gate only rejects standing still; it is not an action recognizer.
    """
    if len(frames) < 15:
        return None, unavailable("too_short", "촬영이 너무 짧습니다. 스쿼트 한 번을 끝까지 촬영하세요.")
    timestamps = np.asarray([f["timestamp_s"] for f in frames], dtype=float)
    gaps = np.diff(timestamps)
    if not np.isfinite(timestamps).all() or (gaps <= 0).any():
        return None, unavailable("invalid_time", "프레임 시각 오류입니다. 촬영을 다시 시작하세요.")
    duration = float(timestamps[-1]-timestamps[0])
    if not 1 <= duration <= 15:
        return None, unavailable("duration", "1~15초 안에 스쿼트 한 번을 촬영하세요.")
    if float(gaps.max()) > .45 or (len(frames)-1)/duration < 8:
        return None, unavailable("camera_gap", "영상이 끊겼습니다. 다른 카메라 앱을 닫고 다시 촬영하세요.")
    dimensions = {(f["width"], f["height"]) for f in frames}
    if len(dimensions) != 1 or min(next(iter(dimensions))) <= 0:
        return None, unavailable("dimensions", "촬영 중 해상도가 바뀌었습니다. 다시 촬영하세요.")
    width, height = next(iter(dimensions))
    raw = np.zeros((len(frames), len(JOINTS), 4), dtype=np.float32)
    for i, frame in enumerate(frames):
        landmarks = frame.get("landmarks", [])
        for j, index in enumerate(JOINTS):
            lm = landmarks[index] if len(landmarks) > index else None
            if lm is not None:
                values = [lm[k] for k in ("x", "y", "z", "visibility", "presence")]
                if np.isfinite(values).all():
                    raw[i, j] = [*values[:3], min(values[3:])]
    visible = ((raw[:, :, 3] >= .5) & (raw[:, :, :2] >= 0).all(2)
               & (raw[:, :, :2] <= 1).all(2))
    core = [JOINTS.index(j) for j in REQUIRED]
    if (visible[:, core].mean(0) < .8).any() or visible[:, core].all(1).mean() < .75:
        return None, unavailable("visibility", "양쪽 어깨·골반·무릎·발목이 계속 보이도록 촬영하세요.")
    # Reject long hidden intervals, including the beginning/end of the recording.
    for j in range(len(JOINTS)):
        good = timestamps[visible[:, j]]
        if len(good) < 2 or np.diff(np.r_[timestamps[0], good, timestamps[-1]]).max() > .5:
            return None, unavailable("occlusion", "관절이 오래 가려졌습니다. 발끝까지 보이는 구도로 다시 촬영하세요.")
    # Reject stationary input. Values are relative to the feet and torso length.
    hip = raw[:, [JOINTS.index(j) for j in (23, 24)], 1].mean(1)
    ankle = raw[:, [JOINTS.index(j) for j in (27, 28)], 1].mean(1)
    shoulder = raw[:, [JOINTS.index(j) for j in (11, 12)], 1].mean(1)
    valid = visible[:, core].all(1)
    torso = float(np.median(np.abs(hip[valid]-shoulder[valid])))
    movement = float(np.ptp(np.percentile((hip-ankle)[valid], [5, 95])))
    if torso <= .02 or movement/torso < .12:
        return None, unavailable("no_movement", "앉았다 일어나는 움직임이 확인되지 않았습니다. 스쿼트 한 번을 촬영하세요.")
    query = np.linspace(timestamps[0], timestamps[-1], round(duration*30)+1)
    uniform = np.zeros((len(query), len(JOINTS), 4), dtype=np.float32)
    for j in range(len(JOINTS)):
        good = visible[:, j]
        for axis in range(3):
            uniform[:, j, axis] = np.interp(query, timestamps[good], raw[good, j, axis])
        # Only short gaps survived the checks above; coordinates now interpolated.
        uniform[:, j, 3] = 1
    sequence, reason = repetition_sequence(uniform, 0, len(uniform)-1, width, height)
    if sequence is None:
        return None, unavailable(reason, "관절 데이터를 만들지 못했습니다. 구도를 확인하세요.")
    return sequence, None


def assess_frames(frames, predictor, orientation="front"):
    sequence, rejection = live_sequence(frames)
    if rejection:
        return rejection
    return predictor.predict_sequence(sequence, orientation)


class Recording:
    """Bounded, explicitly triggered recording; countdown lets the user step back."""
    def __init__(self, countdown=5., seconds=6.):
        if not 1 <= countdown <= 15 or not 2 <= seconds <= 15:
            raise ValueError("준비 시간은 1~15초, 촬영 시간은 2~15초로 지정하세요.")
        self.countdown, self.seconds = countdown, seconds
        self.reset()

    def reset(self):
        self.state, self.frames, self.deadline = "preview", [], None

    def start(self, now):
        self.frames = []
        self.state, self.deadline = "countdown", now+self.countdown

    def push(self, frame):
        now = frame["timestamp_s"]
        if self.state == "countdown" and now >= self.deadline:
            self.state, self.deadline = "recording", now+self.seconds
        if self.state == "recording":
            self.frames.append(frame)
            if now >= self.deadline or len(self.frames) >= 1800:
                return self.finish()
        return None

    def finish(self):
        if self.state != "recording":
            return None
        frames, self.frames = self.frames, []
        self.state = "result"
        return frames


class Panel:
    """Small cached text strip; preserves the full camera image without cropping."""
    def __init__(self):
        from PIL import ImageFont
        paths = ["/System/Library/Fonts/AppleSDGothicNeo.ttc",
                 "C:/Windows/Fonts/malgun.ttf", "/usr/share/fonts/truetype/nanum/NanumGothic.ttf"]
        font = next((p for p in paths if Path(p).exists()), None)
        self.korean = font is not None
        self.font = ImageFont.truetype(font, 23) if font else ImageFont.load_default()
        self.key, self.cached = None, None

    def image(self, lines):
        from PIL import Image, ImageDraw
        key = tuple(lines)
        if key != self.key:
            strip = Image.new("RGB", (960, 205), (20, 25, 34))
            draw = ImageDraw.Draw(strip)
            for i, line in enumerate(lines):
                draw.text((18, 8+31*i), line, font=self.font, fill=(235, 240, 250))
            self.cached, self.key = np.asarray(strip)[:, :, ::-1].copy(), key
        return self.cached


def run(args):
    import cv2
    if getattr(args, "save_poses", False) and not getattr(args, "diagnostics", None):
        raise ValueError("--save-poses 는 --diagnostics 폴더와 함께 사용하세요.")
    if getattr(args, "diagnostics", None) and args.mode != "auto":
        raise ValueError("감지 진단 기록은 자동 모드에서 사용하세요.")
    predictor = QualityPredictor(args.checkpoint)
    recording = Recording(args.countdown, args.seconds)
    automatic = args.mode == "auto"
    segmenter = AutoSquat(getattr(args, "sensitivity", "balanced"))
    panel = Panel()
    screen = SquatScreen() if automatic else None
    output = open(args.output, "x", encoding="utf-8") if args.output else None
    cap, pose = None, None
    diagnostics = None
    window = "JellyGym - My squat (experimental)"
    commands = deque()
    result = None
    origin, sequence, count = time.perf_counter(), 0, 0
    processed = deque(maxlen=60)
    print("카메라 연결 중입니다. macOS 카메라 접근 요청이 나오면 허용하세요.", flush=True)
    if automatic:
        print("자동 모드: 전신을 보이고 약 1초 서서 준비 → 스쿼트 → 다시 서면 판정. 반복마다 버튼을 누르지 않아도 됩니다.", flush=True)
        print("화면 상단의 큰 안내를 따라 하세요. 준비 진행/관절 상태/움직임 막대를 표시합니다.", flush=True)
        print("화면 아래 버튼 또는 Space: 일시정지·재개 · C: 다시 준비 · Q: 종료", flush=True)
    else:
        print(f"창 클릭 → Space → {args.countdown:g}초 준비 → {args.seconds:g}초 동안 스쿼트 1회 → 판정. C 취소 / Q 종료", flush=True)
    print("영상은 저장하지 않습니다. 모델 예측은 실험용이며 웹캠 정확도는 검증되지 않았습니다.", flush=True)
    try:
        if getattr(args, "diagnostics", None):
            diagnostics = SquatDiagnostics(args.diagnostics, segmenter, getattr(args, "save_poses", False))
            screen.storage = "poses" if getattr(args, "save_poses", False) else "events"
            print(f"진단 기록: {diagnostics.directory.resolve()} (영상 없음, 자동 학습 없음)", flush=True)
        pose = PoseExtractor(args.pose_model)
        cap = LatestFrameCamera(args.camera, CameraOptions(args.width, args.height, 30., args.rotation))
        cv2.namedWindow(window, cv2.WINDOW_AUTOSIZE)
        def on_mouse(event, x, y, flags, param):
            if event == cv2.EVENT_LBUTTONDOWN:
                command = screen.hit_test(x, y) if automatic else ("space" if y < 205 else None)
                if command:
                    commands.append(command)
        cv2.setMouseCallback(window, on_mouse)

        def complete(frames=None, rejection=None, rep_number=None, motion=None):
            nonlocal result
            result = rejection if rejection is not None else assess_frames(frames, predictor, args.view)
            if motion is not None:
                result = {**result, "motion": motion}
            if rep_number is not None:
                result = {**result, "rep_number": rep_number}
            message = ("올바름" if result["prediction"] == "correct" else "틀림") if result["status"] == "predicted" else result["message"]
            print("모델 예측 (실험용): " + message if result["status"] == "predicted" else "판정 보류: " + message, flush=True)
            if result["status"] == "predicted":
                print(f"올바름 model score: {result['model_score_correct']:.4f} (자세 점수 아님)", flush=True)
            if output:
                output.write(json.dumps({**result,
                                         "mode": "webcam_auto_repetition" if automatic else "webcam_manual_repetition",
                                         "processed_frames":len(frames) if frames is not None else 0,
                                         "start_s":frames[0]["timestamp_s"] if frames else None,
                                         "end_s":frames[-1]["timestamp_s"] if frames else None}, ensure_ascii=False)+"\n")
                output.flush()

        while True:
            packet = cap.read(sequence)
            sequence = packet.sequence
            frame = pose.extract(packet.image, packet.received_at-origin, count)
            count += 1
            processed.append(packet.received_at)
            if automatic:
                event = segmenter.push(frame)
                if event is not None:
                    complete(**event)
                if diagnostics:
                    diagnostics.frame(frame, segmenter, event, result)
            else:
                done = recording.push(frame)
                if done is not None:
                    complete(done)
            fps = (len(processed)-1)/(processed[-1]-processed[0]) if len(processed)>1 else 0.
            image = packet.image
            draw_pose(image, frame)
            if automatic:
                display = screen.render(image, segmenter, result, fps)
            else:
                visible = all(len(frame["landmarks"])>j and frame["landmarks"][j]
                              and min(frame["landmarks"][j]["visibility"], frame["landmarks"][j]["presence"])>=.5
                              and 0 <= frame["landmarks"][j]["x"] <= 1 and 0 <= frame["landmarks"][j]["y"] <= 1
                              for j in REQUIRED)
                remaining = max(0, math.ceil(recording.deadline-frame["timestamp_s"])) if recording.deadline else 0
                if panel.korean:
                    status = {"preview":"Space / 위 안내 영역 클릭: 시작", "countdown":f"준비 {remaining}초 · 뒤로 이동해 서 있으세요",
                              "recording":f"촬영 중 {remaining}초 · 스쿼트 한 번 후 서서 기다리세요", "result":"Space / 위 안내 영역 클릭: 다시 촬영"}[recording.state]
                    decision = "스쿼트 한 번을 촬영하면 모델이 예측합니다."
                    if result:
                        decision = ("모델 예측: " + ("올바름" if result["prediction"]=="correct" else "틀림") + " (실험용)") if result["status"]=="predicted" else "판정 보류: " + result["message"]
                    score = f"올바름 model score {result['model_score_correct']:.4f} · 자세 점수 아님" if result and result["status"]=="predicted" else "본인 동작의 정답은 알 수 없으며, 모델 예측만 표시합니다."
                    lines = ["내 스쿼트 확인 · 수동 촬영 · 웹캠 성능 미검증", status, decision, score,
                             ("양쪽 관절 추적 중" if visible else "양쪽 어깨·무릎·발목이 보이도록 구도를 맞추세요") + f" | 처리 {fps:.0f} FPS",
                             "Space: 시작/촬영 종료 · C: 취소 · Q/Esc: 종료 · 전신이 나오게 정면/45도"]
                else:
                    lines = ["My squat - experimental, webcam accuracy unvalidated", f"{recording.state} | {remaining}s | {fps:.0f} FPS",
                             f"Prediction: {result['prediction']}" if result and result['status']=='predicted' else "Keep shoulders, knees and feet visible; perform ONE squat",
                             result.get('reason','') if result else "No video saved",
                             "Space/click header: start (countdown) / finish recording", "C: cancel | Q/Esc: exit | Prediction is not a posture score"]
                scale = min(960/image.shape[1], 640/image.shape[0])
                preview = cv2.resize(image, (round(image.shape[1]*scale), round(image.shape[0]*scale)))
                canvas = np.zeros((preview.shape[0], 960, 3), dtype=np.uint8)
                left = (960-preview.shape[1])//2
                canvas[:, left:left+preview.shape[1]] = preview
                display = np.concatenate([panel.image(lines), canvas], axis=0)
            cv2.imshow(window, display)
            key = cv2.waitKey(1)&0xff
            if key in (ord('q'), 27) or "quit" in commands or cv2.getWindowProperty(window, cv2.WND_PROP_VISIBLE)<1:
                break
            if key == ord('c') or "reset" in commands:
                if diagnostics: diagnostics.control("reset", frame["timestamp_s"])
                recording.reset(); result = None; commands.clear()
                segmenter.reset(paused=segmenter.state == "paused")
            if key == 32:
                commands.append("space")
            if "space" in commands:
                commands.clear()
                if automatic:
                    if diagnostics: diagnostics.control("pause_toggle", frame["timestamp_s"])
                    segmenter.toggle_pause()
                    result = None
                elif recording.state == "recording":
                    complete(recording.finish())
                elif recording.state != "countdown":
                    result = None
                    recording.start(time.perf_counter()-origin)
    finally:
        try:
            if cap: cap.close()
        finally:
            try:
                if pose: pose.close()
            finally:
                cv2.destroyAllWindows()
                try:
                    if output: output.close()
                finally:
                    if diagnostics: diagnostics.close()


def main():
    parser = argparse.ArgumentParser(description="웹캠 스쿼트 자동 반복 감지 → 매회 연구용 CNN 예측")
    parser.add_argument("--mode", choices=("auto", "manual"), default="auto",
                        help="auto: 서서 준비 후 매회 자동 판정 (기본), manual: 버튼과 타이머로 촬영")
    parser.add_argument("--sensitivity", choices=("balanced", "steady", "sensitive"), default="balanced",
                        help="balanced: 게임용 기본 / steady: 작은 움직임 더 제외 / sensitive: 얕은 동작 연구용")
    parser.add_argument("--camera", type=int, default=0)
    parser.add_argument("--view", choices=("front", "half-profile"), default="front")
    parser.add_argument("--countdown", type=float, default=5., help="수동 모드 준비 시간")
    parser.add_argument("--seconds", type=float, default=6., help="수동 모드 촬영 시간")
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--height", type=int, default=720)
    parser.add_argument("--rotation", type=int, choices=(0,90,180,270), default=0)
    parser.add_argument("--checkpoint", default=CHECKPOINT)
    parser.add_argument("--pose-model", default=POSE_MODEL)
    parser.add_argument("--diagnostics", help="선택: 지정 폴더 아래 새 세션에 감지 로그 저장 (기본 저장 안 함)")
    parser.add_argument("--save-poses", action="store_true", help="진단 로그에 연속 관절 좌표도 저장. 영상/자동 학습 없음")
    parser.add_argument("--output", help="선택 사항: 예측 JSONL을 새 파일에 저장 (영상/관절 제외)")
    parser.add_argument("--check", action="store_true", help="카메라를 켜지 않고 모델/화면 구성만 확인")
    args = parser.parse_args()
    try:
        if args.check:
            QualityPredictor(args.checkpoint)
            Recording(args.countdown, args.seconds)
            CameraOptions(args.width, args.height, 30., args.rotation)
            if not Path(args.pose_model).is_file():
                raise FileNotFoundError(args.pose_model)
            screen = SquatScreen()
            screen.render(np.zeros((360, 640, 3), dtype=np.uint8), AutoSquat(), None, 0)
            print("모델 복원/화면 구성 확인 완료. 카메라는 켜지 않았습니다.")
        else:
            run(args)
    except KeyboardInterrupt:
        return 0
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"실행하지 못했습니다: {exc}")
        print("카메라 오류면 다른 촬영 앱을 닫고 macOS 카메라 권한을 확인하세요. --camera 1로 다른 카메라를 선택할 수 있습니다.")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
