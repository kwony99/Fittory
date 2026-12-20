"""jellygym/squat.py 단위 테스트 — 스쿼트 상태 머신 (Tools/vision 에서: python -m unittest discover -s tests)"""
import ast
import os
import re
import sys
import unittest
from types import SimpleNamespace

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from jellygym.squat import squat_step, upright_sample  # noqa: E402

# runner_pose.py 와 같은 값 (그쪽 값은 test_runner_wiring.py 의 test_old_constants_kept 가 지킴)
START, DOWN, UP = 0.10, 0.22, 0.10
RUNNER = os.path.join(os.path.dirname(HERE), 'runner_pose.py')
REPLAY = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(HERE))), 'Docs', 'AI_Handoff', 'claude_tools', 'pose_replay.py')


def consts(path):
    """파일에서 SQ_START · SQ_DOWN · SQ_UP 값을 읽는다 (runner_pose.py 는 불러오면 카메라가 켜져서 글자로)."""
    with open(path, encoding='utf-8') as f:
        src = f.read()
    return tuple(float(re.search(r'^%s\s*=\s*([0-9.]+)' % k, src, re.M).group(1)) for k in ('SQ_START', 'SQ_DOWN', 'SQ_UP'))


def run(depths, blocked=None, state='stand'):
    """깊이 목록을 차례로 넣고 (마지막 상태, 사건 목록)."""
    evs = []
    for i, d in enumerate(depths):
        b = blocked[i] if blocked else False
        state, ev = squat_step(state, d, b, START, DOWN, UP)
        if ev:
            evs.append(ev)
    return state, evs


def ramp(a, b, n):
    return [a + (b - a) * (i + 1) / n for i in range(n)]


class SquatStepTest(unittest.TestCase):
    def test_full_squat(self):
        self.assertEqual(run([0.0] * 3 + ramp(0.0, 0.35, 8) + [0.35] * 3 + ramp(0.35, 0.0, 8))[1], ['down', 'up'])

    def test_shallow(self):
        self.assertEqual(run([0.0] * 3 + ramp(0.0, 0.2, 6) + ramp(0.2, 0.0, 6))[1], ['fail'])

    def test_standing(self):
        self.assertEqual(run([0.0, 0.05, 0.09, 0.0] * 10), ('stand', []))

    def test_blocked_descend_silent(self):
        depths = [0.0, 0.15, 0.2, 0.2, 0.05, 0.0]
        blocked = [False, False, True, True, False, False]
        state, evs = run(depths, blocked)
        self.assertEqual((state, evs), ('stand', []))
        self.assertEqual(squat_step('descend', 0.2, True, START, DOWN, UP), ('stand', None))
        # 막힘이 엉덩이가 아직 낮을 때 풀리면 다시 '내려가는 중' 부터 본다 (그대로 일어나면 얕음)
        self.assertEqual(run([0.2, 0.15, 0.05], [True, False, False])[1], ['fail'])

    def test_blocked_stand_stays(self):
        self.assertEqual(squat_step('stand', 0.5, True, START, DOWN, UP), ('stand', None))

    def test_blocked_down_holds(self):
        state, evs = run([0.35, 0.2, 0.0, 0.0], [True] * 4, state='down')
        self.assertEqual((state, evs), ('down', []))
        self.assertEqual(squat_step(state, 0.0, False, START, DOWN, UP), ('stand', 'up'))

    def test_edges(self):
        self.assertEqual(squat_step('stand', START, False, START, DOWN, UP), ('stand', None))      # 넘어야 내려가는 중
        self.assertEqual(squat_step('descend', DOWN, False, START, DOWN, UP), ('down', 'down'))   # 선에 닿으면 인정
        self.assertEqual(squat_step('down', UP, False, START, DOWN, UP), ('down', None))          # 선 아래로 와야 일어섬
        self.assertEqual(squat_step('descend', UP - 0.01, False, START, DOWN, UP), ('stand', 'fail'))

    def test_python311_syntax(self):
        for p in (os.path.join(os.path.dirname(HERE), 'jellygym', 'squat.py'), os.path.abspath(__file__)):
            with open(p, encoding='utf-8') as f:
                ast.parse(f.read(), feature_version=(3, 11))


