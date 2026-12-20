"""jellygym/poselog.py + claude_tools/pose_replay.py 테스트 (Tools/vision 에서: python -m unittest discover -s tests)"""
import ast
import contextlib
import csv
import io
import importlib.util
import os
import sys
import tempfile
import unittest
from types import SimpleNamespace

HERE = os.path.dirname(os.path.abspath(__file__))
VISION = os.path.dirname(HERE)
sys.path.insert(0, VISION)
sys.path.insert(0, HERE)

from jellygym import lunge, oblique  # noqa: E402
from jellygym.poselog import HEADER, ARM_IDS, PoseLog, read_log, row_landmarks  # noqa: E402
from posegen import pose, crunch, side_lunge_body, _body, LEG  # noqa: E402
from jellygym import sidelunge  # noqa: E402

REPLAY_PATH = os.path.join(VISION, '..', '..', 'Docs', 'AI_Handoff', 'claude_tools', 'pose_replay.py')


def load_replay():
    spec = importlib.util.spec_from_file_location('pose_replay', REPLAY_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


BASE = (0.5, 0.4, 0.0, 0.0)   # base_hip, leg, base_stag2d, base_stagz


def frames_lunge(back, depth=0.30, up=10, hold=5, down=10):
    """(depth, stag2d, back, stagz) 프레임들: 뒤로 런지 1회."""
    seq = [(depth * (i + 1) / up, 0.25, back, 0.5) for i in range(up)]
    seq += [(depth, 0.25, back, 0.5)] * hold
    seq += [(depth - depth * (i + 1) / down, 0.25, back, 0.5) for i in range(down)]
    return seq


def frames_squat(depth=0.35, n=10):
    """스쿼트 1회. 다섯째 칸 'squat' = 무릎을 스쿼트처럼 굽힘 (write_session → squat_knees, 12/15 jellygym/squat.py SQ_KNEE)."""
    seq = [depth * (i + 1) / n for i in range(n)] + [depth] * 5 + [depth - depth * (i + 1) / n for i in range(n)]
    return [(d, 0.0, -1, 0.0, 'squat') for d in seq]


def squat_knees(lms, depth, base_hip):
    """스쿼트 무릎 (12/15): 서 있을 때 높이에 남고 (엉덩이만 내려와 허벅지가 짧아 보임) 깊이만큼 바깥으로 벌어짐.
    posegen.pose 의 무릎은 엉덩이 ~ 발목 가운데라 앉아도 화면 각도가 163° 쯤 (굽지 않은 것으로 보임).
    깊이 0.22 (SQ_DOWN) 에서 114°, 서 있을 때 169° (기록: 진짜 스쿼트는 147° 이하까지 굽음)."""
    for k, a, out in ((25, 27, -1), (26, 28, 1)):
        lms[k].x = lms[a].x + out * 0.25 * depth
        lms[k].y = base_hip + LEG / 2


def frames_stand(n):
    return [(0.0, 0.0, -1, 0.0)] * n


def write_session(path, frames, flags=None, fps=20, vis=None, base_hip=0.5, base=BASE):
    """frames 를 PoseLog 로 쓴다. flags[i] = (ready, tracking, good) = 그때 runner_pose.py 가 남긴 값 (없으면 모두 1).
    vis[i] = 그 프레임 신뢰도 바꾸기 {번호: 값}. base_hip = 지금 서 있는 엉덩이 (base 의 캘리브레이션 값과 다르면 옮겨 선 것)."""
    log = PoseLog(path)
    for i, f in enumerate(frames):
        d, s2, back, sz = f[:4]
        lms, wlms = pose(d, s2, back, sz, base_hip=base_hip, vis=vis[i] if vis else None)
        if f[4:] == ('squat',):
            squat_knees(lms, d, base_hip)
        r, tr, g = flags[i] if flags else (1, 1, 1)
        log.write(i / fps, r, tr, g, base, lms, wlms)
    log.close()


def crunch_rep(side, n=6, hold=6):
    """오블리크 크런치 1회 (서 있기 → 무릎 · 팔꿈치 → 유지 → 내림 → 서 있기) 화면 랜드마크들."""
    up = [crunch(side, lift=0.5 * (i + 1) / n, dist=0.6 - 0.45 * (i + 1) / n) for i in range(n)]
    return [crunch(0)] * 4 + up + [crunch(side, lift=0.5, dist=0.15)] * hold + up[::-1] + [crunch(0)] * 10


def write_crunch_session(path, frames, fps=20):
    log = PoseLog(path)
    for i, lms in enumerate(frames):
        log.write(i / fps, 1, 1, 1, BASE, lms, None)
    log.close()


def to_cam(lms, aspect=640 / 480):
    """가짜 자세 (화면 비율 1 좌표) 를 640×480 웹캠 좌표로: 가로를 aspect 만큼 좁힌 새 목록 (replay 가 다시 곱함).
    [자세] * n 은 같은 객체를 되풀이하므로 고치지 않고 새로 만든다."""
    return [None if lm is None else SimpleNamespace(x=0.5 + (lm.x - 0.5) / aspect, y=lm.y, z=lm.z, visibility=lm.visibility)
            for lm in lms]


def side_rep(side, depth=0.25, n=8, hold=6):
    """사이드 런지 1회 (서 있기 → 옆으로 내딛기 → 앉기 → 유지 → 일어나기 → 발 모으기 → 서 있기), 웹캠 좌표."""
    out = [side_lunge_body(side, 0.25 + 0.75 * (i + 1) / n, 0.0, 180.0) for i in range(n)]
    down = [side_lunge_body(side, 1.0, depth * (i + 1) / n, 180.0 - 70.0 * (i + 1) / n) for i in range(n)]
    seq = [side_lunge_body(1, 0.25, 0.0, 180.0)] * 4 + out + down + [side_lunge_body(side, 1.0, depth, 110.0)] * hold \
        + down[::-1] + out[::-1] + [side_lunge_body(1, 0.25, 0.0, 180.0)] * 8
    return [to_cam(lms) for lms in seq]


def write_side_session(path, frames, fps=20):
    base_w = sidelunge.stand_width(to_cam(_body()), 640 / 480)
    log = PoseLog(path)
    for i, lms in enumerate(frames):
        log.write(i / fps, 1, 1, 1, BASE + (base_w,), lms, None)
    log.close()


SESSION = frames_stand(20) + frames_lunge(-1) + frames_stand(20) + frames_lunge(1) + frames_stand(20) + \
          frames_squat() + frames_stand(20)


class PoseLogTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, 'pose_log.csv')

    def tearDown(self):
        self.tmp.cleanup()

    def test_roundtrip(self):
        write_session(self.path, [(0.0, 0.0, -1, 0.0), (0.2, 0.25, -1, 0.5), (0.3, 0.25, 1, 0.4)])
        rows = read_log(self.path)
        self.assertEqual(len(rows), 3)
        lms, wlms = pose(0.3, 0.25, 1, 0.4)
        row = rows[2]
        self.assertAlmostEqual(float(row['x23']), lms[23].x, delta=1e-5)
        self.assertAlmostEqual(float(row['y27']), lms[27].y, delta=1e-5)
        self.assertAlmostEqual(float(row['v27']), lms[27].visibility, delta=1e-5)
        self.assertAlmostEqual(float(row['wz27']), wlms[27].z, delta=1e-5)
        rl, rw = row_landmarks(row)
        self.assertAlmostEqual(rl[28].y, lms[28].y, delta=1e-5)
        self.assertAlmostEqual(rw[28].z, wlms[28].z, delta=1e-5)

    def test_missing_pose(self):
        log = PoseLog(self.path)
        log.write(0.0, 0, 1, 0, BASE, None, None, 'x')
        log.close()
        row = read_log(self.path)[0]
        self.assertEqual(row['x0'], '')
        self.assertEqual(row_landmarks(row), (None, None))

    def test_from_env(self):
        old = os.environ.pop('JELLY_CONTROL_DIR', None)
        try:
            self.assertIsNone(PoseLog.from_env())
            os.environ['JELLY_CONTROL_DIR'] = self.tmp.name
            log = PoseLog.from_env()
            self.assertIsNotNone(log)
            log.write(0.0, 1, 1, 1, BASE, *pose(0.0))
            log.close()
            self.assertTrue(os.path.exists(self.path))
        finally:
            os.environ.pop('JELLY_CONTROL_DIR', None)
            if old is not None:
                os.environ['JELLY_CONTROL_DIR'] = old

    def test_max_sec(self):
        log = PoseLog(self.path, max_sec=1.0)
        for t in (0.0, 0.5, 1.5):
            log.write(t, 1, 1, 1, BASE, *pose(0.0))
        log.close()
        self.assertEqual(len(read_log(self.path)), 2)

    def test_write_error_stops_logging(self):
        # 디스크가 꽉 차는 등 기록이 실패해도 runner_pose.py (카메라 인식) 는 멈추면 안 됨 → 기록만 끔
        class BadFile:
            def write(self, s):
                raise OSError(28, 'No space left on device')

            def flush(self):
                raise OSError(28, 'No space left on device')

            def close(self):
                raise OSError(28, 'No space left on device')
        log = PoseLog(self.path)
        log.file.close()
        log.file = BadFile()
        log.writer = csv.writer(log.file)
        with contextlib.redirect_stdout(io.StringIO()) as out:
            log.write(0.0, 1, 1, 1, BASE, *pose(0.0))  # 예외가 나면 안 됨
        self.assertIsNone(log.file)                     # 기록 꺼짐
        self.assertIn('[poselog] stopped', out.getvalue())   # runtime.log 에 남는 한 줄
        log.write(0.05, 1, 1, 1, BASE, *pose(0.0))     # 꺼진 뒤에도 그냥 지나감
        log.close()

    def test_flush_error_stops_logging(self):
        log = PoseLog(self.path)
        real = log.file

        class FlushFails:
            def write(self, s):
                return real.write(s)

            def flush(self):
                raise OSError(5, 'Input/output error')

            def close(self):
                real.close()
        log.file = FlushFails()
        log.writer = csv.writer(log.file)
        with contextlib.redirect_stdout(io.StringIO()) as out:
            for i in range(25):                         # FLUSH_EVERY (20) 번째 줄에서 flush 실패
                log.write(i / 20, 1, 1, 1, BASE, *pose(0.0))
        self.assertIsNone(log.file)
        self.assertIn('[poselog] stopped', out.getvalue())
        real.close()
        log.close()

    def test_replay_session(self):
        write_session(self.path, SESSION)
        r = load_replay().replay(read_log(self.path))
        self.assertEqual([s for _, s, *_ in r['reps']], [-1, 1])
        self.assertEqual(r['fails'], [])
        self.assertEqual(len(r['dips']), 3)                         # 런지 L · 런지 R · 스쿼트
        self.assertEqual([d[-1] for d in r['dips']], ['rep L', 'rep R', None])
        self.assertLess(r['dips'][2][3], 0.01)                      # 스쿼트의 화면 벌어짐 최대 ≈ 0

    def test_replay_tracking_lost(self):
        # 런지 바닥에서 두 다리가 다 안 보이면 (8프레임 넘게) 추적이 끊기고 (runner_pose.py 는 서 있을 때까지 다시 안 붙음)
        # 그 런지는 안 셈. 판정은 기록된 tracking · good 칸이 아니라 랜드마크로 다시 정한다
        frames = frames_stand(20) + frames_lunge(-1) + frames_stand(20)
        legs = {25: 0.1, 26: 0.1, 27: 0.1, 28: 0.1}
        vis = [legs if 20 + 8 <= i < 20 + 22 else None for i in range(len(frames))]
        write_session(self.path, frames, vis=vis)
        r = load_replay().replay(read_log(self.path))
        self.assertEqual(r['reps'], [])
        self.assertEqual(len(r['lost']), 1)

    def test_replay_brief_occlusion_still_counts(self):
        # 바닥에서 두 프레임만 두 발목이 다 안 보임 (추적은 유지) → 그 런지는 셈
        frames = frames_stand(20) + frames_lunge(-1) + frames_stand(20)
        ankles = {27: 0.1, 28: 0.1}
        vis = [ankles if i in (20 + 12, 20 + 13) else None for i in range(len(frames))]
        write_session(self.path, frames, vis=vis)
        r = load_replay().replay(read_log(self.path))
        self.assertEqual(len(r['reps']), 1)
        self.assertEqual(r['lost'], [])

    def test_replay_back_ankle_hidden_counts(self):
        # 11/25 사용자 기록처럼: 정면 뒤로 런지에서 뒤 발목 (뒤 발 = 화면 왼쪽 → 27) 이 앞다리에 가려짐 (신뢰도 0.15).
        # 그때 runner_pose.py 는 good 0 → 8프레임 뒤 tracking 0 으로 남겼음 → 지금 판정으로는 셈
        frames = frames_stand(20) + frames_lunge(-1) + frames_stand(20)
        hidden = range(20 + 3, 20 + 22)                       # 내려가기 시작 ~ 거의 다 올라옴
        vis = [{27: 0.15} if i in hidden else None for i in range(len(frames))]
        flags = [(1, 0 if i >= hidden[0] + 7 and i in hidden else 1, 0 if i in hidden else 1) for i in range(len(frames))]
        write_session(self.path, frames, flags, vis=vis)
        r = load_replay().replay(read_log(self.path))
        self.assertEqual([x[1] for x in r['reps']], [-1])
        self.assertEqual(r['lost'], [])

    def test_replay_moved_closer_counts(self):
        # 캘리브레이션 엉덩이 0.5 인데 지금은 0.36 에 서 있음 (카메라 쪽으로 옮겨 섬) → 런지 깊이 0.30 도 셈
        frames = frames_stand(60) + frames_lunge(1) + frames_stand(20)
        write_session(self.path, frames, base_hip=0.36)
        r = load_replay().replay(read_log(self.path))
        self.assertEqual([x[1] for x in r['reps']], [1])

    def test_replay_too_close_still_lost(self):
        # 너무 가까워서 두 발이 나란한 채 발목이 화면 밖 → 지금처럼 추적 끊김 ('몸 전체가 보이게' 알림)
        frames = frames_stand(20) + frames_stand(20) + frames_stand(20)
        vis = [{27: 0.1, 28: 0.1} if 20 <= i < 40 else None for i in range(len(frames))]
        write_session(self.path, frames, vis=vis)
        r = load_replay().replay(read_log(self.path))
        self.assertEqual(len(r['lost']), 1)
        self.assertAlmostEqual(r['lost'][0], (20 + 7) / 20, places=3)   # 8번째로 안 보인 프레임

    def test_replay_consts(self):
        write_session(self.path, SESSION)
        r = load_replay().replay(read_log(self.path), {'LUNGE_DOWN': 0.40})
        self.assertEqual((len(r['reps']), len(r['fails'])), (0, 2))
        self.assertEqual(lunge.LUNGE_DOWN, 0.22)                    # 다시 돌려놓음

    def test_arm_columns_roundtrip(self):
        # 오블리크 크런치 기준값을 사용자 기록으로 맞추려고 팔꿈치 · 손목 칸을 남김 (12/01)
        lms = crunch(-1, lift=0.5, dist=0.15)
        write_crunch_session(self.path, [lms])
        row = read_log(self.path)[0]
        for i in ARM_IDS:
            self.assertIn(f'x{i}', row)
        self.assertAlmostEqual(float(row['y13']), lms[13].y, delta=1e-5)
        self.assertAlmostEqual(float(row['v15']), lms[15].visibility, delta=1e-5)
        self.assertEqual(HEADER[-1], 'ev')
        rl, _ = row_landmarks(row)
        self.assertAlmostEqual(rl[13].x, lms[13].x, delta=1e-5)
        self.assertAlmostEqual(rl[14].y, lms[14].y, delta=1e-5)

    def test_old_log_without_arms(self):
        # 12/01 전 기록 (팔 칸 없음): 다시 돌려도 안 죽고, 런지는 그대로 세고, 크런치는 0
        write_session(self.path, SESSION)
        old_cols = [c for c in HEADER if not any(c == f'{k}{i}' for i in ARM_IDS for k in 'xyv')]
        rows = read_log(self.path)
        old = os.path.join(self.tmp.name, 'old.csv')
        with open(old, 'w', newline='', encoding='utf-8') as f:
            wr = csv.DictWriter(f, fieldnames=old_cols, extrasaction='ignore')
            wr.writeheader()
            wr.writerows(rows)
        rows = read_log(old)
        self.assertNotIn('x13', rows[0])
        rl, _ = row_landmarks(rows[0])
        self.assertIsNone(rl[13])
        r = load_replay().replay(rows)
        self.assertEqual([s for _, s, *_ in r['reps']], [-1, 1])
        self.assertEqual(r['crunches'], [])

    def test_replay_crunches(self):
        write_crunch_session(self.path, [crunch(0)] * 10 + crunch_rep(-1) + crunch_rep(-1) + crunch_rep(1))
        r = load_replay().replay(read_log(self.path))
        self.assertEqual([c[1] for c in r['crunches']], [-1, -1, 1])
        t, side, lift, dist = r['crunches'][0]
        self.assertGreaterEqual(lift, oblique.CR_LIFT_ON)
        self.assertLessEqual(dist, oblique.CR_DIST_ON)
        self.assertEqual(r['reps'], [])                             # 무릎을 든 다리가 런지로 세지지 않음
        self.assertEqual(r['lost'], [])

    def test_replay_crunch_consts(self):
        write_crunch_session(self.path, [crunch(0)] * 10 + crunch_rep(-1) + crunch_rep(1))
        r = load_replay().replay(read_log(self.path), {'CR_DIST_ON': 0.05})
        self.assertEqual(r['crunches'], [])
        self.assertEqual(oblique.CR_DIST_ON, 0.30)                  # 다시 돌려놓음
        r = load_replay().replay(read_log(self.path), {'CR_LIFT_ON': 0.45})
        self.assertEqual(len(r['crunches']), 2)                     # 0.5 까지 들어서 0.45 도 셈

    def test_replay_main_prints_crunches(self):
        write_crunch_session(self.path, [crunch(0)] * 10 + crunch_rep(1))
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            load_replay().main([self.path])
        self.assertIn('oblique 1 (L 0 / R 1)', out.getvalue())

    # ---------------- 12/07 사이드 런지 · 크로스 크런치 (HANDOFF.md 40장) ----------------
    def test_base_width_roundtrip(self):
        self.assertEqual(HEADER[HEADER.index('base_stagz') + 1], 'base_width')
        write_side_session(self.path, [to_cam(_body())])
        row = read_log(self.path)[0]
        self.assertAlmostEqual(float(row['base_width']), 0.25, delta=1e-4)

    def test_old_base_tuple_still_writes(self):
        write_crunch_session(self.path, [crunch(0)])                 # base 4칸 (옛 runner)
        row = read_log(self.path)[0]
        self.assertEqual(float(row['base_width']), 0.0)
        self.assertAlmostEqual(float(row['x23']), crunch(0)[23].x, delta=1e-5)   # 칸이 밀리지 않음

    def test_old_log_without_base_width(self):
        write_side_session(self.path, side_rep(-1))
        rows = read_log(self.path)
        old = os.path.join(self.tmp.name, 'old.csv')
        with open(old, 'w', newline='', encoding='utf-8') as f:
            wr = csv.DictWriter(f, fieldnames=[c for c in HEADER if c != 'base_width'], extrasaction='ignore')
            wr.writeheader()
            wr.writerows(rows)
        rows = read_log(old)
        self.assertNotIn('base_width', rows[0])
        r = load_replay().replay(rows)                               # 안 죽음 (base_width 0 으로 봄)
        self.assertIn('sidelunges', r)

    def test_replay_side_lunges(self):
        write_side_session(self.path, side_rep(-1) + side_rep(1) + side_rep(1))
        r = load_replay().replay(read_log(self.path))
        self.assertEqual([x[1] for x in r['sidelunges']], [-1, 1, 1])
        t, side, width, bent, depth = r['sidelunges'][0]
        self.assertGreaterEqual(width, sidelunge.SL_WIDE)
        self.assertLess(bent, sidelunge.SL_BENT)
        self.assertGreaterEqual(depth, sidelunge.SL_DOWN)
        self.assertEqual(r['squats'], [])                            # 사이드 런지는 스쿼트로 안 나감
        self.assertEqual(r['reps'], [])                              # 뒤로 런지로도 안 셈
        self.assertEqual(r['crunches'] + r['crosses'], [])
        self.assertEqual([w[-1] for w in r['wides']], ['SIDE L', 'SIDE R', 'SIDE R'])

    def test_replay_squats(self):
        write_session(self.path, frames_stand(20) + frames_squat() + frames_stand(20))
        r = load_replay().replay(read_log(self.path))
        self.assertEqual([e for _, e in r['squats']], ['down', 'up'])
        self.assertEqual(r['sidelunges'], [])

    def test_replay_crosses(self):
        frames = [crunch(0)] * 10 + [crunch(-1, lift=0.5 * (i + 1) / 6, dist=0.6 - 0.45 * (i + 1) / 6, cross=True)
                                     for i in range(6)] + [crunch(-1, lift=0.5, dist=0.15, cross=True)] * 6 + [crunch(0)] * 10
        write_crunch_session(self.path, frames + crunch_rep(1))
        r = load_replay().replay(read_log(self.path))
        self.assertEqual([c[1] for c in r['crosses']], [-1])
        self.assertEqual([c[1] for c in r['crunches']], [1])
        t, side, lift, cross = r['crosses'][0]
        self.assertLessEqual(cross, oblique.CX_DIST_ON)
        self.assertEqual([z[-1] for z in r['raises']], ['CROSS L', 'OBLIQUE R'])

    def test_replay_side_consts(self):
        write_side_session(self.path, side_rep(-1) + side_rep(1))
        r = load_replay().replay(read_log(self.path), {'SL_WIDE': 2.0})
        self.assertEqual(r['sidelunges'], [])
        self.assertEqual(sidelunge.SL_WIDE, 0.45)                    # 다시 돌려놓음
        r = load_replay().replay(read_log(self.path), {'CX_DIST_ON': 0.05, 'SL_HOLD': 3})
        self.assertEqual(len(r['sidelunges']), 2)
        self.assertEqual((oblique.CX_DIST_ON, sidelunge.SL_HOLD), (0.40, 2))           # 12/11 0.35 -> 0.40

    def test_replay_knows_every_crunch_const(self):
        # oblique.py 의 판정 값 (CR_ · CX_) 은 모두 pose_replay.py 에서 바꿔 볼 수 있어야 (12/11 새벽 CX_HIDDEN_ON)
        names = {k for k in vars(oblique) if k.startswith(('CR_', 'CX_')) and k.isupper()}
        self.assertEqual(names - set(load_replay().CRUNCH_NAMES), set())

    def test_replay_main_prints_new_sections(self):
        write_side_session(self.path, side_rep(1))
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            load_replay().main([self.path])
        text = out.getvalue()
        self.assertIn('side lunge 1 (L 0 / R 1)', text)
        self.assertIn('cross crunch 0 (L 0 / R 0)', text)
        self.assertIn('squat events: down 0, up 0, fail 0', text)

    def test_python311_syntax(self):
        for path in (os.path.join(VISION, 'jellygym', 'poselog.py'), REPLAY_PATH):
            with open(path, encoding='utf-8') as f:
                ast.parse(f.read(), feature_version=(3, 11))


if __name__ == '__main__':
    unittest.main()
