"""jellygym/sidelunge.py 단위 테스트 — 사이드 런지 (Tools/vision 에서: python -m unittest discover -s tests)"""
import ast
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

from jellygym import sidelunge as S  # noqa: E402
from jellygym.sidelunge import SideLungeWatch, side_frame, side_lunge_step, stand_width, SL_NO_FRAME  # noqa: E402
from jellygym.squat import squat_step  # noqa: E402
from jellygym.lunge import LungeWatch, StandBase, lunge_step  # noqa: E402
from jellygym.oblique import CrunchWatch, crunch_step  # noqa: E402
from posegen import side_lunge_body, wide_squat_body, squat_body, lunge_body, crunch, _body  # noqa: E402

FPS = 20
STAND_HIP, LEG, BASE_W = 0.5, 0.4, 0.25          # 서 있을 때 (_body): 엉덩이 y 0.5, 다리 0.4, 두 발목 거리 = 다리의 0.25
SQ = (0.10, 0.22, 0.10)                          # runner_pose.py SQ_START · SQ_DOWN · SQ_UP


def stand(n=4, scale=1.0):
    return [side_lunge_body(width=0.25, depth=0.0, bend=180.0, scale=scale)] * n


def lerp(a, b, t):
    return a + (b - a) * t


def rep(side, depth=0.2, bend=110.0, width=1.0, n=8, hold=6, scale=1.0, swap=False):
    """서 있기 → 옆으로 내딛기 (n) → 무릎을 굽혀 앉기 (n) → 유지 → 일어나기 (n) → 발 모으기 (n) → 서 있기."""
    kw = dict(scale=scale, swap=swap)
    out = [side_lunge_body(side, lerp(0.25, width, (i + 1) / n), 0.0, 180.0, **kw) for i in range(n)]
    down = [side_lunge_body(side, width, lerp(0.0, depth, (i + 1) / n), lerp(180.0, bend, (i + 1) / n), **kw) for i in range(n)]
    hold_f = [side_lunge_body(side, width, depth, bend, **kw)] * hold
    return stand(4, scale) + out + down + hold_f + list(reversed(down)) + list(reversed(out)) + stand(6, scale)


def play(frames, sw=None, aspect=1.0):
    sw = sw or SideLungeWatch()
    out = []
    for i, lms in enumerate(frames):
        ev, _ = side_lunge_step(sw, i / FPS, lms, aspect, STAND_HIP, LEG, BASE_W)
        if ev:
            out.append(ev)
    return out


def events_at(frames):
    sw = SideLungeWatch()
    return [i for i, lms in enumerate(frames) if side_lunge_step(sw, i / FPS, lms, 1.0, STAND_HIP, LEG, BASE_W)[0]]


def squat_events(frames, use_block=True):
    """runner_pose.py 처럼: 깊이 = (엉덩이 y - 캘리브레이션 0.5) / 0.4 를 squat_step 에, 막힘 = 사이드 런지 busy."""
    sw, state, evs = SideLungeWatch(), 'stand', []
    for i, lms in enumerate(frames):
        _, f = side_lunge_step(sw, i / FPS, lms, 1.0, STAND_HIP, LEG, BASE_W)
        depth = ((lms[23].y + lms[24].y) / 2 - 0.5) / 0.4
        state, ev = squat_step(state, depth, sw.busy(f) if use_block else False, *SQ)
        if ev:
            evs.append(ev)
    return evs


