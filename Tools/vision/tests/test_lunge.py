"""jellygym/lunge.py 단위 테스트 (Tools/vision 에서: python -m unittest discover -s tests -t .)"""
import ast
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

from jellygym.lunge import LungeFrame, LungeWatch, StandBase, lunge_frame, lunge_step, staggered, stance_seen  # noqa: E402
from posegen import pose, run, ramp, stand, lunge  # noqa: E402

B, LEG = 0.5, 0.4


class FrameTest(unittest.TestCase):
    def test_frame_standing(self):
        f = lunge_frame(*pose(0.0), B, LEG)
        self.assertTrue(abs(f.depth) < 1e-6 and f.stag2d < 1e-6 and f.stagz < 1e-6)

    def test_frame_left_back(self):
        f = lunge_frame(*pose(0.30, 0.25, -1, 0.5), B, LEG)
        self.assertAlmostEqual(f.depth, 0.30, places=6)
        self.assertAlmostEqual(f.stag2d, 0.25, places=6)
        self.assertAlmostEqual(f.stagz, 0.5, places=6)
        self.assertEqual((f.side2d, f.sidez), (-1, -1))

    def test_frame_right_back(self):
        f = lunge_frame(*pose(0.30, 0.25, +1, 0.5), B, LEG)
        self.assertEqual((f.side2d, f.sidez), (1, 1))

    def test_side_from_screen_not_label(self):
        # 27 · 28 의 화면 자리를 바꿔도 (거울 화면에서는 MediaPipe 좌우 이름을 믿지 않음) 화면 왼쪽 발이 뒤면 -1
        lms, wlms = pose(0.30, 0.25, -1, 0.5, swap=True)
        f = lunge_frame(lms, wlms, B, LEG)
        self.assertEqual((f.side2d, f.sidez), (-1, -1))
        lms, wlms = pose(0.30, 0.25, +1, 0.5, swap=True)      # 이번엔 27 번이 화면 오른쪽 뒤 발
        f = lunge_frame(lms, wlms, B, LEG)
        self.assertEqual((f.side2d, f.sidez), (1, 1))

    def test_frame_without_world(self):
        lms, _ = pose(0.3, 0.25, -1, 0.5)
        f = lunge_frame(lms, None, B, LEG)
        self.assertEqual((f.stagz, f.sidez), (0.0, 0))

    def test_staggered_uses_standing_baseline(self):
        # 비스듬히 서 있기 (서 있을 때 벌어짐 0.08)
        self.assertEqual(staggered(LungeFrame(0.0, 0.12, 0.0, -1, 0), 0.08, 0.0), (False, 0))
        self.assertEqual(staggered(LungeFrame(0.3, 0.20, 0.0, -1, 0), 0.08, 0.0), (True, -1))

    def test_staggered_z_only(self):
        self.assertEqual(staggered(LungeFrame(0.3, 0.02, 0.30, 0, 1), 0.0, 0.0), (True, 1))


def _seen(vis, stag2d=0.25, stagz=0.5):
    """런지 바닥 (깊이 0.30), 뒤 발 = 화면 왼쪽: 발목 27 · 무릎 25 가 뒤, 발목 28 · 무릎 26 이 앞 (posegen)."""
    lms, wlms = pose(0.30, stag2d, -1, stagz, vis=vis)
    return stance_seen(lms, wlms, LEG, 0.0, 0.0)


class StanceSeenTest(unittest.TestCase):
    """뒤로 런지에서 뒤 발목이 앞다리에 가려져도 '몸이 보인다'로 칠지 (11/25 사용자 기록: 뒤 발목 신뢰도 0.12 ~ 0.31)."""

    def test_back_ankle_hidden_is_seen(self):
        self.assertTrue(_seen({27: 0.15}))

    def test_front_ankle_hidden_not_seen(self):
        self.assertFalse(_seen({28: 0.15}))

    def test_both_ankles_hidden_not_seen(self):
        self.assertFalse(_seen({27: 0.15, 28: 0.2}))

    def test_feet_together_not_seen(self):
        # 두 발이 나란한데 발목 하나가 안 보임 = 화면 밖 (너무 가까움) → 지금처럼 '몸 전체가 보이게' 알림
        self.assertFalse(_seen({27: 0.15}, stag2d=0.0, stagz=0.0))

    def test_dim_back_knee(self):
        self.assertTrue(_seen({27: 0.15, 25: 0.35}))
        self.assertFalse(_seen({27: 0.15, 25: 0.2}))

    def test_upper_body_needed(self):
        self.assertFalse(_seen({27: 0.15, 0: 0.3}))     # 코
        self.assertFalse(_seen({27: 0.15, 12: 0.4}))    # 어깨
        self.assertFalse(_seen({27: 0.15, 23: 0.4}))    # 엉덩이

    def test_back_foot_straight_behind(self):
        # 11/25 기록 100.98 ~ 101.72 s: 뒤 발을 앞 발 바로 뒤로 빼면 두 발목이 엉덩이 가운데의 같은 쪽 (화면 왼쪽)
        lms, wlms = pose(0.30, 0.25, -1, 0.5, vis={27: 0.15})
        lms[28].x = 0.48                        # 앞 발목도 엉덩이 가운데 (0.5) 의 왼쪽
        self.assertTrue(stance_seen(lms, wlms, LEG, 0.0, 0.0))

    def test_z_stagger_alone(self):
        # 화면 높이는 같아도 3D 로 뒤 발이 멀면 런지 자세
        self.assertTrue(_seen({27: 0.15}, stag2d=0.0, stagz=0.5))


