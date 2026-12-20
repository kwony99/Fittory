import math
import os
import time
# CAMERA: Media Foundation의 GPU 변환을 끈다 (cv2를 불러오기 전에 정해야 함). 켜 두면 데스크탑 웹캠 화면이
# 몇 초~2분마다 소리 없이 멈췄고 (4분에 1번), 끄면 5분 동안 한 번도 안 멈췄고 여는 시간도 3~4초 → 1.5초 (11/22 측정)
os.environ.setdefault('OPENCV_VIDEOIO_MSMF_ENABLE_HW_TRANSFORMS', '0')
import cv2
import mediapipe as mp
from pythonosc.udp_client import SimpleUDPClient
# ==== CAMFEED BEGIN (언리얼 카메라 패널로 화면·상태 보내기 — 판정 로직과 무관) ====
from jellygym.camfeed import CamFeed, CALIBRATING, TRACKING, LOST, CMD_RECALIBRATE
# ==== LUNGE BEGIN (런지 판정 · 판정 숫자 기록 — 계산은 jellygym/lunge.py, 기록은 jellygym/poselog.py) ====
from jellygym.lunge import LungeWatch, StandBase, lunge_frame, lunge_step, stance_seen, LUNGE_STAG, LUNGE_STAG_Z
from jellygym.poselog import PoseLog
# ==== GATE BEGIN (모델 판단 기록 · 유사도 · 추천 — JELLY_MODEL_GATE=1 일 때만, 기본은 꺼짐. 설명은 fittory_gate.py 맨 위) ====
# 12/08 팀장님 브랜치 model-gate-v6 를 ue58 에 합침: GATE 줄을 지금 runner (squat_step · 사이드 런지 · 크로스 크런치) 에 옮겨 넣음
try:
    from fittory_gate import ModelGate
    gate = ModelGate.from_env()          # 꺼져 있거나 파일이 없으면 None → 아래 GATE 줄은 아무 일도 하지 않는다
except Exception as _e:
    gate = None
    print(f'MODEL GATE OFF ({_e})')
sq_veto = False                          # GATE: 이번 스쿼트를 모델이 다른 운동으로 봐서 막는 중
# REPORT (12/09 결과 화면, 설계 Docs/AI_Handoff/specs/2026-12-09-result-report-design.md 7-1): 언리얼이 달리기 시작 때
# 7001 로 /jelly/model/reset 을 보내면 이번 판 점수를 비우고 /jelly/model/resetok 로 답한다. 오블리크 점수엔 오블리크 1회만.
from jellygym.modelctl import ModelControl, RESETOK_ADDR   # REPORT
ctl = ModelControl.shared()              # REPORT: 포트를 못 열면 꺼진 채 (게임은 그대로, 언리얼 점수는 "—")
if gate is not None:
    gate.crunch_rule_only = True         # REPORT: 크로스 크런치 (보스 펀치) 는 오블리크 점수에 안 넣음
# ==== GATE END ====
# ==== LUNGE END ====
# 오블리크 = 서서 하는 크런치 (12/01, 계산은 jellygym/oblique.py — 기준값 CR_* 도 거기)
from jellygym.oblique import CrunchWatch, crunch_step, NO_FRAME, CR_LIFT_ON, CR_DIST_ON
# 12/07 (HANDOFF.md 40장): 보스전 · 훈련소 — 크로스 크런치 (oblique.py) · 사이드 런지 (sidelunge.py), 스쿼트 상태 머신은 squat.py
from jellygym.oblique import CrossWatch, cross_step, CX_DIST_ON
from jellygym.sidelunge import (SideLungeWatch, side_lunge_step, stand_width, SL_NO_FRAME,
                                SL_WIDE, SL_BENT, SL_STRAIGHT, SL_DOWN)
from jellygym.squat import squat_step, upright_sample, knee_angle_2d, SQ_KNEE, JumpSquatWatch, JS_FEET   # 12/15 무릎 · 점프 스쿼트 (HANDOFF.md 75장)
# 언리얼 Play로 켜지면(managed_runtime.py가 JELLY_HEADLESS=1) 이 창을 띄우지 않고 언리얼 패널로만 보여 준다.
# run.bat로 직접 켜면 지금처럼 디버그 창이 뜬다.
HEADLESS = os.environ.get('JELLY_HEADLESS') == '1'
# ==== CAMFEED END ====

# ---------------- 설정 ----------------
MODEL     = 'pose_landmarker_lite.task'
OSC_IP    = '127.0.0.1'
OSC_PORT  = 7000

CALIB_SEC = 3.0      # 캘리브레이션 시간(초)

# --- 점프 / 숙이기 (기존, 장애물 구간용) ---
JUMP_ON   = 0.12     # 코가 몸길이의 12% 위로 → 점프
JUMP_OFF  = 0.06
DUCK_ON   = 0.30     # 코가 몸길이의 30% 아래로 → 숙이기
DUCK_OFF  = 0.15

# --- 오블리크 (서서 하는 오블리크 크런치, 톱니 장애물 · 보스전 = 좌우 줄 이동, 훈련소 오블리크) ---
# 손은 머리 뒤, 한쪽 무릎을 들면서 같은 쪽 팔꿈치를 내려 무릎과 가까워지면 1회 → /jelly/stretch
#   왼쪽 무릎 · 팔꿈치 → 왼쪽 이동 (-1) / 오른쪽 → 오른쪽 이동 (+1) (거울처럼 보이는 화면 기준)
# 판정 · 기준값 (CR_LIFT_ON 등) 은 jellygym/oblique.py. 옛 옆구리 기울이기 (손 머리 위 + 상체 기울기) 는 12/01 에 지움

