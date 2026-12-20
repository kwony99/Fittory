"""오블리크 판정 (서서 하는 오블리크 크런치, 정면 카메라) — 계산만 한다. 카메라 · OSC · cv2 · numpy 없음 (테스트: tests/test_oblique.py).

동작: 손은 머리 뒤, 한쪽 무릎을 들면서 같은 쪽 팔꿈치를 내려 무릎과 가까워지면 1회 (2026-12-01, HANDOFF.md 25장).
  왼쪽 무릎 · 팔꿈치 → 왼쪽 줄로 (/jelly/stretch -1), 오른쪽 → 오른쪽 (+1). 신호 이름은 옛 옆구리 스트레치와 같아서 언리얼은 그대로.

1회 = 아래 두 가지가 CR_HOLD 프레임 이어짐 → 무릎을 내려야 (CR_LIFT_OFF) 다음 1회
  - 무릎 들기 lift = (낮은 무릎 Y - 높은 무릎 Y) / 서 있는 다리 길이 ≥ CR_LIFT_ON
      서 있는 다리 = 엉덩이 가운데 Y → 낮은 무릎 쪽 발목 Y (한 발로 서 있는 다리는 곧아서 지금 크기를 잼 — 카메라와 거리가 바뀌어도 같음)
  - 팔꿈치 거리 dist = 든 무릎과 같은 쪽 팔꿈치 사이 화면 거리 / 같은 다리 길이 ≤ CR_DIST_ON
쪽: 든 다리의 엉덩이가 다른 엉덩이보다 화면 왼쪽이면 -1, 오른쪽이면 +1. 화면은 거울(cv2.flip)이라 화면 왼쪽 = 플레이어 왼쪽.
  MediaPipe 의 좌우 이름(23/24 …)은 거울 화면에서 믿지 않고, 같은 이름끼리 한 몸쪽 묶음(엉덩이 · 무릎 · 발목 · 팔꿈치)으로만 쓴다.
  → 오블리크는 같은 쪽 팔꿈치만 (반대쪽 팔꿈치를 무릎으로 가져가는 대각선 = 크로스 크런치는 오블리크로 안 셈)
🆕 크로스 크런치 (2026-12-07, HANDOFF.md 40장 — 보스전 펀치 · 훈련소 운동 6번): 같은 무릎 들기에 **반대쪽** 팔꿈치가 무릎 가까이
  (cross ≤ CX_DIST_ON) 가 CX_HOLD 프레임 → /jelly/crosscrunch -1 / +1 (든 무릎의 화면 쪽). 한 프레임에 두 팔꿈치 중 더 가까운 쪽
  하나만 본다 (같으면 오블리크) → 오블리크와 크로스 크런치가 같이 나오지 않음. 세기는 CrossWatch (오블리크와 같은 모양).
🆕 (2026-12-11, HANDOFF.md 54장) 가려진 같은 쪽 팔꿈치: 크로스 크런치로 몸을 비틀면 같은 쪽 팔꿈치가 몸 뒤로 돌아가 화면에서 든 무릎과
  겹쳐 보인다 (기록: 신뢰도 0.45 ~ 0.77). 그래서 '더 가까운 팔꿈치' 가 그쪽이 되어 오른쪽 펀치가 오블리크 R 로 세졌다.
  같은 쪽 팔꿈치 신뢰도 < CR_SAME_VIS 이고 반대쪽보다 CX_VIS_GAP 넘게 낮고, 반대쪽 팔꿈치가 무릎 쪽으로 오는 중 (CX_NEAR 안) 이면
  같은 쪽은 안 보고 크로스 크런치만 본다 (반대쪽이 CX_DIST_ON 안에 들어와야 1회). 진짜 오블리크는 같은 쪽 팔꿈치가 몸 앞이라
  0.94 ~ 0.99 이고 반대쪽은 머리 뒤 (0.59 ~ 1.2 멀리), 방이 어두워 두 팔꿈치가 같이 흐린 때는 차이가 작아 그대로 오블리크.
손목(머리 뒤)은 잘 안 보여서 안 본다. 스쿼트는 두 무릎 높이가 같아서, 서 있기 · 옛 옆구리 기울이기는 무릎을 안 들어서 안 센다.
기준값은 사용자 카메라 기록 (pose_log.csv, 팔꿈치 칸) 으로 맞춘다 — pose_replay.py 의 CR_* 로 바꿔 볼 수 있음.
"""
import math
from types import SimpleNamespace

