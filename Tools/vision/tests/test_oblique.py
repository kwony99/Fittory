"""jellygym/oblique.py 단위 테스트 — 서서 하는 오블리크 크런치 (Tools/vision 에서: python -m unittest discover -s tests)"""
import ast
import math
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

from jellygym import oblique as O  # noqa: E402
from jellygym.oblique import CrunchWatch, crunch_frame, crunch_step, CrossWatch, cross_step  # noqa: E402
from jellygym.poselog import read_log, row_landmarks  # noqa: E402
from posegen import crunch, squat_body, lunge_body, lean_stretch  # noqa: E402

FPS = 20


def play(frames, cw=None, aspect=1.0):
    """자세 목록을 20 fps 로 crunch_step 에 넣고 0 이 아닌 결과만 돌려준다."""
    cw = cw or CrunchWatch()
    out = []
    for i, lms in enumerate(frames):
        ev, _ = crunch_step(cw, i / FPS, lms, aspect)
        if ev:
            out.append(ev)
    return out


def rep(side, n_up=6, hold=6, n_down=6, stand=10, **kw):
    """서 있기 → 무릎을 들며 팔꿈치를 내림 (n_up 프레임) → 유지 → 내림 → 서 있기."""
    up = [crunch(side, lift=0.5 * (i + 1) / n_up, dist=0.6 - 0.45 * (i + 1) / n_up, **kw) for i in range(n_up)]
    down = list(reversed(up))
    return [crunch(0)] * 4 + up + [crunch(side, lift=0.5, dist=0.15, **kw)] * hold + down + [crunch(0)] * stand


def play_x(frames, xw=None, aspect=1.0):
    """runner_pose.py 처럼 crunch_step 으로 잰 값을 cross_step 에 넣고 0 이 아닌 크로스 크런치 결과만 돌려준다."""
    cw, xw = CrunchWatch(), xw or CrossWatch()
    out = []
    for i, lms in enumerate(frames):
        _, f = crunch_step(cw, i / FPS, lms, aspect)
        ev = cross_step(xw, i / FPS, f)
        if ev:
            out.append(ev)
    return out


def rep_x(side, **kw):
    """크로스 크런치 1회 (무릎을 들며 반대쪽 팔꿈치를 대각선으로)."""
    return rep(side, cross=True, **kw)


class FrameTest(unittest.TestCase):
    def test_frame_values(self):
        f = crunch_frame(crunch(-1, lift=0.5, dist=0.15))
        self.assertEqual(f.side, -1)
        self.assertAlmostEqual(f.lift, 0.5, places=6)
        self.assertAlmostEqual(f.dist, 0.15, places=6)
        self.assertEqual(f.seen, -1)

    def test_standing_frame(self):
        f = crunch_frame(crunch(0))
        self.assertLess(f.lift, 1e-6)
        self.assertEqual(f.seen, 0)

    def test_missing_points(self):
        self.assertEqual(crunch_frame(None).seen, 0)
        lms = crunch(-1, lift=0.5, dist=0.15)
        lms[13] = None                                     # 옛 기록: 팔꿈치 칸이 없음
        f = crunch_frame(lms)
        self.assertEqual(f.seen, 0)
        self.assertTrue(math.isinf(f.dist))

    def test_aspect(self):
        # 640×480 화면: 가로 거리는 aspect 를 곱해서 잼 (팔꿈치가 무릎 바로 위면 결과가 같음)
        self.assertEqual(crunch_frame(crunch(1, lift=0.5, dist=0.15), 640 / 480).seen, 1)