# --- 스쿼트 (신규) ---
# 깊이 = (지금 엉덩이 Y - 서 있을 때 엉덩이 Y) / 다리 길이
SQ_START  = 0.10     # 이만큼 내려가면 "내려가는 중"으로 본다
SQ_DOWN   = 0.22     # 이만큼 내려가야 하강 인정 (1회의 전제 조건). 12/10 0.29 -> 0.22: 보통 스쿼트가 0.25 ~ 0.28 에서 실패했음 (HANDOFF.md 53장)
SQ_UP     = 0.10     # 이만큼 올라오면 기립 완료

# --- 점프 스쿼트 (메인 스테이지 끊어진 길, 1회마다 /jelly/jumpsquat) ---
# 스쿼트 선(SQ_DOWN)까지 내려간 뒤, 일어나면서 뛰면 1회.
# 뜀 = 코가 서 있을 때보다 몸통 길이의 JS_RISE 이상 위로 (가볍게 뛰어도 인정)
# 스쿼트로 내려가 있는 동안(아래에서 잠깐 멈춰도 됨) + 일어난 뒤 JS_WINDOW초 안에 뛰어야 한다.
# (스쿼트를 끝내고 한참 뒤에 따로 뛴 점프는 일반 점프)
# 점프 스쿼트로 뛴 그 점프는 일반 점프(/jelly/jump)로 보내지 않는다 (게임에서 두 번 뛰지 않게).
JS_RISE   = 0.08
JS_WINDOW = 1.0

# --- 허리 돌리기 (워밍업, 1바퀴마다 /jelly/hipcircle) ---
# 손을 허리에 올리고(양 손목이 같은 쪽 골반 옆), 발은 고정한 채 골반을 크게 돌린다.
# 정면 카메라에서는 골반의 앞뒤 움직임이 잘 안 보여서, 골반이 좌우 끝을 한 번씩 찍으면 1바퀴로 센다.
#   (손을 허리에 두고 좌우로 크게 흔들어도 인정 — 워밍업이라 너그럽게)
# 치우침 = (엉덩이 중심 X - 어깨 중심 X) / 어깨폭   (+ 화면 오른쪽 / - 화면 왼쪽)
HIP_ON         = 0.12  # 가운데보다 이만큼 치우치면 "한쪽 끝"
HIP_OFF        = 0.05  # 가운데에서 이 안으로 지나와야 다음 끝을 받는다
HIP_HOLD       = 2     # 한쪽 끝이 이만큼 연속 프레임이어야 인정 (잘못 인식 방지)
HIP_TURN_SEC   = 4.0   # 한쪽 끝 → 반대쪽 끝이 이 시간 안이어야 1바퀴
HIP_COOLDOWN   = 0.5   # 1바퀴 뒤 다음 1바퀴까지 최소 간격(초) — 이보다 빠른 흔들림은 무시
HIP_BASE_ALPHA = 0.03  # 가운데(평소 서 있는 자세의 치우침)를 이 비율로 천천히 따라간다
HIP_POSE_GRACE = 1.0   # "손 허리" 자세를 마지막으로 본 뒤 이 시간까지 인정 (돌릴 때 손이 잠깐 가려져도)
HIP_HAND_X     = 0.55  # 손목과 같은 쪽 골반의 가로 거리 < 어깨폭 × 이 값
HIP_HAND_Y     = (0.35, 1.2)  # 손목 높이 = 어깨(0) ~ 골반(1) 사이 비율. 이 범위면 허리 부근
HIP_ELBOW_OUT  = 0.05  # 팔꿈치가 보이면: 손목보다 이만큼(어깨폭 비율) 더 바깥(옆)으로 나와 있어야 한다
HIP_VIS_MIN    = 0.3   # 이 판정만 어깨·엉덩이 신뢰도 하한을 낮춘다 (돌릴 때 가려지는 경우)

VIS_MIN     = 0.5    # 랜드마크 신뢰도 하한
LOST_FRAMES = 8      # 이만큼 연속으로 못 보면 추적 중단으로 판단

# ---------------- 랜드마크 번호 ----------------
NOSE = 0
L_SH,  R_SH  = 11, 12
L_HIP, R_HIP = 23, 24
L_KNE, R_KNE = 25, 26
L_ANK, R_ANK = 27, 28
L_WR,  R_WR  = 15, 16
L_EL,  R_EL  = 13, 14    # 팔꿈치 (허리 돌리기에서 "손 허리" 자세를 볼 때만 쓴다)

# 이 점들이 다 보여야 판정한다 (기획서 예외 B: 전신 인식)
KEY_IDS = [NOSE, L_SH, R_SH, L_HIP, R_HIP, L_KNE, R_KNE, L_ANK, R_ANK]

osc = SimpleUDPClient(OSC_IP, OSC_PORT)
if gate is not None:
    gate.attach_osc(osc)                 # GATE: JELLY_MODEL_OSC=1 일 때만 모델 판단을 언리얼로도 보낸다

BaseOptions           = mp.tasks.BaseOptions
PoseLandmarker        = mp.tasks.vision.PoseLandmarker
PoseLandmarkerOptions = mp.tasks.vision.PoseLandmarkerOptions
VisionRunningMode     = mp.tasks.vision.RunningMode


def vis(lm):
    v = getattr(lm, 'visibility', None)
    return 1.0 if v is None else v


def angle_at(a, b, c):
    """b 지점의 각도(도). 참고 표시용."""
    v1 = (a.x - b.x, a.y - b.y, getattr(a, 'z', 0.0) - getattr(b, 'z', 0.0))
    v2 = (c.x - b.x, c.y - b.y, getattr(c, 'z', 0.0) - getattr(b, 'z', 0.0))
    dot = sum(p * q for p, q in zip(v1, v2))
    n1 = math.sqrt(sum(p * p for p in v1))
    n2 = math.sqrt(sum(p * p for p in v2))
    if n1 * n2 == 0:
        return 180.0
    return math.degrees(math.acos(max(-1.0, min(1.0, dot / (n1 * n2)))))