class RunnerSquatLineTest(unittest.TestCase):
    """2026-12-10 밤 사용자: "거의 주저앉을 수준으로 내려가야 스쿼트로 인정이 돼" — 그날 기록 (Saved/Fittory/Runtime/1AF6A4C0… 23:34,
    0EDA2F01… 17:19) 에서 실패로 끝난 보통 스쿼트의 가장 깊은 곳 (깊이 = 엉덩이가 내려간 양 / 다리 길이)."""
    USER_DIPS = (0.226, 0.252, 0.253, 0.259, 0.282)
    WOBBLE = (0.144, 0.159, 0.20)          # 서 있다 살짝 흔들림 · 일어난 직후 출렁임 (17:32 기록) — 계속 얕음

    def dip(self, peak, c):
        start, down, up = c
        state, evs = 'stand', []
        for d in [0.0] * 3 + ramp(0.0, peak, 8) + [peak] * 3 + ramp(peak, 0.0, 8):
            state, ev = squat_step(state, d, False, start, down, up)
            if ev:
                evs.append(ev)
        return evs

    def test_user_squats_count(self):
        c = consts(RUNNER)
        for pk in self.USER_DIPS:
            self.assertEqual(self.dip(pk, c), ['down', 'up'], 'peak %.3f with %s' % (pk, c))

    def test_wobble_still_shallow(self):
        c = consts(RUNNER)
        for pk in self.WOBBLE:
            self.assertEqual(self.dip(pk, c), ['fail'], 'peak %.3f with %s' % (pk, c))

    def test_mirrors_follow_runner(self):
        # 기록을 다시 돌리는 pose_replay.py 와 이 파일 맨 위 값이 runner_pose.py 와 같아야 한다
        self.assertEqual(consts(REPLAY), consts(RUNNER))
        self.assertEqual((START, DOWN, UP), consts(RUNNER))


class CalibUprightTest(unittest.TestCase):
    """12/11 새벽 00:53 기록: 캘리브레이션 3초 동안 몸을 숙인 자세 (코 0.77 · 엉덩이 0.17 · 발목 0.76 = 코가 엉덩이보다 아래) 를
    abs() 로 재서 받아들임 → 엉덩이 기준 0.15 → 바로 선 엉덩이 0.50 이 '깊이 0.54' 라 추적 복귀 (깊이 < SQ_UP) 가 영영 안 됨 → 그 판은 아무 동작도 안 셈.
    캘리브레이션 표본은 바로 선 자세 (코 < 엉덩이 < 발목, 화면 Y 가 아래로 커짐) 만."""

    def test_standing_ok(self):
        self.assertTrue(upright_sample(0.08, 0.50, 0.86))

    def test_bent_over_rejected_real_1211(self):
        # F9ED7938 12.048초 (캘리브레이션이 끝난 프레임)
        self.assertFalse(upright_sample(0.76664, (0.16899 + 0.16230) / 2, (0.74960 + 0.77294) / 2))

    def test_too_short_rejected(self):
        # 예전 조건 (몸통 · 다리 > 0.05) 그대로
        self.assertFalse(upright_sample(0.47, 0.50, 0.86))
        self.assertFalse(upright_sample(0.08, 0.50, 0.53))

    def test_runner_uses_it(self):
        with open(RUNNER, encoding='utf-8') as f:
            src = f.read()
        self.assertIn('from jellygym.squat import squat_step, upright_sample', src)
        self.assertIn('if good and upright_sample(nose_y, hip_y, ankle_y):', src)
        self.assertNotIn('if good and torso > 0.05 and leg_len > 0.05:', src)


# ---------------- 12/15 밤 (HANDOFF.md 75장): 무릎이 굽어야 스쿼트 · 발이 떨어져야 점프 스쿼트 ----------------
# 사용자 (12/15 21:29): "스쿼트도 아주 살짝 엉덩이만 내려도 스쿼트로 인식돼고 점프스쿼트는 … 카메라 앞으로 조금 걸어가면 점프스쿼트로
#   인식되거나 … 스쿼트를 한 후 까치발만 살짝 들어도 점프스쿼트로 쳐" (설계 Docs/AI_Handoff/specs/2026-12-15-squat-jump-tighten-design.md)
ASPECT = 640 / 480                    # 웹캠 화면 비율 (runner_pose.py 는 w / h)
DATA = os.path.join(HERE, 'data', 'squat_jump_1215.csv')
KEY_IDS = (0, 11, 12, 23, 24, 25, 26, 27, 28)