# ---------------- 기준값 ----------------
CR_LIFT_ON   = 0.30  # 든 무릎이 다른 무릎보다 서 있는 다리 길이의 이만큼 위여야
CR_LIFT_OFF  = 0.12  # 이 아래로 무릎을 내려야 다음 1회 (크런치 중 점프 · 숙이기 판정도 이 위에서는 막음)
CR_DIST_ON   = 0.30  # 같은 쪽 팔꿈치 ~ 든 무릎 거리가 서 있는 다리 길이의 이만큼 안이어야
CR_HOLD      = 2     # 두 조건이 이만큼 연속 프레임이어야 인정 (잘못 인식 방지)
CR_ELBOW_VIS = 0.3   # 팔꿈치 신뢰도 하한 (몸 앞으로 내려오면 조금 흐려짐)
CX_DIST_ON   = 0.40  # 크로스 크런치: 반대쪽 팔꿈치 ~ 든 무릎 거리 (대각선이라 오블리크보다 너그럽게). 12/11 0.35 -> 0.40 (오른쪽 펀치 0.28 ~ 0.45)
CR_SAME_VIS  = 0.85  # 12/11: 같은 쪽 팔꿈치 신뢰도가 이 아래이고
CX_VIS_GAP   = 0.10  #        반대쪽 팔꿈치보다 이만큼 넘게 낮고
CX_NEAR      = 0.60  #        반대쪽 팔꿈치가 든 무릎에서 이 안이면 = 몸 뒤로 가려진 팔꿈치 → 오블리크로 안 봄 (크로스 크런치만)
CX_HIDDEN_ON = 0.55  # 12/11 새벽: 그렇게 가려진 자세 (= 몸을 비튼) 면 크로스 크런치 거리를 이만큼까지 (오른쪽 펀치 0.42 ~ 0.55 에 머묾)
CX_HOLD      = 2     # 크로스 크런치: 이만큼 연속 프레임이어야 인정

# ---------------- 랜드마크 번호 묶음 (MediaPipe 이름 '왼쪽' / '오른쪽', runner_pose.py 와 같음) ----------------
#                 엉덩이 무릎 발목 팔꿈치
SIDE_A = (23, 25, 27, 13)
SIDE_B = (24, 26, 28, 14)

NO_FRAME = SimpleNamespace(side=0, lift=0.0, dist=math.inf, seen=0, cross=math.inf, xseen=0)


def _vis(lm):
    v = getattr(lm, 'visibility', None)
    return 1.0 if v is None else v


def crunch_frame(lms, aspect=1.0):
    """화면 랜드마크(lms, 33칸) 로 이 프레임을 잰다. aspect = 화면 가로 / 세로 (가로 거리에 곱함).
    돌려줌: side (든 무릎의 화면 쪽 -1 / +1, 모르면 0), lift, dist (같은 쪽 팔꿈치, 못 보면 inf),
    cross (반대쪽 팔꿈치, 못 보면 inf), seen (오블리크면 side, 아니면 0), xseen (크로스 크런치면 side, 아니면 0).
    seen · xseen 은 더 가까운 팔꿈치 쪽 하나만 (같으면 오블리크)."""
    if lms is None:
        return NO_FRAME
    try:
        a = [lms[i] for i in SIDE_A]
        b = [lms[i] for i in SIDE_B]
    except (IndexError, TypeError):
        return NO_FRAME
    if any(p is None for p in a[:3] + b[:3]):
        return NO_FRAME
    up, low = (a, b) if a[1].y <= b[1].y else (b, a)     # up = 무릎이 더 높은 (화면 Y 가 작은) 몸쪽
    hip_y = (a[0].y + b[0].y) / 2
    leg = max(low[2].y - hip_y, 1e-3)                     # 서 있는 다리 (낮은 무릎 쪽 발목까지)
    lift = (low[1].y - up[1].y) / leg
    side = 1 if up[0].x > low[0].x else (-1 if up[0].x < low[0].x else 0)
    kn = up[1]
    dist = _elbow_dist(up[3], kn, leg, aspect)            # 같은 쪽 팔꿈치 (오블리크)
    cross = _elbow_dist(low[3], kn, leg, aspect)          # 반대쪽 팔꿈치 (크로스 크런치)
    v_same = _vis(up[3]) if up[3] is not None else 0.0
    v_other = _vis(low[3]) if low[3] is not None else 0.0
    hidden = (v_same < CR_SAME_VIS and v_other - v_same > CX_VIS_GAP   # 12/11: 같은 쪽 팔꿈치가 몸 뒤로 가려지고
              and cross <= CX_NEAR)                                     #        반대쪽 팔꿈치가 무릎 쪽으로 옴 = 크로스 크런치
    seen = xseen = 0
    if side and lift >= CR_LIFT_ON:
        if dist <= cross and not hidden:                  # 더 가까운 팔꿈치 하나만 본다 (같으면 오블리크)
            seen = side if dist <= CR_DIST_ON else 0
        else:
            xseen = side if cross <= (CX_HIDDEN_ON if hidden else CX_DIST_ON) else 0
    return SimpleNamespace(side=side, lift=lift, dist=dist, seen=seen, cross=cross, xseen=xseen)