# ==== HIPCIRCLE BEGIN (허리 돌리기 판정 — 카메라·OSC와 무관한 계산만) ====
class HipCircleCounter:
    """허리 돌리기(손 허리, 발 고정, 골반 돌리기) 1바퀴 판정.
    골반이 한쪽 끝 → 가운데를 지나 → 반대쪽 끝 = 1바퀴 (오른쪽으로 돌리든 왼쪽으로 돌리든 같음).
    update()는 1바퀴가 끝난 프레임에만 True를 돌려준다.
    """

    def __init__(self):
        self.reps = 0
        self.last_rep = -1e9
        self.reset()

    def reset(self):
        """진행만 처음부터 (reps 는 그대로)."""
        self.base = None          # 가운데 (평소 서 있는 자세의 치우침)
        self.rel = 0.0            # 지금 치우침 - 가운데  (+ 화면 오른쪽 / - 왼쪽)
        self.centered = True      # 마지막 끝 뒤에 가운데를 지나왔나
        self.cand, self.hold = 0, 0
        self.first_side, self.first_time = 0, 0.0
        self.hands_time = -1e9    # "손 허리" 자세를 마지막으로 본 시각
        self.side_now = 0

    def pose_ok(self, now):
        return now - self.hands_time <= HIP_POSE_GRACE

    def update(self, now, shift, hands_on_waist):
        """shift = (엉덩이 중심 X - 어깨 중심 X) / 어깨폭, hands_on_waist = 손이 허리에 있나."""
        if self.base is None:
            self.base = shift
        self.base += (shift - self.base) * HIP_BASE_ALPHA
        self.rel = shift - self.base
        if hands_on_waist:
            self.hands_time = now

        if abs(self.rel) <= HIP_OFF:                      # 가운데
            self.centered = True
            self.cand, self.hold, self.side_now = 0, 0, 0
            return False
        if abs(self.rel) < HIP_ON or not self.pose_ok(now):
            self.cand, self.hold = 0, 0                   # 덜 감 / 손이 허리에 없음
            return False

        side = 1 if self.rel > 0 else -1
        self.side_now = side
        if side == self.cand:
            self.hold += 1
        else:
            self.cand, self.hold = side, 1
        if self.hold < HIP_HOLD or not self.centered:
            return False

        # 한쪽 끝에 도착
        self.centered, self.hold = False, 0
        if self.first_side == -side and now - self.first_time <= HIP_TURN_SEC:
            self.first_side = 0                           # 좌·우 끝을 한 번씩 → 1바퀴
            if now - self.last_rep < HIP_COOLDOWN:
                return False
            self.reps += 1
            self.last_rep = now
            return True
        self.first_side, self.first_time = side, now      # 첫 번째 끝
        return False

    def status(self, now):
        """화면 표시용 짧은 글자."""
        side = {1: '+', -1: '-', 0: '.'}[self.side_now]
        hands = 'hands OK' if self.pose_ok(now) else 'hands?'
        return f'shift {self.rel:+.2f}/{HIP_ON:.2f}  side {side}  {hands}'


def hands_on_waist(lms, w):
    """양 손목이 같은 쪽 골반 옆(허리 높이)에 있고, 보이는 팔꿈치는 옆으로 나와 있나. 가려진 손은 빼고 본다."""
    shx = (lms[L_SH].x + lms[R_SH].x) / 2
    shy = (lms[L_SH].y + lms[R_SH].y) / 2
    hpy = (lms[L_HIP].y + lms[R_HIP].y) / 2
    shw = max(abs(lms[L_SH].x - lms[R_SH].x) * w, 1.0)
    torso = max(hpy - shy, 1e-3)
    seen = 0
    for wr_i, el_i, hip_i in ((L_WR, L_EL, L_HIP), (R_WR, R_EL, R_HIP)):
        wr = lms[wr_i]
        if vis(wr) < VIS_MIN:
            continue
        seen += 1
        t = (wr.y - shy) / torso                          # 0 = 어깨 높이, 1 = 골반 높이
        if not (HIP_HAND_Y[0] <= t <= HIP_HAND_Y[1]):
            return False
        if abs(wr.x - lms[hip_i].x) * w > HIP_HAND_X * shw:
            return False
        el = lms[el_i]
        if vis(el) >= VIS_MIN and (abs(el.x - shx) - abs(wr.x - shx)) * w < HIP_ELBOW_OUT * shw:
            return False                                  # 팔꿈치가 옆으로 안 나옴 (팔을 내린 자세)
    return seen > 0
# ==== HIPCIRCLE END ====


# ==== JUMPSQUAT BEGIN (점프 스쿼트 판정) ====
# 12/15 밤 (HANDOFF.md 75장): 판정 (JumpSquatWatch) 은 jellygym/squat.py 로 옮김 (테스트 tests/test_squat.py).
#   스쿼트 1번에 1번만 + 코가 JS_RISE 위 + 발목이 앉아 있을 때보다 다리 길이의 JS_FEET 위 (= 발이 바닥에서 떨어짐)
# ==== JUMPSQUAT END ====


options = PoseLandmarkerOptions(
    base_options=BaseOptions(model_asset_path=MODEL),
    running_mode=VisionRunningMode.VIDEO,
    num_poses=1)

