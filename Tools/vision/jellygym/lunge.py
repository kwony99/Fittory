"""런지 판정 (뒤로 내딛는 런지, 정면 카메라) — 계산만 한다. 카메라 · OSC · cv2 · numpy 없음 (테스트: tests/test_lunge.py).

1회 = 서 있음 → 두 발이 앞뒤로 벌어진 채 엉덩이가 런지 선(LUNGE_DOWN)까지 내려감 (LUNGE_HOLD 프레임) → 다시 일어섬(LUNGE_UP).
  - 깊이 = (지금 엉덩이 Y - 서 있을 때 엉덩이 Y) / 다리 길이   (스쿼트와 같은 값)
  - 앞뒤 벌어짐은 두 가지로 본다 (둘 중 하나면 벌어짐). 서 있을 때(캘리브레이션) 값을 빼고 본다 → 비스듬히 서 있어도 안 셈
      ① 화면: 두 발목 높이 차이 / 다리 길이 — 카메라에 가까운 앞발이 화면에서 더 아래, 뒤로 뺀 발은 더 위
      ② 3D: MediaPipe 월드 좌표 두 발목 z 차이 (m) — z 가 큰 발이 카메라에서 먼 뒤 발
  - 뒤로 뺀 발 = 그 발목이 화면 가운데(엉덩이 가운데)보다 왼쪽이면 -1, 오른쪽이면 +1.
    화면은 거울(cv2.flip)이라 화면 왼쪽 = 플레이어 왼발. MediaPipe 의 좌우 이름(27/28)은 거울 화면에서 믿지 않고 위치로만 본다.
  - 런지 선까지 안 내려가고 일어나면 '얕음' (fail) — 스쿼트의 squatfail 과 같은 모양.
스쿼트는 두 발이 나란해서 벌어짐이 없으니 런지로 세지 않는다. 기준값은 사용자 카메라 기록으로 맞춘다 (HANDOFF.md 18-8).
"""
from typing import NamedTuple

# ---------------- 기준값 ----------------
LUNGE_START    = 0.14  # 깊이가 이만큼 넘고 벌어져 있으면 "내려가는 중"
LUNGE_DOWN     = 0.22  # 깊이가 이만큼 (벌어진 채) 내려가야 1회의 전제 조건 (12/10 부터 스쿼트 SQ_DOWN 도 0.22)
LUNGE_UP       = 0.12  # 깊이가 이 아래로 올라오면 일어섬 (START 보다 낮게 → 벌린 채 서 있는 자세에서 떨림 방지)
LUNGE_STAG     = 0.10  # ① 화면 발목 높이 차이 / 다리 길이 — 서 있을 때보다 이만큼 더 벌어지면 벌어짐
LUNGE_STAG_Z   = 0.15  # ② 3D 발목 z 차이 (m) — 서 있을 때보다 이만큼 더 벌어지면 벌어짐
LUNGE_HOLD     = 2     # 바닥(LUNGE_DOWN + 벌어짐)이 이만큼 연속 프레임이어야 인정 (잘못 인식 방지)
LUNGE_COOLDOWN = 0.4   # 1회 뒤 다음 1회까지 최소 간격(초) — 바닥에서 흔들려 두 번 세는 것 방지

STAND_FOLLOW_UP   = 0.05  # 런지 깊이의 기준 (서 있는 엉덩이 높이) 을 프레임마다 이만큼 따라감: 지금 엉덩이가 기준보다 위면 빨리
STAND_FOLLOW_DOWN = 0.01  #   기준보다 아래면 천천히 (스쿼트 · 런지로 잠깐 내려가 있는 동안은 거의 안 움직이게)
LUNGE_VIS      = 0.5   # 런지 자세 신뢰도: 코 · 어깨 · 엉덩이 · 앞 발목은 이만큼 (runner_pose.py VIS_MIN 과 같음)
LUNGE_KNEE_VIS = 0.3   # 두 무릎은 이만큼만 (뒤 무릎도 조금 가려짐 — 11/25 기록 0.56 ~ 0.87)

# ---------------- 랜드마크 번호 (runner_pose.py 와 같음) ----------------
NOSE = 0
L_SH, R_SH = 11, 12
L_HIP, R_HIP = 23, 24
L_KNE, R_KNE = 25, 26
L_ANK, R_ANK = 27, 28