class StandBaseTest(unittest.TestCase):
    """런지 깊이의 기준 = 지금 서 있는 엉덩이 높이 (11/25 기록: 캘리브레이션 뒤 카메라 쪽으로 가까이 서서 서 있어도 깊이 -0.35)."""

    def test_follows_player_who_moved(self):
        sb = StandBase(0.5)
        for _ in range(60):                     # 3초 (20 fps)
            sb.update(0.36)
        self.assertLess(abs(sb.hip - 0.36), 0.01)

    def test_dip_barely_moves_it(self):
        sb = StandBase(0.5)
        for _ in range(20):                     # 1초 동안 깊이 0.3 (다리 0.4) 만큼 내려가 있음
            sb.update(0.62)
        self.assertLess(sb.hip - 0.5, 0.025)

    def test_follows_down_in_the_end(self):
        sb = StandBase(0.5)
        for _ in range(220):                    # 11초 동안 더 낮게 서 있음 (카메라 쪽으로 옮겨 섬)
            sb.update(0.6)
        self.assertLess(abs(sb.hip - 0.6), 0.02)


def _feed(lw, sb, frames, good=True, t0=0.0, fps=20):
    """frames = [(lms, wlms), ...] 를 lunge_step 에 넣고 결과 목록 (캘리브레이션: 다리 0.4, 서 있을 때 벌어짐 0)."""
    return [lunge_step(lw, sb, t0 + i / fps, lms, wlms, good, LEG, 0.0, 0.0) for i, (lms, wlms) in enumerate(frames)]


def _lunge_poses(base_hip, depth=0.30, back=-1, up=10, hold=5, down=10, vis=None):
    seq = [d for d, *_ in lunge(back, depth, up, hold, down)]
    return [pose(d, 0.25, back, 0.5, base_hip=base_hip, vis=vis) for d in seq]


class LungeStepTest(unittest.TestCase):
    def test_counts_after_player_moved_closer(self):
        # 캘리브레이션 엉덩이 0.5, 지금 서 있는 엉덩이 0.36 → 런지 깊이 0.30 = 캘리브레이션 기준으론 -0.05 (안 셈)
        lw, sb = LungeWatch(), StandBase(0.5)
        frames = [pose(0.0, base_hip=0.36)] * 60 + _lunge_poses(0.36) + [pose(0.0, base_hip=0.36)] * 10
        out = _feed(lw, sb, frames)
        self.assertEqual(out.count('rep'), 1)
        self.assertEqual(lw.last_side, -1)

    def test_baseline_holds_during_lunge(self):
        lw, sb = LungeWatch(), StandBase(0.5)
        _feed(lw, sb, [pose(0.0)] * 20 + _lunge_poses(0.5, hold=40))
        self.assertLess(abs(sb.hip - 0.5), 0.005)       # 벌어진 동안은 안 따라감

    def test_split_stance_keeps_baseline(self):
        # 두 발을 앞뒤로 벌린 채 조금 낮게 서 있어도 (스플릿 스쿼트 위쪽, 깊이 0.10 < LUNGE_START) 기준은 그대로
        lw, sb = LungeWatch(), StandBase(0.5)
        _feed(lw, sb, [pose(0.0)] * 20 + [pose(0.10, 0.25, -1, 0.5)] * 200)
        self.assertLess(abs(sb.hip - 0.5), 0.005)

    def test_baseline_needs_full_body(self):
        lw, sb = LungeWatch(), StandBase(0.5)
        _feed(lw, sb, [pose(0.0, base_hip=0.36)] * 60, good=False)
        self.assertEqual(sb.hip, 0.5)

    def test_stale_baseline_unsticks(self):
        # 11/25 기록 119.5 ~ 147 s: 기준 0.385 인데 0.475 에 두 발을 모으고 서 있음 + 벌어짐 1프레임 → descend.
        # 서 있어도 깊이 0.225 (> LUNGE_UP) 라 descend 에서 못 나오고, 기준도 안 따라가서 그 뒤 런지를 못 셈
        lw, sb = LungeWatch(), StandBase(0.385)
        frames = ([pose(0.0, 0.25, -1, 0.5, base_hip=0.475)] + [pose(0.0, base_hip=0.475)] * 100
                  + _lunge_poses(0.475) + [pose(0.0, base_hip=0.475)] * 10)
        out = _feed(lw, sb, frames)
        self.assertEqual(out.count('rep'), 1)

    def test_lunge_after_squats_counts(self):
        lw, sb = LungeWatch(), StandBase(0.5)
        squat = [pose(d) for d in [0.05 * i for i in range(1, 11)] + [0.5] * 10 + [0.5 - 0.05 * i for i in range(1, 11)]]
        frames = ([pose(0.0)] * 10 + squat) * 10 + [pose(0.0)] * 10 + _lunge_poses(0.5) + [pose(0.0)] * 10
        out = _feed(lw, sb, frames)
        self.assertEqual(out.count('rep'), 1)            # 스쿼트 10번은 런지 아님, 그 뒤 런지 1번은 셈