# ==== CAMERA BEGIN (웹캠 읽기 — 끊기면 저절로 다시 연다. 판정 로직과 무관) ====
# 예전 (~11/22): cv2.VideoCapture(0, cv2.CAP_DSHOW)로 한 번만 열고, 연속 60번(약 2초) 못 읽으면 프로그램을 끝냈다
#   → 데스크탑 웹캠(MSMF)이 몇 초~2분마다 화면을 안 주는 일이 생겨서 언리얼 패널이 "카메라 준비 중…"에서 멈췄다.
# 지금: jellygym/camera.py 의 Camera가 따로 스레드에서 읽고, 1.5초 동안 새 화면이 안 오면 닫았다가 다시 연다
#   (다음 시도는 MSMF ↔ DirectShow를 바꿔서). 스스로 끝나지 않는다. 카메라 고르는 규칙(MSMF → DirectShow,
#   밝기 검사)도 여기로 옮겼다 (예전엔 managed_runtime.py가 이 줄을 가로채서 골랐다).
from jellygym.camera import Camera
from jellygym.priority import raise_process
raise_process()             # 12/10: 언리얼 Play 중 PC CPU 70~94 % -> 웹캠 프로그램을 '보통 이상' 으로 (보스 · 후반에 웹캠이 끊기던 것)
cam = Camera(640, 480)      # 아래 with 블록에 들어갈 때 열기 시작하고, 블록을 나가면(오류 포함) 닫는다
# ==== CAMERA END ====

# ---------------- 상태 ----------------
ready       = False          # 캘리브레이션 완료 여부
samples     = []
calib_start = time.time()
base_nose = base_hip = body = leg = 0.0
base_stag2d = base_stagz = 0.0  # LUNGE: 서 있을 때 두 발 앞뒤 벌어짐 (화면 / 3D) — 비스듬히 서 있어도 런지로 안 세게
base_width = 0.0                # 사이드 런지: 서 있을 때 두 발목 옆 거리 / 다리 길이 (캘리브레이션 평균)
vpose     = 'neutral'        # 점프/숙이기 상태
sq_state  = 'stand'          # 스쿼트 상태: stand / descend / down
tracking  = True             # 전신이 보이는가
lost_cnt  = 0
sq_count  = 0                # 화면 표시용 (실제 카운트는 언리얼이 센다)
hipc      = HipCircleCounter()  # 허리 돌리기 판정 (reps 는 화면 표시용)
jsq       = JumpSquatWatch(JS_RISE, JS_WINDOW)    # 점프 스쿼트 판정 (reps 는 화면 표시용, 발 들림 JS_FEET 는 squat.py)
lw        = LungeWatch()        # LUNGE: 뒤로 내딛는 런지 판정 (reps · left · right 는 화면 표시용, 실제 카운트는 언리얼이 센다)
sb        = StandBase()         # LUNGE: 런지 깊이 기준 = 지금 서 있는 엉덩이 높이 (캘리브레이션 값에서 시작해서 따라감)
cw        = CrunchWatch()       # 오블리크 크런치 판정 (reps · left · right 는 화면 표시용, 실제 이동 · 셈은 언리얼)
xw        = CrossWatch()        # 크로스 크런치 판정 (보스전 펀치 · 훈련소)
slw       = SideLungeWatch()    # 사이드 런지 판정 (보스전 줄 이동 · 훈련소)

flash = ('', 0.0)
start = time.time()

print(f'{OSC_IP}:{OSC_PORT} 로 전송 / R = 다시 캘리브레이션 / ESC = 종료')

# ==== CAMFEED BEGIN (준비) ====
feed = CamFeed()                      # 공유 메모리 "FittoryCamFeed" (언리얼 JellyCameraFeedSubsystem이 읽음)
plog = PoseLog.from_env()             # LUNGE: 언리얼 Play 때만 <runtime 폴더>/pose_log.csv (run.bat 은 None)
fps_avg, infer_avg, last_frame_t = 0.0, 0.0, None
feed_flash_t = 0.0
next_perf_log = time.time() + 10.0
# ==== CAMFEED END ====