def P(x, y):
    return SimpleNamespace(x=x, y=y, z=0.0, visibility=1.0)


def two_legs(left, right):
    """left / right = ((엉덩이 x, y), (무릎 x, y), (발목 x, y)) → 33칸 랜드마크 (다리 6점만)."""
    lms = [None] * 33
    for ids, pts in (((23, 25, 27), left), ((24, 26, 28), right)):
        for i, (x, y) in zip(ids, pts):
            lms[i] = P(x, y)
    return lms


STRAIGHT = ((0.45, 0.50), (0.45, 0.70), (0.45, 0.90))
# 화면에서 정확히 90°: 무릎에서 발목이 가로로 (가로 · 세로가 직각이라 화면 비율과 상관없음)
RIGHT = ((0.55, 0.50), (0.55, 0.70), (0.55 + 0.20 / ASPECT, 0.70))
# 정강이가 화면에서 45° (가로 0.1 / ASPECT, 세로 0.1 → 가로에 화면 비율을 곱하면 같은 길이) → 무릎 135°.
# 비율을 안 곱하면 36.87° → 143.13° (가로는 640 픽셀, 세로는 480 픽셀이라 좌표 0~1 을 그대로 쓰면 각도가 틀림)
SLANT = ((0.55, 0.50), (0.55, 0.70), (0.55 + 0.10 / ASPECT, 0.80))


class KneeAngleTest(unittest.TestCase):
    def test_straight(self):
        from jellygym.squat import knee_angle_2d
        self.assertAlmostEqual(knee_angle_2d(two_legs(STRAIGHT, STRAIGHT), ASPECT), 180.0, places=3)

    def test_right_angle(self):
        from jellygym.squat import knee_angle_2d
        self.assertAlmostEqual(knee_angle_2d(two_legs(RIGHT, RIGHT), ASPECT), 90.0, places=3)

    def test_uses_aspect(self):
        from jellygym.squat import knee_angle_2d
        self.assertAlmostEqual(knee_angle_2d(two_legs(SLANT, SLANT), ASPECT), 135.0, places=3)
        self.assertAlmostEqual(knee_angle_2d(two_legs(SLANT, SLANT), 1.0), 143.130, places=2)

    def test_two_legs_averaged(self):
        from jellygym.squat import knee_angle_2d
        self.assertAlmostEqual(knee_angle_2d(two_legs(STRAIGHT, RIGHT), ASPECT), 135.0, places=3)

    def test_zero_length_is_straight(self):
        from jellygym.squat import knee_angle_2d
        same = ((0.5, 0.7), (0.5, 0.7), (0.5, 0.9))          # 엉덩이 = 무릎 (못 잼) → 굽지 않은 것으로
        self.assertAlmostEqual(knee_angle_2d(two_legs(same, same), ASPECT), 180.0, places=3)


def run_bent(depths, bents, state='stand'):
    from jellygym.squat import squat_step as step
    evs = []
    for d, b in zip(depths, bents):
        state, ev = step(state, d, False, START, DOWN, UP, b)
        if ev:
            evs.append(ev)
    return state, evs


class SquatKneeTest(unittest.TestCase):
    def test_value(self):
        from jellygym.squat import SQ_KNEE
        self.assertEqual(SQ_KNEE, 150.0)

    def test_default_is_old_rule(self):
        # bent 를 안 주면 (테스트 · 옛 호출) 지금까지와 같음
        self.assertEqual(squat_step('descend', DOWN, False, START, DOWN, UP), ('down', 'down'))

    def test_straight_knees_fail(self):
        # 엉덩이만 0.35 까지 내려가고 무릎은 안 굽음 (카메라 쪽으로 걷기 · 살짝 앉기) → 1회 아님, '얕음' 1번
        depths = [0.0] * 3 + ramp(0.0, 0.35, 8) + [0.35] * 3 + ramp(0.35, 0.0, 8)
        self.assertEqual(run_bent(depths, [False] * len(depths)), ('stand', ['fail']))

    def test_bend_comes_after_the_line(self):
        # 깊이 선 (0.22) 은 먼저 넘고 무릎은 조금 뒤에 150° 아래로 → 그때 '앉음', 일어나면 1회
        depths = [0.0] * 3 + ramp(0.0, 0.35, 8) + [0.35] * 3 + ramp(0.35, 0.0, 8)
        bents = [False] * 9 + [True] * 6 + [False] * 8
        self.assertEqual(run_bent(depths, bents), ('stand', ['down', 'up']))

    def test_bent_but_shallow(self):
        depths = [0.0] * 3 + ramp(0.0, 0.2, 6) + ramp(0.2, 0.0, 6)
        self.assertEqual(run_bent(depths, [True] * len(depths)), ('stand', ['fail']))

    def test_down_then_knees_straighten(self):
        # 앉은 뒤 (down) 엔 무릎을 안 봄 — 일어나는 동안 무릎이 펴져도 1회
        self.assertEqual(run_bent([0.3, 0.2, 0.05], [False] * 3, state='down'), ('stand', ['up']))