class FrameTest(unittest.TestCase):
    def test_frame_values(self):
        for side in (-1, 1):
            f = side_frame(side_lunge_body(side, width=1.0, depth=0.2, bend=110.0), 1.0, STAND_HIP, LEG, BASE_W)
            self.assertAlmostEqual(f.width, 0.75, places=3)
            self.assertAlmostEqual(f.bent, 110.0, delta=1.0)
            self.assertGreaterEqual(f.straight, 170.0)
            self.assertAlmostEqual(f.depth, 0.2, places=6)
            self.assertEqual(f.side, side)
            self.assertTrue(f.stance)
            self.assertEqual(f.seen, side)

    def test_standing_frame(self):
        for lms in (_body(), stand(1)[0]):
            f = side_frame(lms, 1.0, STAND_HIP, LEG, BASE_W)
            self.assertAlmostEqual(f.width, 0.0, places=3)
            self.assertFalse(f.stance)
            self.assertEqual(f.seen, 0)
        self.assertAlmostEqual(stand_width(_body(), 1.0), BASE_W, places=6)

    def test_missing_points(self):
        self.assertEqual(side_frame(None, 1.0, STAND_HIP, LEG, BASE_W), SL_NO_FRAME)
        lms = side_lunge_body(-1)
        lms[27] = None
        self.assertEqual(side_frame(lms, 1.0, STAND_HIP, LEG, BASE_W), SL_NO_FRAME)
        self.assertEqual(side_frame(lms[:20], 1.0, STAND_HIP, LEG, BASE_W), SL_NO_FRAME)
        self.assertEqual(stand_width(None, 1.0), 0.0)
        self.assertFalse(SL_NO_FRAME.stance)

    def test_aspect(self):
        # 640×480 화면: 가로 좌표는 화면 비율만큼 좁게 들어옴 → aspect 를 곱해서 재면 같은 값
        a = 640 / 480
        lms = side_lunge_body(1, width=1.0, depth=0.2, bend=110.0)
        for lm in lms:
            lm.x = 0.5 + (lm.x - 0.5) / a
        f0 = side_frame(side_lunge_body(1, width=1.0, depth=0.2, bend=110.0), 1.0, STAND_HIP, LEG, BASE_W)
        f1 = side_frame(lms, a, STAND_HIP, LEG, BASE_W)
        for k in ('width', 'bent', 'straight', 'depth'):
            self.assertAlmostEqual(getattr(f0, k), getattr(f1, k), delta=1e-3, msg=k)   # 180° 근처 acos 는 소수점 끝이 흔들림
        self.assertEqual(f1.seen, 1)


class SideLungeTest(unittest.TestCase):
    def test_standing(self):
        self.assertEqual(play(stand(60)), [])

    def test_left(self):
        self.assertEqual(play(rep(-1)), [-1])

    def test_right(self):
        self.assertEqual(play(rep(1)), [1])

    def test_alternate(self):
        self.assertEqual(play(rep(-1) + rep(1) + rep(-1)), [-1, 1, -1])

    def test_hold_counts_once(self):
        self.assertEqual(play(rep(1, hold=60)), [1])

    def test_must_rise(self):
        # 왼쪽으로 앉은 채 오른쪽 무릎으로 옮겨 앉기 (일어나지 않음) → 안 셈, 일어난 뒤 오른쪽은 셈
        down_l = rep(-1)[:4 + 8 + 8 + 6]
        shift = [side_lunge_body(1, 1.0, 0.2, 110.0)] * 12
        self.assertEqual(play(down_l + shift), [-1])
        self.assertEqual(play(down_l + shift + stand(6) + rep(1)), [-1, 1])

    def test_signal_at_bottom(self):
        # 신호는 바닥에서 바로 (일어나기 시작하기 전) — 레이저 경고가 1.5초뿐
        frames = rep(-1, hold=10)
        rise_start = 4 + 8 + 8 + 10
        idx = events_at(frames)
        self.assertEqual(len(idx), 1)
        self.assertLess(idx[0], rise_start)
        self.assertLessEqual(idx[0], 4 + 8 + 8 + S.SL_HOLD)

    def test_one_frame_glitch(self):
        self.assertEqual(play(stand(10) + [side_lunge_body(-1)] + stand(10)), [])

    def test_edges(self):
        def held(**kw):
            return stand(4) + [side_lunge_body(-1, **kw)] * 6 + stand(6)
        self.assertEqual(play(held(width=BASE_W + S.SL_WIDE + 0.02)), [-1])
        self.assertEqual(play(held(width=BASE_W + S.SL_WIDE - 0.05)), [])
        self.assertEqual(play(held(bend=S.SL_BENT - 3)), [-1])
        self.assertEqual(play(held(bend=S.SL_BENT + 5)), [])
        self.assertEqual(play(held(depth=S.SL_DOWN + 0.02)), [-1])
        self.assertEqual(play(held(depth=S.SL_DOWN - 0.03)), [])

    def test_label_swap_uses_screen_side(self):
        self.assertEqual(play(rep(-1, swap=True)), [-1])
        self.assertEqual(play(rep(1, swap=True)), [1])

    def test_scale_invariant(self):
        for s in (0.6, 1.4):
            self.assertEqual(play(rep(-1, depth=0.25, scale=s) + rep(1, depth=0.25, scale=s)), [-1, 1], s)
            f = side_frame(side_lunge_body(1, 1.0, 0.25, 110.0, scale=s), 1.0, STAND_HIP, LEG, BASE_W)
            self.assertAlmostEqual(f.width, 0.75, places=3)
            self.assertAlmostEqual(f.bent, 110.0, delta=1.0)
        self.assertEqual(play(stand(40, scale=1.4)), [])                      # 가까이 서기만
        self.assertEqual(play([side_lunge_body(-1, 1.0, 0.0, 180.0, scale=1.4)] * 30), [])   # 가까이서 넓게 서기