with cam, PoseLandmarker.create_from_options(options) as landmarker:   # CAMERA: cam 먼저 (오류가 나도 웹캠을 닫게)
    while True:
        if ctl.take_reset():                               # REPORT: 언리얼 "비워" (카메라가 다시 열리는 중에도 답함)
            if gate is not None:
                gate.reset()
            osc.send_message(RESETOK_ADDR, 1)
            print('-- 모델 점수 비움 (언리얼) --', flush=True)
        frame = cam.read(0.1)                              # CAMERA: 아직 안 받은 새 화면, 0.1초 안에 없으면 None
        if frame is None:
            # 웹캠을 여는 중이거나 끊겨서 다시 여는 중. 끝내지 않고 기다린다 (처음 열 때는 언리얼 패널 "카메라 준비 중…",
            # 게임 중 끊김은 마지막 화면이 어둡게 멈춰 있고 가운데 도는 표시).
            feed.heartbeat()                               # CAMFEED: 파이썬은 살아 있음
            feed.hold()                                    # CAMFEED: 다시 여는 동안 마지막 화면을 어둡게 계속 (12/10, 검은 패널 대신)
            if not HEADLESS and (cv2.waitKey(1) & 0xFF) == 27:
                break                                      # run.bat 창: 기다리는 동안에도 ESC로 끝낼 수 있게
            continue
        # ==== CAMFEED BEGIN (카메라 속도) ====
        frame_t = cam.frame_time                           # CAMERA: 이 화면을 웹캠에서 받은 시각
        if last_frame_t is not None:
            fps_avg += (1.0 / max(frame_t - last_frame_t, 1e-3) - fps_avg) * 0.1
        last_frame_t = frame_t
        # ==== CAMFEED END ====

        flash_t0 = flash[1]                                # LUNGE: 이 프레임에 새 깜빡 글자가 생겼나 (기록 ev 칸)
        frame = cv2.flip(frame, 1)
        clean = frame.copy()                               # CAMFEED: 디버그 글자 없는 화면 (언리얼 패널용)
        h, w = frame.shape[:2]
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        ts = int((time.time() - start) * 1000)
        infer_t = time.perf_counter()                      # CAMFEED: 인식 시간
        result = landmarker.detect_for_video(image, ts)
        infer_avg += ((time.perf_counter() - infer_t) * 1000.0 - infer_avg) * 0.1

        lms = result.pose_landmarks[0] if result.pose_landmarks else None
        wlms = None
        wl = getattr(result, 'pose_world_landmarks', None)
        if wl:
            wlms = wl[0]
        if gate is not None:                               # GATE: 매 프레임 관절을 넘긴다 (0.2초마다 모델 판단 기록, 1회마다 유사도)
            gate.push(lms, w, h, time.time())
            gate.tick()

        good = False
        nose_y = hip_y = torso = leg_len = 0.0
        cf = NO_FRAME                # 이번 프레임 오블리크 크런치 값 (추적 중일 때 아래에서 잼)
        sf = SL_NO_FRAME             # 이번 프레임 사이드 런지 값 (〃)
        knee_deg = 180.0
        knee2d = 180.0               # 화면 무릎 각도 (두 다리 평균) — 스쿼트 '앉음' 조건 (12/15)
        hip_in = None                # 허리 돌리기 판정용 (치우침, 손 허리)

        if lms:
            good = min(vis(lms[i]) for i in KEY_IDS) > VIS_MIN
            for lm in lms:
                cv2.circle(frame, (int(lm.x * w), int(lm.y * h)), 3, (0, 200, 0), -1)

        # --- 허리 돌리기 판정용: 전신이 다 안 보여도 어깨·엉덩이만 보이면 계산한다 ---
        if lms and min(vis(lms[i]) for i in (L_SH, R_SH, L_HIP, R_HIP)) >= HIP_VIS_MIN:
            shw_h = max(abs(lms[L_SH].x - lms[R_SH].x) * w, 1.0)
            shift = ((lms[L_HIP].x + lms[R_HIP].x) / 2 - (lms[L_SH].x + lms[R_SH].x) / 2) * w / shw_h
            hip_in = (shift, hands_on_waist(lms, w))

        if good:
            nose_y  = lms[NOSE].y
            hip_y   = (lms[L_HIP].y + lms[R_HIP].y) / 2
            ankle_y = (lms[L_ANK].y + lms[R_ANK].y) / 2
            torso   = abs(hip_y - nose_y)
            leg_len = abs(ankle_y - hip_y)

            src = wlms if wlms else lms      # 월드 좌표가 있으면 각도가 더 정확하다
            knee_deg = (angle_at(src[L_HIP], src[L_KNE], src[L_ANK]) +
                        angle_at(src[R_HIP], src[R_KNE], src[R_ANK])) / 2
            knee2d = knee_angle_2d(lms, w / h)    # 12/15: 화면 좌표 (기록으로 다시 잴 수 있게) — 이 값이 SQ_KNEE 아래여야 스쿼트 '앉음'

        # LUNGE: 뒤 발목만 앞다리에 가려진 뒤로 런지 자세면 9점이 다 안 보여도 추적 끊김으로 안 친다 (jellygym/lunge.py stance_seen)
        l_seen = bool(ready and lms and not good and stance_seen(lms, wlms, leg, base_stag2d, base_stagz))

        # ---------------- 캘리브레이션 ----------------
        if not ready:
            remain = CALIB_SEC - (time.time() - calib_start)
            if good and upright_sample(nose_y, hip_y, ankle_y):   # 12/11: 바로 선 자세만 (숙인 자세가 기준이 되면 그 판 내내 추적 끊김)
                f0 = lunge_frame(lms, wlms, hip_y, leg_len)          # LUNGE: 서 있을 때 벌어짐
                samples.append((nose_y, hip_y, torso, leg_len, f0.stag2d, f0.stagz, stand_width(lms, w / h)))
            if remain <= 0:
                if len(samples) > 15:
                    n = len(samples)
                    base_nose = sum(s[0] for s in samples) / n
                    base_hip  = sum(s[1] for s in samples) / n
                    body      = sum(s[2] for s in samples) / n
                    leg       = sum(s[3] for s in samples) / n
                    base_stag2d = sum(s[4] for s in samples) / n   # LUNGE
                    base_stagz  = sum(s[5] for s in samples) / n   # LUNGE
                    base_width  = sum(s[6] for s in samples) / n   # 사이드 런지
                    ready = True
                    vpose, sq_state = 'neutral', 'stand'
                    tracking, lost_cnt, sq_count = True, 0, 0
                    cw.reset()                                      # 오블리크 크런치
                    xw.reset()                                      # 크로스 크런치
                    slw.reset()                                     # 사이드 런지
                    hipc.reset()
                    jsq.reset()
                    lw.reset()                                      # LUNGE
                    sb = StandBase(base_hip)                        # LUNGE: 서 있는 높이 기준도 새로
                    if gate is not None:
                        gate.reset_lunge()                          # GATE
                    osc.send_message('/jelly/trackok', 1)
                    print('캘리브레이션 완료')
                else:
                    calib_start = time.time()
                    samples.clear()
                    print('전신이 보이지 않습니다 - 뒤로 물러나 주세요')

            cv2.rectangle(frame, (0, 0), (w, 130), (0, 0, 0), -1)
            cv2.putText(frame, 'STAND STILL (full body)', (20, 50),
                        cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 255, 255), 2)
            cv2.putText(frame, f'{max(0.0, remain):.1f}', (20, 105),
                        cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 220, 255), 2)

        # ---------------- 추적 끊김 ----------------
        elif not good and not l_seen:
            lost_cnt += 1
            if tracking and lost_cnt >= LOST_FRAMES:
                tracking = False
                sq_state = 'stand'          # 미완료 동작은 버린다
                hipc.reset()
                jsq.reset()
                lw.reset()                  # LUNGE
                cw.reset()                  # 오블리크 크런치 (진행 중인 것만 버림)
                xw.reset()                  # 크로스 크런치
                slw.reset()                 # 사이드 런지
                if gate is not None:
                    gate.reset_lunge()      # GATE
                osc.send_message('/jelly/tracklost', 1)
                print('TRACK LOST')

            cv2.rectangle(frame, (0, 0), (w, 130), (0, 0, 0), -1)
            cv2.putText(frame, 'FULL BODY NOT VISIBLE', (20, 50),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 160, 255), 2)
            cv2.putText(frame, 'step back / show whole body', (20, 100),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (200, 200, 200), 2)

        # ---------------- LUNGE: 런지 자세 (뒤 발목만 가려짐) — 끊김으로 안 치고 런지만 본다 (아래 LUNGE 블록) ----------------
        elif not good:
            lost_cnt = 0
            cv2.rectangle(frame, (0, 0), (w, 130), (0, 0, 0), -1)
            cv2.putText(frame, f'LUNGE STANCE  {lw.reps} (L{lw.left}/R{lw.right}) {lw.status()}', (20, 50),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 200, 120), 2)
            cv2.putText(frame, 'back ankle hidden - judging the lunge only', (20, 100),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 2)

        # ---------------- 판정 ----------------
        else:
            lost_cnt = 0
            depth = (hip_y - base_hip) / leg          # + 내려감
            dy    = (nose_y - base_nose) / body       # + 내려감 / - 올라감

            # 추적 복귀 — 서 있는 자세를 확인하고 재개한다
            if not tracking:
                if depth < SQ_UP:
                    tracking = True
                    sq_state = 'stand'
                    osc.send_message('/jelly/trackok', 1)
                    print('TRACK OK')

            if tracking:
                # --- 사이드 런지 재기 (아래 스쿼트 · 점프 · 숙이기 막기에 씀, 보내기는 아래) ---
                # 깊이 기준 = 지금 서 있는 엉덩이 높이 (sb, 런지와 같음). 사이드 런지 자세인 동안은 스쿼트로 새로 세지 않음
                sl_ev, sf = side_lunge_step(slw, time.time(), lms, w / h, sb.hip, leg, base_width)
                side_lunging = slw.busy(sf)

                # --- 스쿼트 상태 머신 (계산은 jellygym/squat.py, pose_replay.py 와 같음) ---
                # 12/15: 깊이 SQ_DOWN 에 더해 무릎이 SQ_KNEE 아래로 굽어야 '앉음' (살짝 앉기 · 카메라 쪽으로 걷기는 안 셈)
                sq_state, sq_ev = squat_step(sq_state, depth, side_lunging, SQ_START, SQ_DOWN, SQ_UP, knee2d <= SQ_KNEE)
                if sq_ev == 'down':
                    sq_veto = gate is not None and gate.check('squat')   # GATE: 기록. 켜 두었으면 모델이 다른 운동이라고 확신할 때 막는다
                    if sq_veto:
                        flash = ('GATE: NOT SQUAT', time.time())
                        print('SQUAT DOWN blocked by model gate')
                    else:
                        osc.send_message('/jelly/squatdown', 1)
                        flash = ('DOWN OK', time.time())
                        print('SQUAT DOWN')
                elif sq_ev == 'fail':
                    osc.send_message('/jelly/squatfail', 1)
                    if gate is not None:
                        gate.note_fail('squat')        # GATE: 얕아서 실패한 횟수 기록
                    flash = ('TOO SHALLOW', time.time())
                    print('SQUAT FAIL - too shallow')
                elif sq_ev == 'up':
                    if sq_veto:                        # GATE: 막은 스쿼트는 올라올 때도 보내지 않는다
                        sq_veto = False
                    else:
                        sq_count += 1
                        osc.send_message('/jelly/squatup', 1)
                        flash = ('REP +1', time.time())
                        print(f'SQUAT REP  {sq_count}')

                # --- 점프 스쿼트 (스쿼트로 내려갔다가 일어나면서 뛰기) ---
                # 일반 점프보다 먼저 본다. 점프 스쿼트로 인정되면 이번 점프는 일반 점프로 보내지 않는다.
                # 12/15: 스쿼트 1번에 1번만, 발이 바닥에서 떨어져야 (까치발 · 카메라 쪽으로 걷기는 안 셈)
                if jsq.update(time.time(), sq_state == 'down', dy, ankle_y, leg):
                    vpose = 'jump'                    # 착지할 때까지 일반 점프 판정을 막는다
                    if gate is not None and gate.check('jumpsquat'):     # GATE
                        flash = ('GATE: NOT JUMP SQUAT', time.time())
                        print('JUMP SQUAT blocked by model gate')
                    else:
                        osc.send_message('/jelly/jumpsquat', 1)
                        flash = ('JUMP SQUAT', time.time())
                        print(f'JUMP SQUAT  {jsq.reps}')

                # --- 오블리크 크런치 재기 (아래 점프 · 숙이기 막기에 씀, 세기 · 보내기는 아래) ---
                cr_ev, cf = crunch_step(cw, time.time(), lms, w / h, other=xw)
                cx_ev = cross_step(xw, time.time(), cf, other=cw)      # 크로스 크런치 (같은 값, 더 가까운 팔꿈치 하나만, 12/11 한 번 무릎 들기에 하나만)

                # --- 점프 / 숙이기 (장애물 구간용) ---
                # 크런치 중에는 상체가 옆으로 굽어 머리가 내려가서 숙이기(DUCK)로 잘못 잡히므로,
                # 무릎을 들고 있거나 크런치 1회 뒤 무릎을 아직 안 내렸으면 새로 판정하지 않는다 (사이드 런지 중에도)
                crunching = cw.busy(cf.lift) or xw.busy(cf.lift)
                if vpose == 'neutral' and not crunching and not side_lunging:
                    if dy < -JUMP_ON:
                        vpose = 'jump'
                        osc.send_message('/jelly/jump', 1)
                        print('JUMP')
                    elif dy > DUCK_ON:
                        vpose = 'duck'
                        osc.send_message('/jelly/duck', 1)
                        print('DUCK')
                elif vpose == 'jump' and dy > -JUMP_OFF:
                    vpose = 'neutral'
                elif vpose == 'duck' and dy < DUCK_OFF:
                    vpose = 'neutral'

                # --- 오블리크 크런치 → 좌우 이동 (신호 이름은 옛 옆구리 스트레치 그대로) ---
                if cr_ev:
                    side = 'RIGHT' if cr_ev > 0 else 'LEFT'
                    if gate is not None and gate.check('stretch_right' if cr_ev > 0 else 'stretch_left'):   # GATE
                        flash = ('GATE: NOT OBLIQUE', time.time())
                        print('OBLIQUE blocked by model gate')
                    else:
                        osc.send_message('/jelly/stretch', cr_ev)
                        flash = (f'OBLIQUE {side}', time.time())
                        print(f'OBLIQUE {side} ({cr_ev:+d})  {cw.reps} (L{cw.left}/R{cw.right})')

                # --- 크로스 크런치 → /jelly/crosscrunch ±1 (보스전 펀치 · 훈련소) ---
                if cx_ev:
                    osc.send_message('/jelly/crosscrunch', cx_ev)
                    side = 'R' if cx_ev > 0 else 'L'
                    flash = (f'CROSS CRUNCH {side}', time.time())
                    print(f'CROSS CRUNCH {side} ({cx_ev:+d})  {xw.reps} (L{xw.left}/R{xw.right})')

                # --- 사이드 런지 → /jelly/sidelunge ±1 (보스전 줄 이동 · 훈련소), 바닥에서 바로 ---
                if sl_ev:
                    osc.send_message('/jelly/sidelunge', sl_ev)
                    side = 'R' if sl_ev > 0 else 'L'
                    flash = (f'SIDE LUNGE {side}', time.time())
                    print(f'SIDE LUNGE {side} ({sl_ev:+d})  {slw.reps} (L{slw.left}/R{slw.right})')

            # ---------------- 화면 표시 ----------------
            # 엉덩이 기준선 / 하강 인정선
            hy0 = int(base_hip * h)
            hy1 = int((base_hip + SQ_DOWN * leg) * h)
            cv2.line(frame, (0, hy0), (w, hy0), (120, 120, 120), 1)
            cv2.line(frame, (0, hy1), (w, hy1), (0, 170, 255), 2)
            cv2.putText(frame, 'squat line', (w - 190, hy1 - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 170, 255), 2)

            cv2.rectangle(frame, (0, 0), (430, 330), (0, 0, 0), -1)
            color = {'stand': (255, 255, 255),
                     'descend': (0, 220, 255),
                     'down': (0, 255, 120)}[sq_state]
            cv2.putText(frame, sq_state.upper(), (14, 42),
                        cv2.FONT_HERSHEY_SIMPLEX, 1.0, color, 2)
            cv2.putText(frame, f'reps {sq_count}', (250, 42),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 255, 255), 2)
            cv2.putText(frame, f'depth {depth:+.2f} / {SQ_DOWN:.2f}', (14, 82),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.62, (0, 220, 255), 2)
            cv2.putText(frame, f'knee {knee_deg:3.0f}  2d {knee2d:3.0f}/{SQ_KNEE:.0f}   dy {dy:+.2f}', (14, 118),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.62, (180, 180, 180), 2)

            # 깊이 막대
            bar = int(min(1.0, max(0.0, depth / SQ_DOWN)) * 400)
            cv2.rectangle(frame, (14, 130), (414, 142), (70, 70, 70), -1)
            cv2.rectangle(frame, (14, 130), (14 + bar, 142), color, -1)
            cr_dist = f'{cf.dist:.2f}' if cf.dist < 9 else '-'
            cv2.putText(frame, f'OBLIQUE {cw.reps} (L{cw.left}/R{cw.right}) {cw.state}  '
                               f'lift {cf.lift:+.2f}/{CR_LIFT_ON:.2f} dist {cr_dist}/{CR_DIST_ON:.2f}', (14, 170),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2)
            cv2.putText(frame, f'HIP reps {hipc.reps}   {hipc.status(time.time())}',
                        (14, 200), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 220, 255), 2)
            js_text = 'ARMED' if jsq.armed(time.time()) else '-'
            cv2.putText(frame, f'JUMP-SQUAT reps {jsq.reps}   {js_text}   dy {dy:+.2f} / {-JS_RISE:.2f}  feet {JS_FEET:.2f}',
                        (14, 230), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (120, 255, 120), 2)
            lfs = lunge_frame(lms, wlms, base_hip, leg)                      # LUNGE (벌어짐은 서 있을 때를 뺀 값)
            cv2.putText(frame, f'LUNGE {lw.reps} (L{lw.left}/R{lw.right}) {lw.status()}  '
                               f'2d {lfs.stag2d - base_stag2d:+.2f}/{LUNGE_STAG:.2f} z {lfs.stagz - base_stagz:+.2f}/{LUNGE_STAG_Z:.2f}',
                        (14, 260), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 200, 120), 2)
            cv2.putText(frame, f'SIDELUNGE {slw.reps} (L{slw.left}/R{slw.right}) {slw.state}  w {sf.width:+.2f}/{SL_WIDE:.2f} '
                               f'knee {sf.bent:3.0f}/{SL_BENT:.0f}-{sf.straight:3.0f}/{SL_STRAIGHT:.0f} d {sf.depth:+.2f}/{SL_DOWN:.2f}',
                        (14, 290), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 160, 255), 2)
            cx_dist = f'{cf.cross:.2f}' if cf.cross < 9 else '-'
            cv2.putText(frame, f'CROSS {xw.reps} (L{xw.left}/R{xw.right}) {xw.state}  '
                               f'lift {cf.lift:+.2f}/{CR_LIFT_ON:.2f} cross {cx_dist}/{CX_DIST_ON:.2f}',
                        (14, 320), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (160, 255, 255), 2)

            if time.time() - flash[1] < 0.5:
                cv2.putText(frame, flash[0], (w // 2 - 170, h // 2),
                            cv2.FONT_HERSHEY_SIMPLEX, 1.8, (0, 120, 255), 4)

        # ==== LUNGE BEGIN (뒤로 내딛는 런지 → /jelly/lunge ±1, 얕으면 /jelly/lungefail) ====
        # 스쿼트 판정과 따로 본다 (런지 때도 엉덩이가 내려가서 squatdown/up 은 그대로 나감 — 언리얼이 운동별로 골라 셈).
        # 전신이 보일 때 (good) 와 뒤 발목만 가려진 런지 자세 (l_seen) 에서 본다. 깊이 기준 = 지금 서 있는 높이 (sb).
        # 계산은 pose_replay.py 와 같은 lunge_step 하나 (11/26 런지 고침).
        if ready and tracking and (good or l_seen):
            l_ev = lunge_step(lw, sb, time.time(), lms, wlms, good, leg, base_stag2d, base_stagz)
            if gate is not None and gate.lunge_by_model:
                # GATE: 런지를 모델로 센다 (JELLY_MODEL_LUNGE=1) — 규칙의 lunge · lungefail 은 기록만 하고 보내지 않는다
                if l_ev == 'rep':
                    gate.check('lunge')
                elif l_ev == 'fail':
                    gate.note_fail('lunge')
                m_side = gate.model_lunge()
                if m_side:
                    osc.send_message('/jelly/lunge', m_side)
                    flash = (f"LUNGE {'L' if m_side < 0 else 'R'} (model)", time.time())
                    print(f'LUNGE by model  {gate.model_lunges}')
            elif l_ev == 'rep' and gate is not None and gate.check('lunge'):   # GATE
                flash = ('GATE: NOT LUNGE', time.time())
                print('LUNGE blocked by model gate')
            elif l_ev == 'rep':
                osc.send_message('/jelly/lunge', lw.last_side)
                l_txt = 'L' if lw.last_side < 0 else ('R' if lw.last_side > 0 else '?')
                flash = (f'LUNGE {l_txt}', time.time())
                print(f'LUNGE {l_txt}  {lw.reps}')
            elif l_ev == 'fail':
                osc.send_message('/jelly/lungefail', 1)
                if gate is not None:
                    gate.note_fail('lunge')                # GATE
                flash = ('LUNGE SHALLOW', time.time())
                print('LUNGE FAIL - too shallow')
        # ==== LUNGE END ====

        # ---------------- 허리 돌리기 → 워밍업 태엽 +1 ----------------
        # 돌릴 때 손·다리가 잠깐 가려져 '전신' 판정이 빠질 수 있어서, 위 판정 블록 밖에서 따로 센다.
        # (추적이 완전히 끊기면 tracking 이 False 가 되어 멈춘다. 언리얼은 워밍업 중에만 받아들인다.)
        if ready and tracking and hip_in:
            if hipc.update(time.time(), *hip_in):
                osc.send_message('/jelly/hipcircle', 1)
                flash = ('HIP +1', time.time())
                print(f'HIP CIRCLE  {hipc.reps}')

        # ==== LUNGE BEGIN (판정 숫자 기록 — Play 때만) ====
        if plog is not None:
            plog.write(time.time() - start, ready, tracking, good, (base_hip, leg, base_stag2d, base_stagz, base_width),
                       lms, wlms, flash[0] if flash[1] != flash_t0 else '')
        # ==== LUNGE END ====

        # ==== CAMFEED BEGIN (언리얼로 보내기) ====
        if not ready:
            feed_state = CALIBRATING
        elif not tracking:
            feed_state = LOST
        else:
            feed_state = TRACKING
        feed.publish(clean, lms, feed_state,
                     calib_remaining=max(0.0, CALIB_SEC - (time.time() - calib_start)) if not ready else 0.0,
                     body_visible=good, fps=fps_avg, infer_ms=infer_avg, frame_time=frame_t)
        if flash[1] != feed_flash_t:                       # 화면에 띄우던 판정 글자를 언리얼에도 알림
            feed_flash_t = flash[1]
            feed.event(flash[0])
        if feed.poll_command() == CMD_RECALIBRATE:         # 언리얼 E 키 = 이 창의 R 키와 같음
            ready = False
            samples.clear()
            calib_start = time.time()
            print('-- 다시 캘리브레이션 (언리얼) --')
        if time.time() >= next_perf_log:
            next_perf_log = time.time() + 10.0
            print(f'[camfeed] camera {fps_avg:.1f} fps, pose {infer_avg:.1f} ms', flush=True)
        if HEADLESS:
            continue                                       # 언리얼 Play 때는 창을 띄우지 않음
        # ==== CAMFEED END ====

        cv2.imshow('Jelly Runner - pose  (R recalibrate / ESC quit)', frame)
        k = cv2.waitKey(1) & 0xFF
        if k == 27:
            break
        if k in (ord('r'), ord('R')):
            ready = False
            samples.clear()
            calib_start = time.time()
            print('-- 다시 캘리브레이션 --')

feed.close()                                               # CAMFEED (웹캠은 위 with 블록이 이미 닫음)
if gate is not None:
    gate.close()                                           # GATE: 요약 · 추천을 찍고 기록을 닫는다
if plog is not None:
    plog.close()                                           # LUNGE
cv2.destroyAllWindows()