def read_windows():
    """tests/data/squat_jump_1215.csv = 12/15 21:2x 빌드 판 (Saved/Fittory/Runtime/5D20FAAA… pose_log.csv) 에서 자른 줄:
    다시 맞추기 3초 (ready 0, 169.2 ~ 172.1 초) + 183.5 ~ 206.0 (스쿼트 → 점프 스쿼트 2번 · 얕은 스쿼트 + 점프 · 스쿼트 + 까치발 2번)
    + 233.8 ~ 237.6 (카메라 쪽으로 걸어감) + 257.8 ~ 262.0 (살짝 앉기 + 다시 걸어감). 팔 · 3D z 칸은 비움.
    돌려줌: (base_nose, body, [창마다 줄 목록]) — base_nose · body 는 runner_pose.py 캘리브레이션처럼 바로 선 표본의 평균."""
    from jellygym.poselog import read_log, row_landmarks
    rows = read_log(DATA)
    samples, wins, last = [], [], None
    for r in rows:
        lms, _ = row_landmarks(r)
        if lms is None:
            continue
        good = min(lms[i].visibility for i in KEY_IDS) > 0.5
        nose_y, hip_y = lms[0].y, (lms[23].y + lms[24].y) / 2
        ankle_y = (lms[27].y + lms[28].y) / 2
        if r['ready'] == '0':
            if good and upright_sample(nose_y, hip_y, ankle_y):
                samples.append((nose_y, hip_y - nose_y))
            continue
        t = float(r['t'])
        if last is None or t - last > 0.5:
            wins.append([])
        wins[-1].append((t, good, lms, float(r['base_hip']), float(r['leg'])))
        last = t
    n = len(samples)
    return sum(s[0] for s in samples) / n, sum(s[1] for s in samples) / n, wins


def log_events(knee=True, jump=False):
    """창마다 runner_pose.py 판정 칸처럼: 깊이 · dy → squat_step (무릎 조건 knee) → (jump 이면) JumpSquatWatch.
    돌려줌: 창마다 [(t, 사건)] — 사건 = 'down' / 'up' / 'fail' / 'jumpsquat'."""
    from jellygym.squat import knee_angle_2d, SQ_KNEE
    base_nose, body, wins = read_windows()
    out = []
    for win in wins:
        state, evs = 'stand', []
        jsq = None
        if jump:
            from jellygym.squat import JumpSquatWatch
            jsq = JumpSquatWatch(0.08, 1.0)                    # runner_pose.py JS_RISE · JS_WINDOW
        for t, good, lms, base_hip, leg in win:
            if not good:
                continue
            hip_y = (lms[23].y + lms[24].y) / 2
            ankle_y = (lms[27].y + lms[28].y) / 2
            depth = (hip_y - base_hip) / leg
            dy = (lms[0].y - base_nose) / body
            bent = knee_angle_2d(lms, ASPECT) <= SQ_KNEE if knee else True
            state, ev = squat_step(state, depth, False, START, DOWN, UP, bent)
            if ev:
                evs.append((t, ev))
            if jsq is not None and jsq.update(t, state == 'down', dy, ankle_y, leg):
                evs.append((t, 'jumpsquat'))
        out.append(evs)
    return out


def times(evs, kind):
    return [round(t, 1) for t, e in evs if e == kind]