class CrunchTest(unittest.TestCase):
    def test_standing_no_crunch(self):
        self.assertEqual(play([crunch(0)] * 60), [])

    def test_left_crunch(self):
        self.assertEqual(play(rep(-1)), [-1])

    def test_right_crunch(self):
        self.assertEqual(play(rep(1)), [1])

    def test_knee_only_not_crunch(self):
        # 무릎만 높이 들고 팔꿈치는 머리 옆 그대로 → 안 셈
        self.assertEqual(play([crunch(0)] * 4 + [crunch(-1, lift=0.6, dist=None)] * 30 + [crunch(0)] * 10), [])

    def test_elbow_down_knee_low_not_crunch(self):
        # 팔꿈치는 무릎 가까이 왔지만 무릎을 조금만 들었음 (lift 0.1 < 0.30)
        self.assertEqual(play([crunch(0)] * 4 + [crunch(1, lift=0.1, dist=0.1)] * 30 + [crunch(0)] * 10), [])

    def test_threshold_edges(self):
        just = [crunch(0)] * 4 + [crunch(-1, lift=O.CR_LIFT_ON + 0.02, dist=O.CR_DIST_ON - 0.02)] * 5
        self.assertEqual(play(just), [-1])
        far = [crunch(0)] * 4 + [crunch(-1, lift=O.CR_LIFT_ON + 0.2, dist=O.CR_DIST_ON + 0.05)] * 20
        self.assertEqual(play(far), [])

    def test_hold_counts_once(self):
        self.assertEqual(play(rep(-1, hold=60)), [-1])

    def test_alternate(self):
        self.assertEqual(play(rep(-1) + rep(1) + rep(-1)), [-1, 1, -1])

    def test_must_lower_knee(self):
        # 무릎을 든 채 팔꿈치만 올렸다 내렸다 → 무릎을 내리기 전까지 다시 안 셈
        seq = [crunch(0)] * 4 + [crunch(-1, lift=0.5, dist=0.15)] * 5 + [crunch(-1, lift=0.5, dist=0.8)] * 5 \
            + [crunch(-1, lift=0.5, dist=0.15)] * 5 + [crunch(0)] * 5 + [crunch(-1, lift=0.5, dist=0.15)] * 5
        self.assertEqual(play(seq), [-1, -1])

    def test_squat_not_crunch(self):
        seq = [crunch(0)] * 4 + [squat_body(d / 10) for d in range(1, 9)] + [squat_body(0.8)] * 20 + [crunch(0)] * 10
        self.assertEqual(play(seq), [])
        self.assertEqual(play([squat_body(0.5, arms='head')] * 20), [])   # 손 머리 뒤 스쿼트 (점프 스쿼트 준비)도

    def test_lunge_arms_down_not_crunch(self):
        for side in (-1, 1):
            for arms in ('down', 'waist'):
                self.assertEqual(play([crunch(0)] * 4 + [lunge_body(side, arms)] * 30 + [crunch(0)] * 10), [],
                                 (side, arms))

    def test_label_swap_uses_screen_side(self):
        # 거울 화면에서 MediaPipe 좌우 번호가 바뀌어도 화면에서 든 쪽으로
        self.assertEqual(play(rep(-1, swap=True)), [-1])
        self.assertEqual(play(rep(1, swap=True)), [1])

    def test_cross_body_not_counted(self):
        # 대각선 (반대쪽 팔꿈치를 무릎으로) 은 같은 쪽 동작이 아님
        self.assertEqual(play([crunch(0)] * 4 + [crunch(-1, lift=0.5, dist=0.1, cross=True)] * 20 + [crunch(0)] * 5), [])

    def test_elbow_hidden_not_counted(self):
        self.assertEqual(play(rep(1, elbow_vis=0.1)), [])
        self.assertEqual(play(rep(1, elbow_vis=0.4)), [1])          # 조금 흐려도 (≥ 0.3) 셈

    def test_one_frame_glitch_ignored(self):
        self.assertEqual(play([crunch(0)] * 10 + [crunch(-1, lift=0.5, dist=0.15)] + [crunch(0)] * 10), [])

    def test_old_lean_stretch_not_counted(self):
        for side in (-1, 1):
            self.assertEqual(play([crunch(0)] * 4 + [lean_stretch(side)] * 30 + [crunch(0)] * 10), [])

    def test_scale_invariant(self):
        for s in (0.6, 1.4):
            self.assertEqual(play(rep(-1, scale=s) + rep(1, scale=s)), [-1, 1], s)
        # 기준값 가까이에서도 몸 크기와 상관없이 같게 (멀리 0.5 = 작은 몸, 가까이 1.6 = 큰 몸)
        for s in (0.5, 1.0, 1.6):
            seq = [crunch(0, scale=s)] * 4 + [crunch(-1, lift=0.4, dist=0.25, scale=s)] * 5 + [crunch(0, scale=s)] * 4
            self.assertEqual(play(seq), [-1], s)
            f = crunch_frame(crunch(1, lift=0.4, dist=0.25, scale=s))
            self.assertAlmostEqual(f.lift, 0.4, places=6)
            self.assertAlmostEqual(f.dist, 0.25, places=6)

    def test_busy_while_knee_up(self):
        cw = CrunchWatch()
        self.assertFalse(cw.busy(0.0))
        self.assertTrue(cw.busy(O.CR_LIFT_OFF + 0.05))              # 무릎을 들기 시작 → 점프 · 숙이기 판정을 막음
        for i in range(5):
            crunch_step(cw, i / FPS, crunch(1, lift=0.5, dist=0.15), 1.0)
        self.assertEqual(cw.state, 'done')
        self.assertTrue(cw.busy(0.0))                              # 1회 뒤 무릎을 내릴 때까지
        crunch_step(cw, 1.0, crunch(0), 1.0)
        self.assertFalse(cw.busy(0.0))

    def test_counts_and_reset(self):
        cw = CrunchWatch()
        play(rep(-1) + rep(1) + rep(1), cw)
        self.assertEqual((cw.reps, cw.left, cw.right, cw.last_side), (3, 1, 2, 1))
        crunch_step(cw, 10.0, crunch(-1, lift=0.5, dist=0.15), 1.0)   # 1프레임 (아직 안 셈)
        cw.reset()                                                 # 추적 끊김 · 다시 맞추기 → 진행 중인 것만 버림
        self.assertEqual((cw.state, cw.cand, cw.frames, cw.reps), ('ready', 0, 0, 3))
        ev, _ = crunch_step(cw, 10.05, crunch(-1, lift=0.5, dist=0.15), 1.0)
        self.assertEqual(ev, 0)                                    # 이어서 세지 않고 처음부터

    def test_python311_syntax(self):
        for p in (os.path.join(os.path.dirname(HERE), 'jellygym', 'oblique.py'), os.path.abspath(__file__),
                  os.path.join(HERE, 'posegen.py')):
            with open(p, encoding='utf-8') as f:
                ast.parse(f.read(), feature_version=(3, 11))