class LungeFrame(NamedTuple):
    depth: float    # (엉덩이 Y - 서 있을 때 엉덩이 Y) / 다리 길이  (+ 내려감)
    stag2d: float   # 화면 두 발목 높이 차이 / 다리 길이
    stagz: float    # 3D 두 발목 z 차이 (m), 월드 좌표가 없으면 0
    side2d: int     # 화면에서 더 위에 있는 발목(뒤 발)의 쪽: -1 왼쪽 / +1 오른쪽 / 0 같음
    sidez: int      # 3D 에서 더 먼 발목(뒤 발)의 쪽: -1 / +1 / 0 (월드 좌표 없음)


def _side(x, center):
    if x < center:
        return -1
    if x > center:
        return 1
    return 0


def lunge_frame(lms, wlms, base_hip, leg):
    """화면 랜드마크(lms)와 3D 랜드마크(wlms, 없으면 None)로 이 프레임의 런지 값을 잰다."""
    hip_y = (lms[L_HIP].y + lms[R_HIP].y) / 2
    hip_cx = (lms[L_HIP].x + lms[R_HIP].x) / 2
    leg = max(leg, 1e-6)
    depth = (hip_y - base_hip) / leg
    a, b = lms[L_ANK], lms[R_ANK]
    stag2d = abs(a.y - b.y) / leg
    if a.y < b.y:
        side2d = _side(a.x, hip_cx)
    elif b.y < a.y:
        side2d = _side(b.x, hip_cx)
    else:
        side2d = 0
    stagz, sidez = 0.0, 0
    if wlms is not None:
        za, zb = wlms[L_ANK].z, wlms[R_ANK].z
        stagz = abs(za - zb)
        if za > zb:
            sidez = _side(a.x, hip_cx)
        elif zb > za:
            sidez = _side(b.x, hip_cx)
    return LungeFrame(depth, stag2d, stagz, side2d, sidez)


def staggered(f, base2d, basez):
    """(두 발이 앞뒤로 벌어졌나, 뒤 발 쪽 -1 / +1 / 0). base2d · basez = 서 있을 때(캘리브레이션) 값."""
    ok2d = f.stag2d - base2d >= LUNGE_STAG
    okz = f.stagz - basez >= LUNGE_STAG_Z
    if ok2d:
        return True, f.side2d
    if okz:
        return True, f.sidez
    return False, 0


def _vis(lm):
    v = getattr(lm, 'visibility', None)
    return 1.0 if v is None else v


def _back_ankle(lms, wlms, f, base2d, basez):
    """뒤 발목 번호 (staggered() 와 같은 순서: 화면에서 벌어졌으면 화면에서 더 위 발목, 아니면 3D 에서 더 먼 발목).
    두 발이 벌어지지 않았으면 None."""
    if f.stag2d - base2d >= LUNGE_STAG:
        return L_ANK if lms[L_ANK].y < lms[R_ANK].y else R_ANK
    if wlms is not None and f.stagz - basez >= LUNGE_STAG_Z:
        return L_ANK if wlms[L_ANK].z > wlms[R_ANK].z else R_ANK
    return None


def stance_seen(lms, wlms, leg, base2d, basez):
    """뒤 발목이 앞다리에 가려진 뒤로 런지 자세도 '몸이 보인다'로 칠지 (11/25 사용자 기록: 정면에서 한 발을 뒤로 빼고
    내려가면 뒤 발목 신뢰도가 0.12 ~ 0.31 → 전신 9점 0.5 기준에 걸려 빨간 '추적 끊김'). 조건:
    코 · 어깨 · 엉덩이 LUNGE_VIS 이상, 두 무릎 LUNGE_KNEE_VIS 이상, 두 발이 앞뒤로 벌어짐 (staggered),
    앞 발목 (뒤 발목이 아닌 쪽) LUNGE_VIS 이상. 앞 발목은 엉덩이 가운데의 어느 쪽인지가 아니라 뒤 발목이 아닌 발목
    (뒤 발을 앞 발 바로 뒤로 빼면 두 발목이 같은 쪽 — 11/25 기록 101 s). 두 발이 나란한데 발목이 안 보이면 (화면 밖) False."""
    if min(_vis(lms[i]) for i in (NOSE, L_SH, R_SH, L_HIP, R_HIP)) < LUNGE_VIS:
        return False
    if min(_vis(lms[L_KNE]), _vis(lms[R_KNE])) < LUNGE_KNEE_VIS:
        return False
    back = _back_ankle(lms, wlms, lunge_frame(lms, wlms, 0.0, leg), base2d, basez)
    if back is None:
        return False
    front = R_ANK if back == L_ANK else L_ANK
    return _vis(lms[front]) >= LUNGE_VIS


