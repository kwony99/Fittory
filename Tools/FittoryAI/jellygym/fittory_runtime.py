"""Camera/model owner for scene-directed Fittory gameplay."""
import argparse
import base64
from collections import deque
import time
import uuid

import numpy as np

from .camera import CameraOptions, LatestFrameCamera
from .pose import PoseExtractor, draw_pose
from .quality_camera import CHECKPOINT, POSE_MODEL, Panel, QualityPredictor
from .fittory_session import FittorySession, load_config
from .fittory_transport import FittoryServer


def run(args):
    import cv2
    config = load_config(args.config)
    session = FittorySession(config, QualityPredictor(args.checkpoint), args.view)
    options = CameraOptions(args.width, args.height, 30., args.rotation)
    if args.scene:
        ack = session.command({'request_id': uuid.uuid4().hex, 'action': 'set_scene', 'scene_id': args.scene}, 0.)
        if not ack['ok']: raise ValueError(ack['error'])
    if args.check:
        from pathlib import Path
        if not Path(args.pose_model).is_file(): raise FileNotFoundError(args.pose_model)
        print('Fittory 장면 설정과 저장 모델 확인 완료. 카메라/서버 실행 없음.')
        return
    panel = Panel() if not args.headless else None
    camera = pose = None
    origin = time.perf_counter()
    sequence = count = 0
    last_preview = -1.
    preview = None
    times = deque(maxlen=60)
    last_events = 0
    window = 'Fittory - Squat gameplay'
    try:
        with FittoryServer(args.ws_port) as server:
            print(f'Fittory 결과/명령 연결: ws://127.0.0.1:{server.port}', flush=True)
            print('Unreal 없이: 1 점프 / 2 증기 / 3 드론 이동 / 4 드론 유지 / 5 출구', flush=True)
            print('D 시범 확인 완료 / Space 일시정지·재개 / C 기준 재설정 / Q 종료', flush=True)
            print('모델은 연구용입니다. 낮은 자세 유지 감지는 자세 품질 평가와 별개입니다.', flush=True)
            pose = PoseExtractor(args.pose_model)
            camera = LatestFrameCamera(args.camera, options)
            while True:
                packet = camera.read(sequence)
                sequence = packet.sequence
                t = packet.received_at-origin
                frame = pose.extract(packet.image, t, count)
                count += 1
                for command in server.drain_commands():
                    session.command(command, t)
                state = session.step(frame)
                for event in state['events']:
                    if event['sequence'] > last_events:
                        print(f"[{state['scene_id']}] {event['type']} {event.get('action', event.get('reason', ''))}", flush=True)
                last_events = state['last_event_sequence']
                # Optional latest JPEG preview: no video is saved, and UE never
                # opens the camera a second time. Raw coordinates stay in Python.
                if args.stream_preview and t-last_preview >= .1:
                    source = packet.image
                    scale = min(480/source.shape[1], 480/source.shape[0], 1.)
                    pixels = cv2.resize(source, (round(source.shape[1]*scale), round(source.shape[0]*scale)))
                    ok, encoded = cv2.imencode('.jpg', pixels, [cv2.IMWRITE_JPEG_QUALITY, 65])
                    if ok and encoded.nbytes <= 150000:
                        preview = {'frame_id': sequence, 'timestamp_s': t, 'width': pixels.shape[1], 'height': pixels.shape[0],
                                   'jpeg_base64': base64.b64encode(encoded).decode('ascii')}
                    last_preview = t
                if preview is not None: state['preview'] = preview
                state['capture_to_result_ms'] = (time.perf_counter()-packet.received_at)*1000
                server.emit(state)
                if args.headless: continue
                times.append(packet.received_at)
                fps = (len(times)-1)/(times[-1]-times[0]) if len(times)>1 else 0.
                if panel.korean:
                    lines = [f"Fittory · {session.scene_id or '장면 대기'} · {session.stage}",
                             state['feedback'],
                             f"인정 {state['accepted_repetitions']}회 · 유지 {state['hold_seconds']:.1f}초 · 진행 {state['progress']*100:.0f}%",
                             '실험용 모델 · 유지 감지는 낮은 자세 관측이며 자세 점수가 아닙니다.',
                             f'1 점프 · 2 증기 · 3 드론 이동 · 4 드론 유지 · 5 출구 | {fps:.0f} FPS',
                             'D: 시범 확인 완료 · Space: 일시정지 · C: 기준 재설정 · Q: 종료']
                else:
                    lines = [f"Fittory | {session.scene_id} | {session.stage}",
                             f"Tracking {state['tracking_valid']} | {state['phase']}",
                             f"Reps {state['accepted_repetitions']} | Hold {state['hold_seconds']:.1f}s | {state['progress']*100:.0f}%",
                             'Experimental model; low-pose hold is NOT form quality.',
                             '1 jump | 2 steam | 3 drone move | 4 drone hold | 5 exit',
                             'D: demo finished | Space: pause/resume | C: recalibrate | Q: quit']
                pixels = packet.image
                draw_pose(pixels, frame)
                scale = min(960/pixels.shape[1], 640/pixels.shape[0])
                pixels = cv2.resize(pixels, (round(pixels.shape[1]*scale), round(pixels.shape[0]*scale)))
                canvas = np.zeros((pixels.shape[0], 960, 3), dtype=np.uint8)
                left = (960-pixels.shape[1])//2
                canvas[:, left:left+pixels.shape[1]] = pixels
                cv2.imshow(window, np.concatenate([panel.image(lines), canvas]))
                key = cv2.waitKey(1)&255
                if key in (ord('q'), 27) or cv2.getWindowProperty(window, cv2.WND_PROP_VISIBLE)<1: break
                command = None
                scenes = ('jump_charge','steam_hold','drone_move','drone_hold','exit_hold')
                if ord('1') <= key <= ord('5'):
                    command = {'action':'set_scene', 'scene_id':scenes[key-ord('1')]}
                elif key == ord('d'): command = {'action':'demo_finished'}
                elif key == ord('c'): command = {'action':'recalibrate'}
                elif key == 32: command = {'action':'resume' if session.stage=='paused' else 'pause'}
                if command:
                    session.command({**command, 'request_id':uuid.uuid4().hex, 'mission_id':session.mission_id}, t)
    finally:
        try:
            if camera: camera.close()
        finally:
            if pose: pose.close()
            if not args.headless: cv2.destroyAllWindows()


