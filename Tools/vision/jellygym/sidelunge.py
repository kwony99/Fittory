"""사이드 런지 판정 (정면 카메라) — 계산만 한다. 카메라 · OSC · cv2 · numpy 없음 (테스트: tests/test_sidelunge.py).

동작 (2026-12-07, HANDOFF.md 40장): 두 발을 옆으로 넓게 벌리고, 한쪽 무릎을 굽혀 그쪽으로 앉고 반대 다리는 곧게. 손은 가슴 앞.
  보스전 줄 이동 (레이저 피하기 · 부품 줍기) = /jelly/sidelunge -1 (왼쪽) / +1 (오른쪽), 훈련소 운동 5번.

1회 = 아래 세 가지 + 깊이가 SL_HOLD 프레임 이어짐 → 그 프레임에 바로 신호 (바닥에서, 레이저 경고가 1.5초뿐) → 다시 일어서야 (SL_UP) 다음 1회
  - 옆 벌어짐 width = 두 발목 화면 x 거리 × aspect / 지금 다리 길이 - 서 있을 때 값 (캘리브레이션 base_width) ≥ SL_WIDE
      지금 다리 길이 = 두 다리 중 긴 쪽의 엉덩이 → 발목 화면 거리 (곧은 다리) → 카메라에 가까이 · 멀리 서도 같은 값
  - 굽힌 쪽: 두 무릎 각도 (엉덩이 – 무릎 – 발목, 화면, x 에 aspect) 중 작은 쪽 bent < SL_BENT, 큰 쪽 straight > SL_STRAIGHT
      (와이드 스쿼트 · 그냥 스쿼트는 두 무릎을 같이 굽혀서 straight 가 안 넘음)
  - 깊이 depth = (엉덩이 가운데 Y - 지금 서 있는 엉덩이 Y (lunge.StandBase)) / 캘리브레이션 다리 길이 ≥ SL_DOWN
쪽: 굽힌 다리의 발목이 다른 발목보다 화면 왼쪽이면 -1, 오른쪽이면 +1. 화면은 거울(cv2.flip)이라 화면 왼쪽 = 플레이어 왼쪽.
  MediaPipe 좌우 이름 (23/24 …) 은 거울 화면에서 믿지 않고 같은 이름끼리 한 다리 묶음으로만 쓴다 (오블리크 · 런지와 같음).
사이드 런지 자세인 동안 (busy) runner_pose.py 는 스쿼트 · 점프 · 숙이기를 새로 세지 않는다 (jellygym/squat.py 의 blocked).
뒤로 런지는 두 발이 앞뒤로 (발목 높이 차이 · 3D z) 벌어지고 사이드 런지는 옆으로 벌어져서 서로 안 섞인다.
기준값은 사용자 카메라 기록 (pose_log.csv) 으로 맞춘다 — pose_replay.py 의 SL_* 로 바꿔 볼 수 있음.
"""
import math
from typing import NamedTuple

# ---------------- 기준값 ----------------
SL_WIDE     = 0.45   # 두 발목 거리 / 다리 길이 가 서 있을 때보다 이만큼 넓어야
SL_BENT     = 140.0  # 굽힌 무릎 각도 (도) 가 이 아래
SL_STRAIGHT = 155.0  # 반대 무릎 각도 (도) 가 이 위 (곧은 다리)
SL_DOWN     = 0.10   # 엉덩이가 서 있을 때보다 다리 길이의 이만큼 내려가야
SL_UP       = 0.05   # 이 위로 올라와야 (일어섬) 다음 1회
SL_HOLD     = 2      # 이만큼 연속 프레임이어야 인정 (잘못 인식 방지)

# ---------------- 랜드마크 번호 묶음 (엉덩이 무릎 발목, MediaPipe 이름 '왼쪽' / '오른쪽') ----------------
LEG_A = (23, 25, 27)
LEG_B = (24, 26, 28)


class SideFrame(NamedTuple):
    width: float      # 두 발목 거리 / 지금 다리 길이 - 서 있을 때 값
    bent: float       # 두 무릎 각도 중 작은 것 (도)
    straight: float   # 두 무릎 각도 중 큰 것 (도)
    depth: float      # (엉덩이 Y - 서 있는 엉덩이 Y) / 다리 길이 (+ 내려감)
    side: int         # 굽힌 다리 발목의 화면 쪽 -1 / +1 (모르면 0)
    stance: bool      # 사이드 런지 자세 (벌어짐 + 한쪽만 굽힘)
    seen: int         # stance 이고 깊이도 되면 side, 아니면 0


SL_NO_FRAME = SideFrame(0.0, 180.0, 180.0, 0.0, 0, False, 0)


def _legs(lms):
    """두 다리 (엉덩이, 무릎, 발목) 랜드마크. 없거나 모자라면 None."""
    if lms is None:
        return None
    try:
        a = [lms[i] for i in LEG_A]
        b = [lms[i] for i in LEG_B]
    except (IndexError, TypeError):
        return None
    if any(p is None for p in a + b):
        return None
    return a, b


def _dist(p, q, aspect):
    return math.hypot((p.x - q.x) * aspect, p.y - q.y)