class WatchTest(unittest.TestCase):
    def test_reverse_lunge_left(self):
        w = LungeWatch()
        out = run(w, stand(10) + lunge(-1) + stand(5))
        self.assertEqual(out.count('rep'), 1)
        self.assertEqual((w.left, w.right, w.last_side), (1, 0, -1))

    def test_reverse_lunge_right(self):
        w = LungeWatch()
        out = run(w, stand(10) + lunge(+1) + stand(5))
        self.assertEqual(out.count('rep'), 1)
        self.assertEqual((w.left, w.right, w.last_side), (0, 1, 1))

    def test_squat_not_counted(self):
        w = LungeWatch()
        out = run(w, stand(10) + ramp(0.0, 0.35, 10, False, 0) + stand(5, 0.35) + ramp(0.35, 0.0, 10, False, 0) + stand(5))
        self.assertNotIn('rep', out)
        self.assertNotIn('fail', out)
        self.assertEqual(w.reps, 0)

    def test_shallow_lunge_fails(self):
        w = LungeWatch()
        out = run(w, stand(10) + lunge(-1, depth=0.18) + stand(5))
        self.assertEqual(out.count('fail'), 1)
        self.assertEqual((w.reps, w.fails), (0, 1))

    def test_single_stagger_blip_no_fail(self):
        # 얕은 스쿼트 시작에 벌어짐이 한 프레임만 보임 → 주황 알림 없음 (벌어짐이 LUNGE_HOLD 프레임은 보여야 '얕은 런지')
        w = LungeWatch()
        out = run(w, stand(10) + [(0.16, True, -1)] + stand(3, 0.18) + ramp(0.18, 0.0, 5, False, 0) + stand(5))
        self.assertNotIn('fail', out)
        self.assertEqual(w.fails, 0)

    def test_split_stance_top_no_fail(self):
        w = LungeWatch()
        out = run(w, stand(10, 0.08, True, -1) + stand(10, 0.05))
        self.assertEqual(out, [None] * len(out))

    def test_split_squat_counts(self):
        w = LungeWatch()
        seq = stand(5, 0.08, True, -1)
        for _ in range(3):
            seq += ramp(0.08, 0.28, 8, True, -1) + stand(3, 0.28, True, -1) + ramp(0.28, 0.08, 8, True, -1)
        out = run(w, seq)
        self.assertEqual(out.count('rep'), 3)

    def test_bottom_jitter_counts_once(self):
        w = LungeWatch()
        seq = stand(10) + ramp(0.0, 0.25, 6, True, -1) + stand(2, 0.25, True, -1)
        seq += [(0.11, True, -1)] + stand(3, 0.25, True, -1) + [(0.05, False, 0)] + stand(10)
        out = run(w, seq)
        self.assertEqual(out.count('rep'), 1)

    def test_quick_alternating_both_count(self):
        w = LungeWatch()
        seq = stand(5) + lunge(-1, up=5, hold=3, down=5) + stand(3) + lunge(+1, up=5, hold=3, down=5) + stand(5)
        out = run(w, seq)
        reps = [i for i, r in enumerate(out) if r == 'rep']
        self.assertEqual(len(reps), 2)
        self.assertGreaterEqual((reps[1] - reps[0]) / 20.0, 0.8)
        self.assertEqual((w.left, w.right), (1, 1))

    def test_side_majority(self):
        w = LungeWatch()
        seq = stand(5) + [(0.20, True, -1), (0.25, True, -1), (0.27, True, -1), (0.28, True, -1), (0.28, True, 1), (0.05, False, 0)]
        out = run(w, seq)
        self.assertEqual(out.count('rep'), 1)
        self.assertEqual(w.last_side, -1)

    def test_reset_drops_rep(self):
        w = LungeWatch()
        run(w, stand(5) + ramp(0.0, 0.30, 8, True, 1) + stand(4, 0.30, True, 1))
        self.assertEqual(w.state, 'down')
        w.reset()
        out = run(w, stand(5), t0=10.0)
        self.assertNotIn('rep', out)
        self.assertEqual((w.reps, w.state), (0, 'stand'))

    def test_python311_syntax(self):
        path = os.path.join(os.path.dirname(HERE), 'jellygym', 'lunge.py')
        with open(path, encoding='utf-8') as f:
            ast.parse(f.read(), feature_version=(3, 11))


if __name__ == '__main__':
    unittest.main()