def main():
    parser = argparse.ArgumentParser(description='Fittory 스쿼트 장면 입력 + Unreal 연결')
    parser.add_argument('--config', default='configs/fittory_squat.json')
    parser.add_argument('--scene', help='로컬 시험 장면. 생략하면 Unreal 명령 대기')
    parser.add_argument('--ws-port', type=int, default=8767)
    parser.add_argument('--camera', type=int, default=0)
    parser.add_argument('--width', type=int, default=1280)
    parser.add_argument('--height', type=int, default=720)
    parser.add_argument('--rotation', type=int, choices=(0,90,180,270), default=0)
    parser.add_argument('--view', choices=('front','half-profile'), default='front')
    parser.add_argument('--checkpoint', default=CHECKPOINT)
    parser.add_argument('--pose-model', default=POSE_MODEL)
    parser.add_argument('--headless', action='store_true')
    parser.add_argument('--stream-preview', action='store_true', help='Unreal 카메라 UI용 축소 JPEG 전송 (기본 꺼짐)')
    parser.add_argument('--check', action='store_true', help='카메라 없이 모델/설정 확인')
    args = parser.parse_args()
    try:
        run(args)
    except KeyboardInterrupt:
        return 0
    except (OSError, RuntimeError, ValueError, KeyError) as exc:
        print(f'실행 실패: {exc}')
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
