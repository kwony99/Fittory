"""스쿼트 상태 머신 — 계산만 한다 (테스트: tests/test_squat.py). runner_pose.py 와 claude_tools/pose_replay.py 가 같이 쓴다.

2026-12-07 (HANDOFF.md 40장): runner_pose.py 안에 있던 if / elif 를 그대로 옮기고 `blocked` 하나를 더함.
  blocked = 사이드 런지 자세 중 (jellygym/sidelunge.py SideLungeWatch.busy) — 사이드 런지도 엉덩이가 내려가서
  스쿼트로 잡히면 보스전에서 버니가 레이저를 피하다 쪼그려 앉으므로, 그동안은 새로 세지 않는다.
기준값 (SQ_START · SQ_DOWN · SQ_UP) 은 runner_pose.py 에 그대로 두고 인자로 받는다 (옛 상수 줄은 test_runner_wiring.py 가 지킴).

2026-12-15 밤 (HANDOFF.md 75장, 설계 Docs/AI_Handoff/specs/2026-12-15-squat-jump-tighten-design.md) — 사용자: "스쿼트도 아주 살짝
엉덩이만 내려도 스쿼트로 인식돼고 점프스쿼트는 … 카메라 앞으로 조금 걸어가면 점프스쿼트로 인식되거나 … 까치발만 살짝 들어도 점프스쿼트로 쳐"
  - 스쿼트: 깊이 (SQ_DOWN 0.22, 그대로) 에 더해 화면 무릎 각도 (두 다리 평균) 가 SQ_KNEE 아래로 굽어야 '앉음'.
    기록 45판 (12/11 ~ 12/15): 진짜 스쿼트 184번 모두 147° 이하까지 굽음, 살짝 앉기 5번 153 ~ 162°, 카메라 쪽으로 걷기 3번 171 ~ 173°.
    엉덩이 깊이로는 못 가름 (캘리브레이션 때 선 거리에 따라 값이 달라짐: 12/15 살짝 앉기 0.256 · 0.283 = 12/10 보통 스쿼트 0.25 ~ 0.28).
  - 점프 스쿼트 (JumpSquatWatch, runner_pose.py 에서 옮겨 옴): 스쿼트 1번에 1번만 + 발목이 앉아 있을 때보다 다리 길이의 JS_FEET 위로
    (= 발이 바닥에서 떨어짐). 기록: 진짜 점프 57번 = 0.120 ~ 0.283, 까치발 2번 = 0.047 · 0.072. 코 높이로는 못 가름
    (진짜 0.11 ~ 0.31 · 까치발 0.13 ~ 0.14). 카메라 쪽으로 걸으면 (카메라가 코보다 낮아서) 엉덩이는 내려가 보이고 (= 앉음)
    코는 올라가 보여서 (= 뜀) 전에는 '앉음' 인 동안 매 프레임 1회 = 1초에 30번씩 셌음 (기록 전체 1,196번 중 진짜 57번).
"""
import math

SQ_KNEE = 150.0   # 화면 무릎 각도 (엉덩이 - 무릎 - 발목, 두 다리 평균, 가로는 화면 비율을 곱함) 가 이 아래여야 '앉음' (12/15)
JS_FEET = 0.10    # 점프 스쿼트: 발목이 앉아 있을 때 (평균) 보다 캘리브레이션 다리 길이의 이만큼 위여야 = 발이 바닥에서 떨어짐 (12/15)


def _angle(a, b, c, aspect):
    """b 의 화면 각도 (도). 가로는 aspect 를 곱함. 길이가 0 이면 180 (굽지 않은 것으로)."""
    v1 = ((a.x - b.x) * aspect, a.y - b.y)
    v2 = ((c.x - b.x) * aspect, c.y - b.y)
    n1, n2 = math.hypot(*v1), math.hypot(*v2)
    if n1 * n2 == 0:
        return 180.0
    return math.degrees(math.acos(max(-1.0, min(1.0, (v1[0] * v2[0] + v1[1] * v2[1]) / (n1 * n2)))))


def knee_angle_2d(lms, aspect=1.0):
    """두 무릎의 화면 각도 평균 (엉덩이 23/24 - 무릎 25/26 - 발목 27/28). 기록 (pose_log.csv 화면 x · y) 으로 다시 잴 수 있게 3D 대신 화면 좌표."""
    return (_angle(lms[23], lms[25], lms[27], aspect) + _angle(lms[24], lms[26], lms[28], aspect)) / 2


