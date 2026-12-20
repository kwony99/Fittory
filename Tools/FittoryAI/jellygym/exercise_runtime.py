"""Webcam + local Unreal protocol for squat and stationary lunge research."""
import argparse
from collections import deque
from datetime import datetime, timezone
import gzip
import json
import os
from pathlib import Path
import time
import uuid

import numpy as np

from .camera import CameraOptions, LatestFrameCamera
from .exercise_model import CHECKPOINT, ExercisePredictor
from .exercise_session import ExerciseSession, PROTOCOL
from .exercise_ui import ExerciseScreen
from .fittory_transport import FittoryServer
from .pose import PoseExtractor, draw_pose
from .quality_camera import POSE_MODEL
from .storage import digest, write_json
from .live_preview import LivePreview


class Trace:
    """Opt-in pose trace. Model guesses are explicitly not human training labels."""
    def __init__(self, root, save_poses, checkpoint, exercise, target, sensitivity="balanced", judging="game",
                 squat_depth_multiplier=1.1, start_paused=False):
        self.directory = Path(root) / (datetime.now().strftime("%Y%m%d_%H%M%S")+"_"+uuid.uuid4().hex[:8])
        self.directory.mkdir(parents=True, exist_ok=False)
        self.events = (self.directory / "events.jsonl").open("w")
        self.poses = gzip.open(self.directory / "poses.jsonl.gz", "wt") if save_poses else None
        self.last_event = 0
        write_json(self.directory / "manifest.json", dict(protocol=PROTOCOL,
                   created_utc=datetime.now(timezone.utc).isoformat(), checkpoint=str(Path(checkpoint).resolve()),
                   checkpoint_sha256=digest(checkpoint), exercise=exercise, target=target, sensitivity=sensitivity,
                   judging=judging, policy_version=2, squat_depth_multiplier=squat_depth_multiplier,
                   start_paused=start_paused, video_saved=False, poses_saved=save_poses,
                   online_learning=False, human_label=None))

    def control(self, command, now):
        record = dict(type="control", timestamp_s=now, command=command)
        self.events.write(json.dumps(record, ensure_ascii=False, allow_nan=False)+"\n")
        if self.poses:
            self.poses.write(json.dumps(record, ensure_ascii=False, allow_nan=False)+"\n")

    def frame(self, frame, state):
        if self.poses:
            self.poses.write(json.dumps(dict(type="frame", frame=frame), allow_nan=False)+"\n")
        for event in state["events"]:
            if event["sequence"] > self.last_event:
                self.events.write(json.dumps({**event, "human_label": None}, ensure_ascii=False, allow_nan=False)+"\n")
        self.last_event = state["last_event_sequence"]
        self.events.flush()

    def close(self):
        self.events.close()
        if self.poses:
            self.poses.close()


def replay(directory):
    root = Path(directory)
    info = json.loads((root / "manifest.json").read_text())
    checkpoint = Path(info["checkpoint"])
    if digest(checkpoint) != info["checkpoint_sha256"]:
        raise ValueError("Replay checkpoint changed")
    if not info["poses_saved"]:
        raise ValueError("관절 기록이 없습니다. --record DIR --save-poses로 기록하세요.")
    # Traces made before the game policy existed used the strict quality gate.
    session = ExerciseSession(ExercisePredictor(checkpoint), info["exercise"], info["target"], info["sensitivity"],
                              info.get("judging", "strict"), info.get("squat_depth_multiplier", 1.),
                              info.get("start_paused", False))
    frames = 0
    with gzip.open(root / "poses.jsonl.gz", "rt") as stream:
        for line in stream:
            row = json.loads(line)
            if row["type"] == "control":
                session.command({**row["command"], "mission_id": session.mission_id}, row["timestamp_s"])
            else:
                session.step(row["frame"])
                frames += 1
    return dict(frames=frames, exercise=session.exercise, attempted=session.attempted,
                accepted=session.accepted, rejected=session.rejected, uncertain=session.uncertain,
                wrong_exercise=session.wrong, stage=session.stage, judging=session.judging,
                replay=True, webcam_accuracy_validated=False)