class CrossTest(unittest.TestCase):
    """크로스 크런치 (12/07): 무릎을 들며 반대쪽 팔꿈치가 무릎 가까이 → /jelly/crosscrunch, 쪽 = 든 무릎의 화면 쪽."""

    def test_cross_frame_values(self):
        f = crunch_frame(crunch(-1, lift=0.5, dist=0.15, cross=True))
        self.assertEqual(f.side, -1)
        self.assertAlmostEqual(f.cross, 0.15, places=6)
        self.assertEqual(f.xseen, -1)
        self.assertEqual(f.seen, 0)
        g = crunch_frame(crunch(1, lift=0.5, dist=0.15))              # 오블리크는 xseen 0
        self.assertEqual((g.seen, g.xseen), (1, 0))
        self.assertTrue(math.isinf(O.NO_FRAME.cross))
        self.assertEqual(O.NO_FRAME.xseen, 0)

    def test_left_cross(self):
        self.assertEqual(play_x(rep_x(-1)), [-1])

    def test_right_cross(self):
        self.assertEqual(play_x(rep_x(1)), [1])

    def test_cross_alternate(self):
        self.assertEqual(play_x(rep_x(-1) + rep_x(1) + rep_x(-1)), [-1, 1, -1])

    def test_cross_hold_once(self):
        self.assertEqual(play_x(rep_x(1, hold=60)), [1])

    def test_cross_must_lower_knee(self):
        seq = [crunch(0)] * 4 + [crunch(-1, lift=0.5, dist=0.15, cross=True)] * 5 \
            + [crunch(-1, lift=0.5, dist=0.8, cross=True)] * 5 + [crunch(-1, lift=0.5, dist=0.15, cross=True)] * 5 \
            + [crunch(0)] * 5 + [crunch(-1, lift=0.5, dist=0.15, cross=True)] * 5
        self.assertEqual(play_x(seq), [-1, -1])

    def test_cross_one_frame_glitch(self):
        self.assertEqual(play_x([crunch(0)] * 10 + [crunch(-1, lift=0.5, dist=0.15, cross=True)] + [crunch(0)] * 10), [])

    def test_cross_edges(self):
        just = [crunch(0)] * 4 + [crunch(1, lift=O.CR_LIFT_ON + 0.02, dist=O.CX_DIST_ON - 0.02, cross=True)] * 5
        self.assertEqual(play_x(just), [1])
        far = [crunch(0)] * 4 + [crunch(1, lift=O.CR_LIFT_ON + 0.2, dist=O.CX_DIST_ON + 0.05, cross=True)] * 20
        self.assertEqual(play_x(far), [])
        low = [crunch(0)] * 4 + [crunch(1, lift=O.CR_LIFT_ON - 0.05, dist=0.1, cross=True)] * 20
        self.assertEqual(play_x(low), [])

    def test_cross_label_swap(self):
        self.assertEqual(play_x(rep_x(-1, swap=True)), [-1])
        self.assertEqual(play_x(rep_x(1, swap=True)), [1])

    def test_cross_elbow_hidden(self):
        self.assertEqual(play_x(rep_x(1, elbow_vis=0.1)), [])
        self.assertEqual(play_x(rep_x(1, elbow_vis=0.4)), [1])

    def test_oblique_not_cross(self):
        self.assertEqual(play_x(rep(-1) + rep(1)), [])

    def test_closer_elbow_wins(self):
        # 두 팔꿈치가 다 무릎 가까이 → 더 가까운 쪽 하나만 (같으면 오블리크)
        obl = [crunch(0)] * 4 + [crunch(-1, lift=0.5, dist=0.10, dist2=0.20)] * 6 + [crunch(0)] * 4
        self.assertEqual((play(obl), play_x(obl)), ([-1], []))
        crs = [crunch(0)] * 4 + [crunch(-1, lift=0.5, dist=0.10, dist2=0.20, cross=True)] * 6 + [crunch(0)] * 4
        self.assertEqual((play(crs), play_x(crs)), ([], [-1]))
        tie = [crunch(0)] * 4 + [crunch(1, lift=0.5, dist=0.15, dist2=0.15)] * 6 + [crunch(0)] * 4
        self.assertEqual((play(tie), play_x(tie)), ([1], []))
        for d in (0.05, 0.15, 0.25, 0.33):
            for d2 in (0.05, 0.15, 0.25, 0.33):
                for cross in (False, True):
                    f = crunch_frame(crunch(1, lift=0.5, dist=d, dist2=d2, cross=cross))
                    self.assertFalse(f.seen and f.xseen, (d, d2, cross))

    def test_cross_not_squat_lunge_lean(self):
        self.assertEqual(play_x([squat_body(d / 10) for d in range(1, 9)] + [squat_body(0.8)] * 20), [])
        self.assertEqual(play_x([squat_body(0.5, arms='head')] * 20), [])
        for side in (-1, 1):
            self.assertEqual(play_x([crunch(0)] * 4 + [lunge_body(side)] * 30 + [crunch(0)] * 10), [], side)
            self.assertEqual(play_x([crunch(0)] * 4 + [lean_stretch(side)] * 30 + [crunch(0)] * 10), [], side)
        self.assertEqual(play_x([crunch(0)] * 4 + [crunch(-1, lift=0.6, dist=None)] * 30), [])     # 무릎만

    def test_cross_busy(self):
        xw = CrossWatch()
        self.assertFalse(xw.busy(0.0))
        self.assertTrue(xw.busy(O.CR_LIFT_OFF + 0.05))
        cw = CrunchWatch()
        for i in range(5):
            _, f = crunch_step(cw, i / FPS, crunch(1, lift=0.5, dist=0.15, cross=True), 1.0)
            cross_step(xw, i / FPS, f)
        self.assertEqual(xw.state, 'done')
        self.assertTrue(xw.busy(0.0))
        self.assertEqual((xw.reps, xw.right, cw.reps), (1, 1, 0))