def _elbow_dist(el, kn, leg, aspect):
    """팔꿈치 ~ 무릎 화면 거리 / 다리 길이. 팔꿈치를 못 보면 (없음 · 신뢰도 CR_ELBOW_VIS 아래) inf."""
    if el is None or _vis(el) < CR_ELBOW_VIS:
        return math.inf
    return math.hypot((el.x - kn.x) * aspect, el.y - kn.y) / leg


class CrunchWatch:
    """1회 세기. ready 에서 같은 쪽 크런치가 CR_HOLD 프레임 → done (1회), done 에서 무릎을 내리면 (lift < CR_LIFT_OFF) ready."""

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

    def _hold(self):
        return CR_HOLD                                    # 실행 때 모듈 값을 읽음 (pose_replay.py 가 바꿔 볼 수 있게)

    def busy(self, lift):
        """크런치 중인가 (무릎을 들고 있거나 1회 뒤 아직 안 내림) — 그동안 점프 · 숙이기 판정을 막는다."""
        return self.state == 'done' or lift > CR_LIFT_OFF

    def update(self, now, seen, lift):
        """한 프레임. 1회면 -1 / +1, 아니면 0."""
        if self.state == 'ready':
            if seen and seen == self.cand:
                self.frames += 1
            else:
                self.cand, self.frames = seen, (1 if seen else 0)
            if self.cand and self.frames >= self._hold():
                side = self.cand
                self.state = 'done'
                self.reps += 1
                self.last_side, self.last_t = side, now
                if side < 0:
                    self.left += 1
                else:
                    self.right += 1
                return side
        elif lift < CR_LIFT_OFF:
            self.reset()
        return 0


def crunch_step(cw, now, lms, aspect=1.0, other=None):
    """크런치 1프레임 = 재고 (crunch_frame) 세기 (cw.update). runner_pose.py 와 pose_replay.py 가 같이 쓴다.
    other = 크로스 크런치 CrossWatch (12/11): 이번에 무릎을 든 동안 크로스 크런치가 이미 됐으면 (other.state 'done') 오블리크는 안 셈
    — 한 번 무릎을 드는 동안엔 먼저 된 하나만 (펀치 뒤 같은 쪽 팔꿈치가 다시 잡혀 보스 버니가 옆으로 뛰던 것).
    돌려줌: (ev, f) — ev = 1회면 -1 / +1, 아니면 0."""
    f = crunch_frame(lms, aspect)
    seen = 0 if other is not None and other.state == 'done' else f.seen
    return cw.update(now, seen, f.lift), f


class CrossWatch(CrunchWatch):
    """크로스 크런치 1회 세기 (12/07). CrunchWatch 와 같은 모양, 인정 프레임만 CX_HOLD."""

    def _hold(self):
        return CX_HOLD


def cross_step(xw, now, f, other=None):
    """크로스 크런치 1프레임: crunch_step 이 잰 f 를 그대로 세기 (xw.update). runner_pose.py 와 pose_replay.py 가 같이 쓴다.
    other = 오블리크 CrunchWatch (12/11): 이번에 무릎을 든 동안 오블리크가 이미 됐으면 크로스 크런치는 안 셈 (먼저 된 하나만).
    돌려줌: 1회면 -1 / +1, 아니면 0."""
    xseen = 0 if other is not None and other.state == 'done' else f.xseen
    return xw.update(now, xseen, f.lift)