class MixTest(unittest.TestCase):
    """다른 동작이 사이드 런지로 잡히지 않고, 사이드 런지가 다른 동작으로 잡히지 않음."""

    def test_not_wide_stand(self):
        self.assertEqual(play([side_lunge_body(-1, 1.2, 0.0, 180.0)] * 30), [])
        self.assertEqual(play([side_lunge_body(1, 1.2, 0.15, 178.0)] * 30), [])

    def test_not_wide_squat(self):
        seq = [wide_squat_body(d / 10) for d in range(1, 5)] + [wide_squat_body(0.35)] * 20
        self.assertEqual(play(seq), [])
        f = side_frame(wide_squat_body(0.35), 1.0, STAND_HIP, LEG, BASE_W)
        self.assertLess(abs(f.straight - f.bent), 10.0)
        self.assertFalse(f.stance)

    def test_not_squat(self):
        self.assertEqual(play([squat_body(d / 10) for d in range(1, 9)] + [squat_body(0.8)] * 20), [])

    def test_not_back_lunge(self):
        for side in (-1, 1):
            self.assertEqual(play([lunge_body(side)] * 30), [], side)

    def test_not_crunch(self):
        for side in (-1, 1):
            for cross in (False, True):
                self.assertEqual(play([crunch(side, lift=0.5, dist=0.1, cross=cross)] * 30), [], (side, cross))

    def test_side_lunge_not_back_lunge(self):
        lw, sb = LungeWatch(), StandBase(STAND_HIP)
        evs = [lunge_step(lw, sb, i / FPS, lms, None, True, LEG, 0.0, 0.0) for i, lms in enumerate(rep(-1) + rep(1))]
        self.assertNotIn('rep', evs)

    def test_side_lunge_not_crunch(self):
        cw = CrunchWatch()
        evs = [crunch_step(cw, i / FPS, lms, 1.0)[0] for i, lms in enumerate(rep(-1) + rep(1))]
        self.assertEqual([e for e in evs if e], [])