class StandBase:
    """런지 깊이의 기준 = 지금 서 있는 엉덩이 높이 (화면 y). 캘리브레이션 값에서 시작해서 lunge_step 이 (전신이 보이고 두 발이
    나란할 때) 따라가게 한다 → 캘리브레이션 뒤 앞뒤로 옮겨 서도 깊이가 맞음 (11/25 기록: 카메라 쪽으로 1.4배
    가까이 섰더니 서 있어도 깊이 -0.35 → 런지가 0.03 ~ 0.28 로만 잡힘)."""

    def __init__(self, hip=0.0):
        self.hip = hip

    def update(self, hip_y):
        a = STAND_FOLLOW_UP if hip_y < self.hip else STAND_FOLLOW_DOWN
        self.hip += (hip_y - self.hip) * a


def lunge_step(lw, sb, now, lms, wlms, good, leg, base2d, basez):
    """런지 1프레임 (runner_pose.py · pose_replay.py 가 같이 씀): 지금 서 있는 높이 (sb) 기준 깊이로 lw.update,
    그 뒤 전신이 보이고 (good) 두 발이 나란하면 sb 가 이 엉덩이 높이를 따라간다. lw 가 런지 중 (descend / down) 이어도
    따라감 — 안 그러면 기준이 낡은 채 런지 중으로 들어갔을 때 서 있어도 깊이가 LUNGE_UP 아래로 안 와서 끝까지 멈춤
    (11/25 기록 119.5 ~ 147 s). 런지 중엔 두 발이 벌어져 있어서 거의 안 움직임. 돌려줌 = lw.update 결과 ('rep' / 'fail' / None)."""
    f = lunge_frame(lms, wlms, sb.hip, leg)
    stag, side = staggered(f, base2d, basez)
    ev = lw.update(now, f.depth, stag, side)
    if good and not stag:
        sb.update((lms[L_HIP].y + lms[R_HIP].y) / 2)
    return ev


class LungeWatch:
    """런지 1회 판정. update() 는 1회가 끝난 프레임에 'rep', 얕게 내려갔다 일어난 프레임에 'fail', 그 밖엔 None."""

    def __init__(self):
        self.reps = 0
        self.left = 0              # 왼발을 뒤로 뺀 런지 수 (화면 표시용, 실제 카운트는 언리얼이 센다)
        self.right = 0
        self.fails = 0
        self.last_side = 0         # 마지막 1회의 뒤 발 (-1 / +1)
        self.last_rep = -1e9
        self.reset()

    def reset(self):
        """진행 중인 1회만 버린다 (횟수는 그대로). 캘리브레이션 끝 · 추적 끊김 때."""
        self.state = 'stand'       # stand / descend / down
        self.hold = 0
        self.stag_frames = 0
        self.max_depth = 0.0
        self.votes = []            # 내려가 있는 동안 본 뒤 발 쪽

    def _vote(self, side):
        if side:
            self.votes.append(side)

    def _pick_side(self):
        n_left = self.votes.count(-1)
        n_right = self.votes.count(1)
        if n_left > n_right:
            return -1
        if n_right > n_left:
            return 1
        return self.votes[-1] if self.votes else 0

    def update(self, now, depth, stag, side):
        if self.state == 'stand':
            if depth > LUNGE_START and stag:
                self.state = 'descend'
                self.hold, self.stag_frames, self.max_depth = 0, 1, depth
                self.votes = []
                self._vote(side)
            return None

        if self.state == 'descend':
            self.max_depth = max(self.max_depth, depth)
            if stag:
                self.stag_frames += 1
                self._vote(side)
            if depth >= LUNGE_DOWN and stag:
                self.hold += 1
                if self.hold >= LUNGE_HOLD:
                    self.state = 'down'
            else:
                self.hold = 0
            if depth < LUNGE_UP:
                shallow = self.stag_frames >= LUNGE_HOLD and self.max_depth < LUNGE_DOWN
                self.reset()
                if shallow:
                    self.fails += 1
                    return 'fail'
            return None

        # down
        if stag:
            self._vote(side)
        if depth < LUNGE_UP:
            picked = self._pick_side()
            self.reset()
            if now - self.last_rep < LUNGE_COOLDOWN:
                return None
            self.reps += 1
            if picked < 0:
                self.left += 1
            elif picked > 0:
                self.right += 1
            self.last_side = picked
            self.last_rep = now
            return 'rep'
        return None

    def status(self):
        """디버그 창 한 줄."""
        return f'{self.state.upper()}  fails {self.fails}'