def squat_step(state, depth, blocked, start, down, up, bent=True):
    """한 프레임. state = 'stand' / 'descend' / 'down', depth = (엉덩이 Y - 캘리브레이션 엉덩이 Y) / 다리 길이 (+ 내려감).
    돌려줌: (새 state, 사건) — 사건 = 'down' (내려가는 중에 depth ≥ down 이고 bent) / 'fail' (내려가다 depth < up 으로 일어남 = 얕음) /
    'up' (바닥에서 depth < up = 1회) / None.
    bent = 이 프레임 무릎이 굽었나 (runner_pose.py: knee_angle_2d ≤ SQ_KNEE, 12/15). 안 주면 True (옛 규칙과 같음).
      깊이만 넘고 무릎이 안 굽었으면 '내려가는 중' 그대로 → 무릎이 굽으면 그때 '앉음', 그대로 일어나면 '얕음'. '앉음' 뒤엔 무릎을 안 봄.
    blocked 이면 새로 세지 않는다: 'descend' 는 조용히 'stand' 로 (squatfail 안 보냄), 'stand' · 'down' 은 그대로 (사건 없음)."""
    if blocked:
        return ('stand' if state == 'descend' else state), None
    if state == 'stand':
        if depth > start:
            return 'descend', None
    elif state == 'descend':
        if depth >= down and bent:
            return 'down', 'down'
        if depth < up:
            return 'stand', 'fail'
    elif state == 'down':
        if depth < up:
            return 'stand', 'up'
    return state, None


def upright_sample(nose_y, hip_y, ankle_y):
    """캘리브레이션 표본으로 쓸 만한가 = 바로 선 자세 (화면 Y 는 아래로 커짐: 코 < 엉덩이 < 발목, 몸통 · 다리 > 0.05).
    12/11 새벽: 예전엔 abs() 로 재서 몸을 숙인 자세 (코가 엉덩이 아래) 도 받아들여 엉덩이 기준이 화면 위쪽에 굳은 적 있음."""
    return hip_y - nose_y > 0.05 and ankle_y - hip_y > 0.05


class JumpSquatWatch:
    """점프 스쿼트 1회 (12/15 runner_pose.py 에서 옮겨 옴, 테스트 tests/test_squat.py JumpSquatWatchTest).
    스쿼트로 앉은 동안 (squat_down) + 일어난 뒤 window 초 안에, 코가 서 있을 때보다 몸통의 rise 위 (dy < -rise) **그리고**
    발목이 앉아 있던 동안의 평균 높이 (= 바닥) 보다 다리 길이의 feet 위 (= 발이 떨어짐) 이면 1회.
    스쿼트 1번에 1번만: 센 뒤엔 다음 '앉음' 까지 안 받음 (전에는 앉은 채 코가 올라가 보이면 매 프레임 셌음)."""

    def __init__(self, rise, window, feet=JS_FEET):
        self.rise = rise
        self.window = window
        self.feet = feet
        self.reps = 0
        self.reset()

    def reset(self):
        """진행 중인 것만 버린다 (캘리브레이션 끝 · 추적 끊김). 센 수는 그대로."""
        self.until = 0.0          # 이 시각까지 점프 스쿼트를 받는다
        self.in_down = False      # 지금 '앉음' 인가 (새 '앉음' 이면 다시 받음)
        self.used = True          # 이번 스쿼트에서 이미 셌나 (처음엔 스쿼트 전이라 안 받음)
        self.floor_sum = 0.0      # 앉아 있는 동안 발목 높이 (화면 y) 합 · 수 → 평균 = 바닥
        self.floor_n = 0

    def armed(self, now):
        return now <= self.until and not self.used

    def update(self, now, squat_down, dy, ankle_y, leg):
        """한 프레임. squat_down = 스쿼트 상태가 'down', dy = (코 Y - 서 있을 때 코 Y) / 몸통 (- = 올라감),
        ankle_y = 두 발목 화면 Y 평균, leg = 캘리브레이션 다리 길이. 1회면 True."""
        if squat_down:
            if not self.in_down:                     # 새 스쿼트의 '앉음' → 다시 받음, 바닥 새로 잼
                self.in_down = True
                self.used = False
                self.floor_sum, self.floor_n = 0.0, 0
            self.floor_sum += ankle_y
            self.floor_n += 1
            self.until = now + self.window
        else:
            self.in_down = False
        if not self.armed(now) or self.floor_n == 0:
            return False
        lift = (self.floor_sum / self.floor_n - ankle_y) / max(leg, 1e-6)
        if dy < -self.rise and lift >= self.feet:
            self.used = True
            self.until = 0.0
            self.reps += 1
            return True
        return False