class RealLogSquatTest(unittest.TestCase):
    """12/15 빌드 판: 진짜 스쿼트 4번은 1회, 살짝 앉기 (무릎 153° · 162°) 와 카메라 쪽으로 걷기 (무릎 171° ~ 178°) 는 1회 아님."""

    def test_old_rule_counted_them(self):
        # 무릎을 안 보던 규칙 (bent 항상 True) 으로는 살짝 앉기 · 걷기도 1회였음 (사용자가 본 것)
        a, b, c = log_events(knee=False)
        self.assertEqual(times(a, 'up'), [187.1, 190.1, 192.7, 198.2, 205.0])
        self.assertEqual(times(b, 'up'), [237.2])
        self.assertEqual(times(c, 'up'), [258.7])

    def test_real_squats_count(self):
        a, _, _ = log_events()
        self.assertEqual(times(a, 'up'), [187.1, 190.1, 198.2, 205.0])

    def test_shallow_dip_is_shallow(self):
        a, _, c = log_events()
        self.assertIn(192.7, times(a, 'fail'))
        self.assertEqual(times(c, 'up'), [])
        self.assertEqual(times(c, 'fail'), [258.7])

    def test_walking_is_not_a_squat(self):
        _, b, c = log_events()
        self.assertEqual(times(b, 'down') + times(b, 'up'), [])
        self.assertEqual([e for t, e in c if t > 260.0], [])


class JumpSquatWatchTest(unittest.TestCase):
    """점프 스쿼트 1회 = 스쿼트로 앉은 동안 ~ 일어난 뒤 window 초 안에, 코가 몸통 rise 위로 **그리고** 발목이 앉아 있을 때보다
    다리 길이의 JS_FEET 위로 (= 발이 바닥에서 떨어짐). 스쿼트 1번에 1번만 (다음 스쿼트에서 다시)."""
    LEG, FLOOR = 0.40, 0.90

    def setUp(self):
        from jellygym.squat import JumpSquatWatch
        self.w = JumpSquatWatch(0.08, 1.0)

    def feed(self, seq):
        """seq = [(t, 앉음?, dy, 발목 y)] → 1회가 나온 시각 목록."""
        return [t for t, down, dy, ank in seq if self.w.update(t, down, dy, ank, self.LEG)]

    def squat(self, t0, n=10):
        return [(t0 + 0.033 * i, True, 0.5, self.FLOOR) for i in range(n)]

    def up(self, t0, dy, lift, n=10):
        """일어나서 (앉음 아님) dy, 발목은 바닥에서 lift (다리 길이 비율) 만큼 위."""
        return [(t0 + 0.033 * i, False, dy, self.FLOOR - lift * self.LEG) for i in range(n)]

    def test_value(self):
        from jellygym.squat import JS_FEET
        self.assertEqual(JS_FEET, 0.10)

    def test_real_jump_once(self):
        got = self.feed(self.squat(0.0) + self.up(0.4, -0.20, 0.15))
        self.assertEqual(len(got), 1)                           # 공중에 있는 여러 프레임에서 한 번만
        self.assertEqual(self.w.reps, 1)

    def test_tiptoe_is_not_a_jump(self):
        # 기록: 까치발은 발목이 0.047 · 0.072 올라감 (진짜 점프 0.120 ~ 0.283)
        self.assertEqual(self.feed(self.squat(0.0) + self.up(0.4, -0.15, 0.07)), [])

    def test_nose_alone_is_not_enough(self):
        self.assertEqual(self.feed(self.squat(0.0) + self.up(0.4, -0.30, 0.0)), [])

    def test_feet_alone_is_not_enough(self):
        self.assertEqual(self.feed(self.squat(0.0) + self.up(0.4, -0.05, 0.20)), [])

    def test_walking_while_down(self):
        # 카메라 쪽으로 걸으면 '앉음' 으로 잡힌 채 코는 올라가 보이고 발목은 화면 아래로 내려감 → 0번 (전에는 매 프레임 1회)
        seq = [(0.033 * i, True, -0.15, self.FLOOR + 0.004 * i) for i in range(60)]
        self.assertEqual(self.feed(seq), [])

    def test_once_per_squat(self):
        # 1회 뒤 같은 스쿼트에서 또 뛰어도 0번
        got = self.feed(self.squat(0.0) + self.up(0.4, -0.20, 0.15) + self.up(0.8, 0.0, 0.0, 3) + self.up(0.9, -0.20, 0.15))
        self.assertEqual(len(got), 1)

    def test_second_squat_rearms(self):
        # 연속 점프 스쿼트: 착지해서 다시 앉으면 (down) 다음 점프도 1회
        seq = self.squat(0.0) + self.up(0.4, -0.20, 0.15) + self.squat(0.8) + self.up(1.2, -0.20, 0.15)
        self.assertEqual(len(self.feed(seq)), 2)

    def test_window_expires(self):
        seq = self.squat(0.0) + self.up(0.4, 0.0, 0.0, 3) + self.up(1.5, -0.20, 0.15)
        self.assertEqual(self.feed(seq), [])

    def test_reset_disarms(self):
        self.feed(self.squat(0.0))
        self.w.reset()
        self.assertFalse(self.w.armed(0.4))
        self.assertEqual(self.feed(self.up(0.4, -0.20, 0.15)), [])

    def test_armed(self):
        self.feed(self.squat(0.0))
        self.assertTrue(self.w.armed(0.5))
        self.feed(self.up(0.4, -0.20, 0.15))
        self.assertFalse(self.w.armed(0.8))                     # 1번 센 뒤엔 다음 스쿼트까지 안 받음