def same_elbow_vis(lms, v):
    """든 무릎과 같은 이름 묶음의 팔꿈치 신뢰도를 v 로 (몸을 비틀면 그 팔꿈치가 몸 뒤로 돌아가 가려짐)."""
    a_up = lms[O.SIDE_A[1]].y <= lms[O.SIDE_B[1]].y
    lms[(O.SIDE_A if a_up else O.SIDE_B)[3]].visibility = v
    return lms


def both(frames, aspect=1.0):
    """runner_pose.py 처럼 두 판정을 같이 (한 번 무릎을 드는 동안 먼저 된 하나만, other=). (오블리크, 크로스) 사건."""
    cw, xw, obl, crs = CrunchWatch(), CrossWatch(), [], []
    for i, lms in enumerate(frames):
        ev, f = crunch_step(cw, i / FPS, lms, aspect, other=xw)
        xe = cross_step(xw, i / FPS, f, other=cw)
        if ev:
            obl.append(ev)
        if xe:
            crs.append(xe)
    return obl, crs


def log_events(name):
    """tests/data/<name> (사용자 카메라 기록 pose_log.csv 에서 자른 줄) 을 runner_pose.py 처럼 넣고 (오블리크, 크로스) 사건."""
    rows = read_log(os.path.join(HERE, 'data', name))
    cw, xw, obl, crs = CrunchWatch(), CrossWatch(), [], []
    for r in rows:
        lms, _ = row_landmarks(r)
        if lms is None:
            continue
        t = float(r['t'])
        ev, f = crunch_step(cw, t, lms, 640 / 480, other=xw)
        xe = cross_step(xw, t, f, other=cw)
        if ev:
            obl.append(ev)
        if xe:
            crs.append(xe)
    return obl, crs