def run(args, stop_event=None, on_ready=None):
    import cv2
    if args.replay:
        print(json.dumps(replay(args.replay), ensure_ascii=False, indent=2))
        return
    if args.save_poses and not args.record:
        raise ValueError("--save-poses는 --record DIR와 함께 사용하세요.")
    if not Path(args.pose_model).is_file():
        raise FileNotFoundError(args.pose_model)
    predictor = ExercisePredictor(args.checkpoint)
    session = ExerciseSession(predictor, args.exercise, args.target, args.sensitivity, args.judging,
                              args.squat_depth_multiplier, getattr(args, "wait_scene", False))
    preview = LivePreview(getattr(args, "preview_fps", 10.), getattr(args, "preview_mirror", True),
                          getattr(args, "preview_skeleton", False),
                          getattr(args, "preview_aspect", 0.)) if getattr(args, "stream_preview", False) else None
    screen = ExerciseScreen() if not args.headless or args.check else None
    options = CameraOptions(args.width, args.height, 30., args.rotation)
    if args.check:
        # Load and execute the network without opening a camera or network socket.
        sample = np.tile(np.array([-.3,-1,.3,-1,-.2,0,.2,0,-.2,1,.2,1,-.2,2,.2,2], dtype=np.float32), (48,1))
        predictor.predict(sample)
        if args.preview_file:
            state = session.step(dict(timestamp_s=0., width=1280, height=720, landmarks=[]))
            output = Path(args.preview_file)
            output.parent.mkdir(parents=True, exist_ok=True)
            if not cv2.imwrite(str(output), screen.render(np.zeros((720,1280,3), np.uint8), state, 0)):
                raise OSError("Preview could not be saved")
        print("스쿼트·제자리 런지 모델 추론/화면 설정 확인 완료. 카메라·서버 실행 없음.")
        return
    camera = pose = trace = runner = speech = None
    pump_window = None
    origin = time.perf_counter()
    sequence = count = last_event = 0
    times, clicks = deque(maxlen=60), deque(maxlen=8)
    lag_ms, loop_times, report_at = [], deque(maxlen=30), time.perf_counter()
    window = "Fittory - Squat and stationary lunge"
    try:
        if stop_event is not None and stop_event.is_set():
            return
        if getattr(args, "tts", False):
            from .speech import SpeechCoach
            speech = SpeechCoach(getattr(args, "tts_voice", None))
        if args.record:
            trace = Trace(args.record, args.save_poses, args.checkpoint, args.exercise, args.target, args.sensitivity,
                          args.judging, args.squat_depth_multiplier, getattr(args, "wait_scene", False))
            print("기록 폴더:", trace.directory, flush=True)
        with FittoryServer(args.ws_port, protocol=PROTOCOL) as server:
            print(f"Unreal 연결 ws://127.0.0.1:{server.port} · {PROTOCOL}", flush=True)
            print("1 스쿼트 / 2 제자리 런지 / Space 일시정지 / C 다시 준비 / R 새 미션 / Q 종료", flush=True)
            print("일반 게임 모드: 완료한 운동이 맞으면 인정, 자세 예측은 참고입니다." if args.judging == "game"
                  else "엄격 시험 모드: 자세 모델 점수도 횟수 인정에 사용합니다.", flush=True)
            if screen:
                cv2.namedWindow(window, cv2.WINDOW_AUTOSIZE)
                cv2.setMouseCallback(window, lambda e,x,y,flags,param:
                    clicks.append(screen.hit_test(x,y)) if e == cv2.EVENT_LBUTTONUP else None)
            elif os.name == "nt":
                # Headless on Windows still needs one HighGUI window: cv2.waitKey is
                # a no-op without a window, and without its message pump the Media
                # Foundation capture stalls or delivers dark frames. 1 px, off-screen.
                pump_window = "Fittory camera pump"
                cv2.namedWindow(pump_window, cv2.WINDOW_NORMAL)
                cv2.resizeWindow(pump_window, 1, 1)
                cv2.moveWindow(pump_window, -10000, -10000)
                cv2.imshow(pump_window, np.zeros((1, 1, 3), np.uint8))
                cv2.waitKey(1)
            pose = PoseExtractor(args.pose_model)
            if stop_event is not None and stop_event.is_set():
                return
            camera = LatestFrameCamera(args.camera, options)
            if getattr(args, "runner_osc", False):
                from .runner_input import RunnerOSC
                runner = RunnerOSC(getattr(args, "osc_port", 7000))
            ready_sent = False
            stalls = 0
            # Windows capture watchdog: after a stall the stream can resume
            # all-black with its exposure loop crippled, and it never recovers
            # on its own. Reopening the device restores it in about a second.
            dark_checks = dark_at = reopens = 0
            while stop_event is None or not stop_event.is_set():
                try:
                    packet = camera.read(sequence)
                except RuntimeError as exc:
                    # A starved reader thread (engine rendering on the same PC)
                    # is a hiccup, not a device failure: a dead backend sets
                    # camera.error and still aborts below.
                    if camera.error is not None or stalls >= 5:
                        raise
                    stalls += 1
                    print(f"카메라 프레임 지연({stalls}/5): {exc} - 계속 기다립니다.", flush=True)
                    continue
                stalls = 0
                sequence = packet.sequence
                now = packet.received_at-origin
                if now-dark_at >= 2.:
                    dark_at = now
                    dark_checks = dark_checks+1 if float(packet.image[::8, ::8].mean()) < 5. else 0
                    if dark_checks >= 3 and reopens < 6:
                        dark_checks, reopens = 0, reopens+1
                        print(f"검은 영상이 계속됩니다. 카메라를 다시 엽니다 ({reopens}/6).", flush=True)
                        try:
                            camera.close()
                        except RuntimeError as exc:
                            print(f"이전 카메라 정리 실패: {exc}", flush=True)
                        camera = LatestFrameCamera(args.camera, options)
                        sequence = 0
                        continue
                frame = pose.extract(packet.image, now, count)
                count += 1
                commands = server.drain_commands()
                while clicks:
                    action = clicks.popleft()
                    if action == "quit":
                        return
                    if action in ("squat", "lunge"):
                        command = dict(action="set_scene", scene_id=action)
                    elif action:
                        command = dict(action=("resume" if session.stage == "paused" else "pause") if action == "pause"
                                       else "recalibrate" if action == "calibrate" else action)
                    else:
                        continue
                    commands.append({**command, "request_id": uuid.uuid4().hex, "mission_id": session.mission_id})
                for command in commands:
                    ack = session.command(command, now)
                    if not ack["ok"]:
                        print(f"명령 거부: {command.get('action')} - {ack.get('error')}", flush=True)
                    if trace and ack["ok"]:
                        trace.control(command, now)
                state = session.step(frame)
                if speech:
                    state["speech"] = speech.update(state)
                state["storage"] = "poses" if args.save_poses else "events" if trace else "memory_only"
                if trace:
                    trace.frame(frame, state)
                if runner:
                    runner.update(frame, enabled=not session.scene_requested or session.stage == "complete")
                if preview:
                    pixels = preview.update(packet.image, frame, sequence)
                    if pixels:
                        state["preview"] = pixels
                state["capture_to_result_ms"] = (time.perf_counter()-packet.received_at)*1000
                lag_ms.append(state["capture_to_result_ms"])
                loop_times.append(time.perf_counter())
                if loop_times[-1]-report_at >= 5.:
                    report_at = loop_times[-1]
                    rate = (len(loop_times)-1)/(loop_times[-1]-loop_times[0]) if len(loop_times) > 1 else 0.
                    print(f"[상태] 처리 {rate:.1f}fps · 처리지연 {max(lag_ms):.0f}ms · 미션 {'켜짐' if session.scene_requested else '꺼짐'}", flush=True)
                    lag_ms.clear()
                server.emit(state)
                if not ready_sent and on_ready:
                    on_ready()
                    ready_sent = True
                for event in state["events"]:
                    if event["sequence"] > last_event:
                        print(json.dumps(event, ensure_ascii=False), flush=True)
                last_event = state["last_event_sequence"]
                if not screen:
                    # Headless still pumps the OS message queue and yields the
                    # GIL for 1 ms: on Windows the capture backend needs both to
                    # keep delivering frames when no highgui window exists.
                    cv2.waitKey(1)
                    continue
                times.append(packet.received_at)
                fps = (len(times)-1)/(times[-1]-times[0]) if len(times)>1 else 0.
                draw_pose(packet.image, frame)
                cv2.imshow(window, screen.render(packet.image, state, fps))
                key = cv2.waitKey(1) & 255
                if key in (27, ord("q")) or cv2.getWindowProperty(window, cv2.WND_PROP_VISIBLE) < 1:
                    break
                keymap = {ord("1"): "squat", ord("2"): "lunge", 32: "pause", ord("c"): "calibrate", ord("r"): "restart"}
                if key in keymap:
                    clicks.append(keymap[key])
    finally:
        try:
            if camera:
                camera.close()
        finally:
            if speech:
                speech.close()
            if pose:
                pose.close()
            if runner:
                runner.close()
            if trace:
                trace.close()
            if screen or pump_window:
                cv2.destroyAllWindows()