class RealLogJumpTest(unittest.TestCase):
    """12/15 빌드 판: 진짜 점프 스쿼트 2번 (187.1 · 190.2) 만. 얕은 스쿼트 + 점프 (192.8), 스쿼트 + 까치발 (198.3 · 205.1),
    걷기 (전에는 63번 · 24번) 는 0번."""

    def test_only_real_jumps(self):
        a, b, c = log_events(jump=True)
        self.assertEqual(times(a, 'jumpsquat'), [187.1, 190.2])
        self.assertEqual(times(b, 'jumpsquat'), [])
        self.assertEqual(times(c, 'jumpsquat'), [])


class ReplayMirrorTest(unittest.TestCase):
    def test_pose_replay_uses_knee(self):
        with open(REPLAY, encoding='utf-8') as f:
            src = f.read()
        self.assertIn('knee_angle_2d(lms, ASPECT) <= SQ_KNEE', src)


if __name__ == '__main__':
    unittest.main()


SQUAT_REPLAY = os.path.join(os.path.dirname(REPLAY), 'squat_replay.py')


class SquatReplayToolTest(unittest.TestCase):
    """claude_tools/squat_replay.py (기록 전체로 옛 규칙 · 새 규칙 비교, 12/15 HANDOFF.md 75장) 가 runner_pose.py 와 같게 세는지.
    같은 12/15 빌드 기록 자른 것 (DATA) 으로 RealLogSquatTest · RealLogJumpTest 와 같은 답이 나와야 함."""

    @classmethod
    def setUpClass(cls):
        import importlib.util
        from jellygym.poselog import read_log
        spec = importlib.util.spec_from_file_location('squat_replay', SQUAT_REPLAY)
        cls.mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.mod)
        cls.r = cls.mod.replay(read_log(DATA))

    def ups(self, rule):
        return [round(t, 1) for t, e, _ in self.r[rule].squats if e == 'up']

    def test_old_rule_ups(self):
        self.assertEqual(self.ups('old'), [187.1, 190.1, 192.7, 198.2, 205.0, 237.2, 258.7])

    def test_new_rule_ups(self):
        self.assertEqual(self.ups('new'), [187.1, 190.1, 198.2, 205.0])

    def test_removed_squat_knees(self):
        # 살짝 앉기 (192.7) · 카메라 쪽으로 걷기 (237.2) · 살짝 앉기 (258.7) — 가장 굽은 무릎이 모두 SQ_KNEE 150° 위
        self.assertEqual([(round(t, 1), kn) for t, kn in self.mod.removed_squats(self.r)],
                         [(192.7, 153), (237.2, 173), (258.7, 162)])

    def test_new_rule_jumps(self):
        self.assertEqual([round(t, 1) for t, _, _ in self.r['new'].jumps], [187.1, 190.2])
        self.assertTrue(all(feet >= 0.10 for _, _, feet in self.r['new'].jumps))

    def test_old_rule_jumps_many(self):
        self.assertGreater(len(self.r['old'].jumps), 20)          # 옛 규칙: 앉은 채 / 걸으며 매 프레임

    def test_calibration_found(self):
        self.assertEqual(len(self.r['calibs']), 1)
        self.assertGreaterEqual(self.r['calibs'][0][1], 60)       # 캘리브레이션 표본 (바로 선 줄) 이 기록에서 다시 잡힘