class HiddenElbowTest(unittest.TestCase):
    """12/11 사용자: "왼쪽 무릎을 올려서 팔꿈치를 찍을때는 인식하는데 오른쪽 무릎을 올리고 팔꿈치를 찍었을때는 동작 인식이 전혀 안돼" (보스 펀치).
    기록: 오른쪽 크로스 크런치 때 몸을 비틀면 같은 쪽 팔꿈치가 몸 뒤로 돌아가 (신뢰도 0.45 ~ 0.7) 화면에서 든 무릎 가까이 겹쳐 보여
    '더 가까운 팔꿈치' 가 그쪽이 됨 → 오블리크 R 로 셈. 진짜 오블리크는 같은 쪽 팔꿈치가 몸 앞이라 0.94 ~ 0.99."""

    def test_real_right_punch_is_cross(self):
        self.assertEqual(log_events('cross_right_1211.csv'), ([], [1]))

    def test_real_left_punch_is_cross(self):
        self.assertEqual(log_events('cross_left_1211.csv'), ([], [-1]))

    def test_real_right_oblique_stays_oblique(self):
        self.assertEqual(log_events('oblique_right_1211.csv'), ([1], []))

    def test_hidden_same_elbow_counts_cross(self):
        for side in (-1, 1):
            for swap in (False, True):
                pose = [same_elbow_vis(crunch(side, lift=0.5, dist=0.25, dist2=0.08, cross=True, swap=swap), 0.6) for _ in range(6)]
                frames = [crunch(0)] * 4 + pose + [crunch(0)] * 4
                self.assertEqual((play(frames), play_x(frames)), ([], [side]), (side, swap))

    def test_dim_light_oblique_still_oblique(self):
        # 방이 어두워 두 팔꿈치가 다 흐리면 (차이가 작음) 오블리크 그대로
        pose = [crunch(-1, lift=0.5, dist=0.10, dist2=0.6, elbow_vis=0.7) for _ in range(6)]
        for lms in pose:
            lms[O.SIDE_A[3]].visibility = lms[O.SIDE_B[3]].visibility = 0.7
        frames = [crunch(0)] * 4 + pose + [crunch(0)] * 4
        self.assertEqual((play(frames), play_x(frames)), ([-1], []))

    def test_real_right_punch_no_extra_oblique(self):
        # 펀치 뒤 같은 무릎을 든 채로 같은 쪽 팔꿈치가 다시 잡혀 오블리크 R 이 하나 더 나오던 것 (00:25 기록 369.7초)
        self.assertEqual(log_events('cross_right2_1211.csv'), ([], [1]))

    def test_one_motion_per_raise(self):
        # 한 번 무릎을 드는 동안엔 먼저 된 하나만: 크로스 크런치 뒤 오블리크 자세가 돼도 오블리크 안 셈 (반대도)
        x_then_o = [crunch(0)] * 4 + [crunch(1, lift=0.5, dist=0.15, cross=True)] * 4 + [crunch(1, lift=0.5, dist=0.15)] * 4 + [crunch(0)] * 4
        self.assertEqual(both(x_then_o), ([], [1]))
        o_then_x = [crunch(0)] * 4 + [crunch(-1, lift=0.5, dist=0.15)] * 4 + [crunch(-1, lift=0.5, dist=0.15, cross=True)] * 4 + [crunch(0)] * 4
        self.assertEqual(both(o_then_x), ([-1], []))
        # 무릎을 내렸다 다시 들면 다른 동작도 됨
        self.assertEqual(both(x_then_o[:8] + [crunch(0)] * 4 + o_then_x[4:]), ([-1], [1]))

    def test_cross_reach_038(self):
        # 기록에서 오른쪽 펀치의 가장 가까운 거리 0.28 ~ 0.45 (왼쪽 0.13 ~ 0.28) — 0.38 도 펀치
        frames = [crunch(0)] * 4 + [crunch(1, lift=0.5, dist=0.38, cross=True)] * 6 + [crunch(0)] * 4
        self.assertEqual(play_x(frames), [1])