class SquatBlockTest(unittest.TestCase):
    def test_side_lunge_blocks_squat(self):
        frames = rep(-1, depth=0.32) + rep(1, depth=0.32)
        self.assertEqual(squat_events(frames), [])
        self.assertIn('down', squat_events(frames, use_block=False))      # 막지 않으면 스쿼트로 잡힘 = 테스트가 의미 있음

    def test_slow_side_lunge_no_squat(self):
        # 무릎이 늦게 굽음: 150° 로 깊이 0.2 까지 (아직 사이드 런지 자세 아님) → 110° · 깊이 0.32 → 일어남
        out = [side_lunge_body(1, lerp(0.25, 1.0, (i + 1) / 8), 0.0, 180.0) for i in range(8)]
        a = [side_lunge_body(1, 1.0, lerp(0.0, 0.2, (i + 1) / 8), lerp(180.0, 150.0, (i + 1) / 8)) for i in range(8)]
        b = [side_lunge_body(1, 1.0, lerp(0.2, 0.32, (i + 1) / 8), lerp(150.0, 110.0, (i + 1) / 8)) for i in range(8)]
        hold = [side_lunge_body(1, 1.0, 0.32, 110.0)] * 6
        frames = stand(4) + out + a + b + hold + list(reversed(b)) + list(reversed(a)) + list(reversed(out)) + stand(6)
        self.assertEqual(squat_events(frames), [])
        self.assertEqual(play(frames), [1])

    def test_wide_step_before_bend_blocks(self):
        # 12/10 스쿼트 선 0.29 -> 0.22: 두 발을 넓게 벌리고 한쪽 다리가 곧으면, 무릎을 아직 덜 굽혀도 (150°) 스쿼트 · 점프 · 숙이기를 새로 안 셈
        f = side_frame(side_lunge_body(1, 1.0, 0.2, 150.0), 1.0, STAND_HIP, LEG, BASE_W)
        self.assertFalse(f.stance)                                         # 사이드 런지 자세 (무릎 < 140°) 는 아직 아님
        self.assertTrue(SideLungeWatch().busy(f))
        # 두 무릎을 같이 굽히는 와이드 스쿼트, 그냥 서 있기는 안 막음
        self.assertFalse(SideLungeWatch().busy(side_frame(wide_squat_body(0.2), 1.0, STAND_HIP, LEG, BASE_W)))
        self.assertFalse(SideLungeWatch().busy(side_frame(stand(1)[0], 1.0, STAND_HIP, LEG, BASE_W)))
        # 정면에서 무릎이 덜 굽어 보이는 스쿼트를 발을 넓혀서 해도 (두 무릎이 같으면) 안 막음 — test_poselog 의 가짜 스쿼트와 같은 모양
        for d in (0.12, 0.2, 0.28):
            f = side_frame(squat_body(d), 1.0, STAND_HIP, LEG, BASE_W)._replace(width=0.6)   # 넓게 선 것처럼
            self.assertGreater(f.straight, 155.0)
            self.assertLess(abs(f.straight - f.bent), 1.0)
            self.assertFalse(SideLungeWatch().busy(f), d)

    def test_wide_squat_still_squats(self):
        down = [wide_squat_body(0.35 * (i + 1) / 8) for i in range(8)]
        frames = [wide_squat_body(0.0)] * 4 + down + [wide_squat_body(0.35)] * 6 + list(reversed(down)) + [wide_squat_body(0.0)] * 6
        self.assertEqual(squat_events(frames), ['down', 'up'])
        self.assertEqual(play(frames), [])


class WatchTest(unittest.TestCase):
    def test_busy(self):
        sw = SideLungeWatch()
        st = side_frame(stand(1)[0], 1.0, STAND_HIP, LEG, BASE_W)
        self.assertFalse(sw.busy(st))
        f = side_frame(side_lunge_body(-1, 1.0, 0.05, 120.0), 1.0, STAND_HIP, LEG, BASE_W)   # 자세는 맞고 아직 얕음
        self.assertTrue(f.stance)
        self.assertTrue(sw.busy(f))
        for i in range(4):
            side_lunge_step(sw, i / FPS, side_lunge_body(-1), 1.0, STAND_HIP, LEG, BASE_W)
        self.assertEqual(sw.state, 'done')
        half = side_frame(side_lunge_body(-1, 0.4, 0.08, 170.0), 1.0, STAND_HIP, LEG, BASE_W)  # 일어나는 중 (자세 풀림)
        self.assertFalse(half.stance)
        self.assertTrue(sw.busy(half))                     # 1회 뒤 일어설 때까지
        side_lunge_step(sw, 1.0, stand(1)[0], 1.0, STAND_HIP, LEG, BASE_W)
        self.assertFalse(sw.busy(st))

    def test_counts_and_reset(self):
        sw = SideLungeWatch()
        play(rep(-1) + rep(1) + rep(1), sw)
        self.assertEqual((sw.reps, sw.left, sw.right, sw.last_side), (3, 1, 2, 1))
        side_lunge_step(sw, 10.0, side_lunge_body(-1), 1.0, STAND_HIP, LEG, BASE_W)   # 1프레임 (아직 안 셈)
        sw.reset()
        self.assertEqual((sw.state, sw.cand, sw.frames, sw.reps), ('ready', 0, 0, 3))
        ev, _ = side_lunge_step(sw, 10.05, side_lunge_body(-1), 1.0, STAND_HIP, LEG, BASE_W)
        self.assertEqual(ev, 0)

    def test_python311_syntax(self):
        for p in (os.path.join(os.path.dirname(HERE), 'jellygym', 'sidelunge.py'), os.path.abspath(__file__),
                  os.path.join(HERE, 'posegen.py')):
            with open(p, encoding='utf-8') as f:
                ast.parse(f.read(), feature_version=(3, 11))


if __name__ == '__main__':
    unittest.main()
