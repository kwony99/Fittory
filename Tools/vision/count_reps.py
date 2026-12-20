import time
import math
import cv2
import mediapipe as mp
from pythonosc.udp_client import SimpleUDPClient

# ---------------- 설정 ----------------
MODEL      = 'pose_landmarker_lite.task'
DOWN_ANGLE = 150
UP_ANGLE   = 60
VIS_MIN    = 0.5
SHOULDER, ELBOW, WRIST = 12, 14, 16

OSC_IP   = '127.0.0.1'      # 같은 컴퓨터 안
OSC_PORT = 7000             # 언리얼과 반드시 같아야 한다
osc = SimpleUDPClient(OSC_IP, OSC_PORT)

BaseOptions           = mp.tasks.BaseOptions
PoseLandmarker        = mp.tasks.vision.PoseLandmarker
PoseLandmarkerOptions = mp.tasks.vision.PoseLandmarkerOptions
VisionRunningMode     = mp.tasks.vision.RunningMode


def vis(lm):
    v = getattr(lm, 'visibility', None)
    return 1.0 if v is None else v


def angle_of(a, b, c):
    ax, ay = a.x - b.x, a.y - b.y
    cx, cy = c.x - b.x, c.y - b.y
    na = math.hypot(ax, ay)
    nc = math.hypot(cx, cy)
    if na == 0 or nc == 0:
        return None
    cos = max(-1.0, min(1.0, (ax * cx + ay * cy) / (na * nc)))
    return math.degrees(math.acos(cos))


options = PoseLandmarkerOptions(
    base_options=BaseOptions(model_asset_path=MODEL),
    running_mode=VisionRunningMode.VIDEO,
    num_poses=1)

cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
if not cap.isOpened():
    print('웹캠을 열 수 없습니다')
    raise SystemExit

count = 0
stage = None
start = time.time()
print(f'시작 - {OSC_IP}:{OSC_PORT} 로 전송 / ESC 종료 / R 초기화')

with PoseLandmarker.create_from_options(options) as landmarker:
    while True:
        ok, frame = cap.read()
        if not ok:
            break

        frame = cv2.flip(frame, 1)
        rgb   = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        ts    = int((time.time() - start) * 1000)
        result = landmarker.detect_for_video(image, ts)

        ang = None
        h, w = frame.shape[:2]

        if result.pose_landmarks:
            lms = result.pose_landmarks[0]
            s, e, r = lms[SHOULDER], lms[ELBOW], lms[WRIST]
            for lm in lms:
                cv2.circle(frame, (int(lm.x * w), int(lm.y * h)), 3, (0, 200, 0), -1)
            if min(vis(s), vis(e), vis(r)) > VIS_MIN:
                ang = angle_of(s, e, r)
                pts = [(int(p.x * w), int(p.y * h)) for p in (s, e, r)]
                cv2.line(frame, pts[0], pts[1], (0, 140, 255), 3)
                cv2.line(frame, pts[1], pts[2], (0, 140, 255), 3)
                for p in pts:
                    cv2.circle(frame, p, 9, (0, 140, 255), -1)

        if ang is not None:
            if ang > DOWN_ANGLE:
                stage = 'down'
            elif ang < UP_ANGLE and stage == 'down':
                stage = 'up'
                count += 1
                osc.send_message('/jelly/rep', count)      # ★ 언리얼로 전송
                print(f'{count} 회  →  언리얼 전송')

        cv2.rectangle(frame, (0, 0), (320, 118), (0, 0, 0), -1)
        cv2.putText(frame, f'COUNT {count}', (14, 46),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.1, (255, 255, 255), 2)
        txt = f'{ang:.0f} deg   {stage or "-"}' if ang is not None else 'arm not visible'
        cv2.putText(frame, txt, (14, 90),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.66, (0, 220, 255), 2)

        cv2.imshow('Jelly Gym - OSC sender  (ESC quit / R reset)', frame)
        k = cv2.waitKey(1) & 0xFF
        if k == 27:
            break
        if k in (ord('r'), ord('R')):
            count, stage = 0, None

cap.release()
cv2.destroyAllWindows()