class HiddenElbowReachTest(unittest.TestCase):
    """12/11 새벽 사용자: "왼쪽은 잘 되지만 오른쪽 무릎이 아직이야" (d2cf551 뒤).
    00:51 기록: 오른쪽 펀치 4번 중 1번만 셈. 같은 쪽 팔꿈치는 가려짐으로 잘 걸러졌지만 (오블리크 0),
    반대쪽 팔꿈치 ~ 오른 무릎 거리가 0.42 ~ 0.55 에 머물고 0.40 아래는 한두 프레임뿐 → 2프레임 연속이 안 됨.
    같은 쪽 팔꿈치가 가려진 (= 몸을 비튼) 자세에서는 반대쪽 팔꿈치 거리를 더 너그럽게 본다."""

    def test_real_right_punch_3(self):
        self.assertEqual(log_events('cross_right3_1211.csv'), ([], [1]))

    def test_real_right_punch_4(self):
        self.assertEqual(log_events('cross_right4_1211.csv'), ([], [1]))

    def test_real_right_punch_5(self):
        self.assertEqual(log_events('cross_right5_1211.csv'), ([], [1]))

    def test_hidden_reach_050(self):
        # 같은 쪽 팔꿈치가 가려진 자세: 반대쪽 팔꿈치 0.50 도 펀치
        pose = [same_elbow_vis(crunch(1, lift=0.6, dist=0.50, dist2=0.15, cross=True), 0.55) for _ in range(6)]
        frames = [crunch(0)] * 4 + pose + [crunch(0)] * 4
        self.assertEqual(both(frames), ([], [1]))

    def test_visible_elbow_reach_stays_040(self):
        # 같은 쪽 팔꿈치가 잘 보이면 (가려짐 아님) 예전 거리 그대로: 0.50 은 펀치 아님
        frames = [crunch(0)] * 4 + [crunch(1, lift=0.6, dist=0.50, cross=True)] * 6 + [crunch(0)] * 4
        self.assertEqual(play_x(frames), [])


if __name__ == '__main__':
    unittest.main()