def parse_args(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--exercise", choices=("squat", "lunge"), default="squat")
    p.add_argument("--target", type=int, default=5, help="개발용 목표 횟수; 최종 게임 설정이 아님")
    p.add_argument("--checkpoint", default=CHECKPOINT)
    p.add_argument("--pose-model", default=POSE_MODEL)
    p.add_argument("--camera", type=int, default=0)
    p.add_argument("--width", type=int, default=1280)
    p.add_argument("--height", type=int, default=720)
    p.add_argument("--rotation", type=int, choices=(0,90,180,270), default=0)
    p.add_argument("--sensitivity", choices=("balanced", "steady", "sensitive"), default="balanced")
    p.add_argument("--squat-depth-multiplier", type=float, default=1.1,
                   help="스쿼트 최소 하강량 배율. 기본 1.1: 이전보다 10%% 증가; 런지에는 미적용")
    p.add_argument("--judging", choices=("game", "strict"), default="game",
                   help="game: 완료한 운동 인정·자세는 참고 / strict: 기존 자세 모델 기준까지 적용")
    p.add_argument("--ws-port", type=int, default=8768)
    p.add_argument("--headless", action="store_true")
    p.add_argument("--wait-scene", action="store_true", help="운동 판정을 대기하고 Unreal StartScene 명령으로 시작")
    p.add_argument("--stream-preview", action="store_true", help="같은 웹캠의 축소 JPEG를 Unreal에 전송; 저장 안 함")
    p.add_argument("--preview-fps", type=float, default=10., help="미리보기 전송 갱신 속도 1~15; 기본 10")
    p.add_argument("--preview-mirror", action=argparse.BooleanOptionalAction, default=True)
    p.add_argument("--preview-aspect", type=float, default=0.,
                   help="전송 영상만 가로/세로 비율로 중앙 크롭; 0은 원본 비율 (예: 0.75는 세로 3:4)")
    p.add_argument("--preview-skeleton", action="store_true", help="전송 영상에 관절 선 표시")
    p.add_argument("--runner-osc", action="store_true", help="운동 미션 외 구간에서 기존 OSC 점프/숙이기 전송")
    p.add_argument("--tts", action="store_true", help="설치된 한국어 음성으로 운동 코칭 재생 (Windows/macOS)")
    p.add_argument("--tts-voice", help="한국어 TTS 음성 이름; 기본은 설치된 한국어 음성")
    p.add_argument("--osc-port", type=int, default=7000)
    p.add_argument("--check", action="store_true")
    p.add_argument("--preview-file", help="--check와 함께 UI 미리보기 저장")
    p.add_argument("--record", help="선택: 동작 이벤트 로그를 저장할 상위 폴더")
    p.add_argument("--save-poses", action="store_true", help="선택: 관절 좌표도 저장; 영상 저장/자동 학습 없음")
    p.add_argument("--replay", help="--save-poses로 저장한 기록 폴더 재실행")
    return p.parse_args(argv)


def main():
    args = parse_args()
    try:
        run(args)
    except KeyboardInterrupt:
        return 0
    except (OSError, RuntimeError, ValueError, KeyError) as exc:
        print(f"실행 실패: {exc}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