def _knee_angle(hip, knee, ankle, aspect):
    ux, uy = (hip.x - knee.x) * aspect, hip.y - knee.y
    vx, vy = (ankle.x - knee.x) * aspect, ankle.y - knee.y
    nu, nv = math.hypot(ux, uy), math.hypot(vx, vy)
    if nu < 1e-9 or nv < 1e-9:
        return 180.0
    c = max(-1.0, min(1.0, (ux * vx + uy * vy) / (nu * nv)))
    return math.degrees(math.acos(c))


def _raw_width(a, b, aspect):
    leg_now = max(_dist(a[0], a[2], aspect), _dist(b[0], b[2], aspect), 1e-6)
    return abs(a[2].x - b[2].x) * aspect / leg_now


def stand_width(lms, aspect=1.0):
    """두 발목 화면 x 거리 × aspect / 지금 다리 길이 (캘리브레이션 때 서 있는 값 = base_width). 랜드마크가 없으면 0.0."""
    legs = _legs(lms)
    if legs is None:
        return 0.0
    return _raw_width(legs[0], legs[1], aspect)


def side_frame(lms, aspect, stand_hip, leg, base_width):
    """이 프레임의 사이드 런지 값. stand_hip = 지금 서 있는 엉덩이 Y (runner_pose.py 의 sb.hip), leg = 캘리브레이션 다리 길이."""
    legs = _legs(lms)
    if legs is None:
        return SL_NO_FRAME
    a, b = legs
    width = _raw_width(a, b, aspect) - base_width
    ang_a = _knee_angle(a[0], a[1], a[2], aspect)
    ang_b = _knee_angle(b[0], b[1], b[2], aspect)
    bent_leg, other = (a, b) if ang_a <= ang_b else (b, a)
    bent, straight = min(ang_a, ang_b), max(ang_a, ang_b)
    depth = ((a[0].y + b[0].y) / 2 - stand_hip) / max(leg, 1e-6)
    dx = bent_leg[2].x - other[2].x
    side = -1 if dx < 0 else (1 if dx > 0 else 0)
    stance = bool(side and width >= SL_WIDE and bent < SL_BENT and straight > SL_STRAIGHT)
    seen = side if (stance and depth >= SL_DOWN) else 0
    return SideFrame(width, bent, straight, depth, side, stance, seen)


class SideLungeWatch:
    """1회 세기. ready 에서 같은 쪽 seen 이 SL_HOLD 프레임 → done (그 프레임에 1회), done 에서 일어서면 (depth < SL_UP) ready."""

    def __init__(self):
        self.reps = self.left = self.right = 0   # 화면 표시용 (실제 이동 · 셈은 언리얼)
        self.last_side = 0
        self.last_t = None
        self.reset()

    def reset(self):
        """진행 중인 것만 버린다 (추적 끊김 · 다시 맞추기). 센 수는 그대로."""
        self.state = 'ready'
        self.cand = 0
        self.frames = 0

    def busy(self, f):
        """사이드 런지 중인가 (자세가 잡혀 있거나 1회 뒤 아직 안 일어남) — 그동안 스쿼트 · 점프 · 숙이기를 새로 안 센다.
        12/10: + 두 발을 넓게 벌리고 (SL_WIDE) 한쪽 다리는 곧고 (SL_STRAIGHT) 다른 쪽이 그보다 SL_STRAIGHT - SL_BENT (15°) 넘게
        더 굽은 동안 = 무릎을 아직 덜 굽힌 사이드 런지 시작. 스쿼트 선을 0.29 -> 0.22 로 낮추자, 무릎을 늦게 굽히는 사이드 런지가
        자세 (무릎 < SL_BENT) 가 잡히기 전에 스쿼트로 잡혔다 (tests/test_sidelunge.py test_slow_side_lunge_no_squat).
        두 무릎이 비슷한 스쿼트 · 와이드 스쿼트는 (정면에서 무릎이 덜 굽어 보이고 발이 넓어도) 안 막음."""
        lean = f.width >= SL_WIDE and f.straight > SL_STRAIGHT and f.straight - f.bent >= SL_STRAIGHT - SL_BENT
        return self.state == 'done' or bool(f.stance) or lean

    def update(self, now, f):
        """한 프레임 (f = side_frame 결과). 1회면 -1 / +1, 아니면 0."""
        if self.state == 'ready':
            if f.seen and f.seen == self.cand:
                self.frames += 1
            else:
                self.cand, self.frames = f.seen, (1 if f.seen else 0)
            if self.cand and self.frames >= SL_HOLD:
                side = self.cand
                self.state = 'done'
                self.reps += 1
                self.last_side, self.last_t = side, now
                if side < 0:
                    self.left += 1
                else:
                    self.right += 1
                return side
        elif f.depth < SL_UP:
            self.reset()
        return 0


def side_lunge_step(sw, now, lms, aspect, stand_hip, leg, base_width):
    """사이드 런지 1프레임 = 재고 (side_frame) 세기 (sw.update). runner_pose.py 와 pose_replay.py 가 같이 쓴다.
    돌려줌: (ev, f) — ev = 1회면 -1 / +1, 아니면 0."""
    f = side_frame(lms, aspect, stand_hip, leg, base_width)
    return sw.update(now, f), f
