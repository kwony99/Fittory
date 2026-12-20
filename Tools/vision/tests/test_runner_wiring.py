"""runner_pose.py 에 런지 판정 · 오블리크 크런치 판정 · 기록이 이어졌는지 글자로 본다 (실행하면 웹캠을 여니까 읽기만).
Tools/vision 에서: python -m unittest discover -s tests"""
import ast
import os
import unittest

VISION = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
with open(os.path.join(VISION, 'runner_pose.py'), encoding='utf-8') as _f:
    SRC = _f.read()


class RunnerWiringTest(unittest.TestCase):
    def test_imports(self):
        self.assertIn('from jellygym.lunge import', SRC)
        self.assertIn('from jellygym.poselog import PoseLog', SRC)
        self.assertIn('from jellygym.oblique import', SRC)

    def test_osc(self):
        self.assertIn("'/jelly/lunge'", SRC)
        self.assertIn("'/jelly/lungefail'", SRC)

    def test_resets(self):
        # 캘리브레이션 끝 · 추적 끊김 (다시 맞추기는 캘리브레이션 끝에서 reset)
        self.assertGreaterEqual(SRC.count('lw.reset()'), 2)

    def test_lunge_stance_not_lost(self):
        # 뒤 발목만 가려진 런지 자세 (stance_seen) 는 추적 끊김으로 안 친다 (11/26 런지 고침 1단계)
        self.assertIn('l_seen = bool(ready and lms and not good and stance_seen(', SRC)
        self.assertIn('\n        elif not good and not l_seen:\n            lost_cnt += 1', SRC)
        self.assertIn('\n        elif not good:\n            lost_cnt = 0', SRC)

    def test_lunge_step_shared_with_replay(self):
        # 런지 판정 · 서 있는 높이 따라가기는 pose_replay.py 와 같은 lunge_step 하나로 (전신이 보이거나 런지 자세일 때)
        self.assertNotIn('lw.update(', SRC)
        i = SRC.index('        if ready and tracking and (good or l_seen):\n')
        self.assertLess(i, SRC.index('lunge_step(lw, sb, time.time(), lms, wlms, good, leg, base_stag2d, base_stagz)'))
        self.assertLess(SRC.index('# ---------------- 화면 표시 ----------------'), i)
        self.assertLess(i, SRC.index('if plog is not None:'))       # 기록 (ev 칸) 보다 먼저

    def test_stand_base_from_calibration(self):
        # 캘리브레이션이 끝나면 서 있는 높이 기준도 새로 (11/26 런지 고침 2단계)
        i0 = SRC.index('base_hip  = sum(s[1] for s in samples) / n')
        self.assertLess(i0, SRC.index('sb = StandBase(base_hip)'))
        self.assertLess(SRC.index('sb = StandBase(base_hip)'), SRC.index("print('캘리브레이션 완료')"))

    def test_baseline(self):
        self.assertIn('base_stag2d', SRC)
        self.assertIn('base_stagz', SRC)

    def test_log_closed(self):
        self.assertIn('plog.close()', SRC)

    def test_old_constants_kept(self):
        for line in ('CALIB_SEC = 3.0', 'SQ_START  = 0.10', 'SQ_DOWN   = 0.22', 'SQ_UP     = 0.10', 'JS_RISE   = 0.08',
                     'JUMP_ON   = 0.12', 'DUCK_ON   = 0.30', 'HIP_ON         = 0.12',
                     'VIS_MIN     = 0.5', 'LOST_FRAMES = 8'):
            self.assertIn('\n' + line, SRC)

    def test_crunch_wired(self):
        # 오블리크 = 서서 하는 크런치 (12/01). 신호는 옛 옆구리 스트레치와 같은 /jelly/stretch ±1
        call = 'cr_ev, cf = crunch_step(cw, time.time(), lms, w / h, other=xw)'   # 12/11 한 번 무릎 들기에 하나만
        self.assertEqual(SRC.count(call), 1)
        i = SRC.index(call)
        self.assertLess(SRC.index('            if tracking:\n                # --- 사이드 런지 재기'), i)      # 12/07: 판정 칸 맨 앞 = 사이드 런지
        self.assertLess(i, SRC.index('# ---------------- 화면 표시 ----------------'))
        self.assertLess(i, SRC.index('crunching = cw.busy(cf.lift)'))           # 점프 · 숙이기 막기보다 먼저 잼
        self.assertLess(SRC.index('crunching = cw.busy(cf.lift)'), SRC.index("osc.send_message('/jelly/jump', 1)"))
        self.assertIn("if vpose == 'neutral' and not crunching and not side_lunging:", SRC)   # 12/07 사이드 런지도 막음
        self.assertIn("osc.send_message('/jelly/stretch', cr_ev)", SRC)
        self.assertEqual(SRC.count("'/jelly/stretch'"), 1)
        self.assertGreaterEqual(SRC.count('cw.reset()'), 2)                      # 캘리브레이션 끝 · 추적 끊김
        self.assertIn('cw        = CrunchWatch()', SRC)
        self.assertIn('cf = NO_FRAME', SRC)                                      # 추적 안 될 때도 화면 표시가 안 죽게

    def test_old_stretch_removed(self):
        # 옛 옆구리 기울이기 판정은 지움 (기울이기로는 더 안 셈)
        for old in ('LEAN_ON', 'LEAN_OFF', 'STRETCH_HOLD', 'arm_up', 'st_state', 'stretch_dir', 'st_cand'):
            self.assertNotIn(old, SRC)

    # ---------------- 12/07 사이드 런지 · 크로스 크런치 (HANDOFF.md 40장) ----------------
    def test_side_lunge_wired(self):
        self.assertIn('from jellygym.sidelunge import', SRC)
        call = 'sl_ev, sf = side_lunge_step(slw, time.time(), lms, w / h, sb.hip, leg, base_width)'
        self.assertEqual(SRC.count(call), 1)
        i, j = SRC.index(call), SRC.index('side_lunging = slw.busy(sf)')
        k = SRC.index('sq_state, sq_ev = squat_step(')
        t = SRC.index('            if tracking:\n')
        self.assertLess(t, i)
        self.assertLess(i, j)
        self.assertLess(j, k)
        self.assertLess(k, SRC.index('# ---------------- 화면 표시 ----------------'))
        self.assertNotIn('side_lunging = False', SRC)
        self.assertEqual(SRC.count("'/jelly/sidelunge'"), 1)
        self.assertIn("osc.send_message('/jelly/sidelunge', sl_ev)", SRC)
        self.assertIn('slw       = SideLungeWatch()', SRC)
        self.assertIn('sf = SL_NO_FRAME', SRC)

    def test_squat_uses_squat_step(self):
        # 12/15 밤 (HANDOFF.md 75장): 화면 무릎 각도 (두 다리 평균) 가 SQ_KNEE 아래로 굽어야 '앉음'
        call = 'sq_state, sq_ev = squat_step(sq_state, depth, side_lunging, SQ_START, SQ_DOWN, SQ_UP, knee2d <= SQ_KNEE)'
        self.assertEqual(SRC.count(call), 1)
        self.assertEqual(SRC.count('knee2d = knee_angle_2d(lms, w / h)'), 1)
        self.assertLess(SRC.index('knee2d = knee_angle_2d(lms, w / h)'), SRC.index(call))
        self.assertIn('knee2d = 180.0', SRC)                                     # 전신이 안 보일 때도 화면 표시가 안 죽게
        self.assertNotIn("if sq_state == 'stand':\n                    if depth > SQ_START:", SRC)
        for msg in ("'/jelly/squatdown'", "'/jelly/squatfail'", "'/jelly/squatup'"):
            self.assertEqual(SRC.count(msg), 1, msg)

    def test_jumpsquat_wired(self):
        # 12/15 밤 (HANDOFF.md 75장): 점프 스쿼트 판정은 jellygym/squat.py (스쿼트 1번에 1번 · 발이 바닥에서 떨어짐)
        self.assertNotIn('class JumpSquatWatch', SRC)
        self.assertIn('JumpSquatWatch', SRC[SRC.index('from jellygym.squat import'):].split('\n')[0])
        self.assertIn('jsq       = JumpSquatWatch(JS_RISE, JS_WINDOW)', SRC)
        call = "if jsq.update(time.time(), sq_state == 'down', dy, ankle_y, leg):"
        self.assertEqual(SRC.count(call), 1)
        self.assertLess(SRC.index('sq_state, sq_ev = squat_step('), SRC.index(call))
        self.assertGreaterEqual(SRC.count('jsq.reset()'), 2)                    # 캘리브레이션 끝 · 추적 끊김
        self.assertEqual(SRC.count("'/jelly/jumpsquat'"), 1)

    def test_cross_wired(self):
        a = 'cr_ev, cf = crunch_step(cw, time.time(), lms, w / h, other=xw)'
        b = 'cx_ev = cross_step(xw, time.time(), cf, other=cw)'
        self.assertEqual(SRC.count(b), 1)
        self.assertLess(SRC.index(a), SRC.index(b))
        self.assertEqual(SRC[SRC.index(a) + len(a):SRC.index(b)].strip(), '')       # 바로 다음 줄
        self.assertIn('crunching = cw.busy(cf.lift) or xw.busy(cf.lift)', SRC)
        self.assertEqual(SRC.count("'/jelly/crosscrunch'"), 1)
        self.assertIn("osc.send_message('/jelly/crosscrunch', cx_ev)", SRC)
        self.assertIn('xw        = CrossWatch()', SRC)

    def test_jump_duck_blocked(self):
        self.assertIn("if vpose == 'neutral' and not crunching and not side_lunging:", SRC)

    def test_new_resets(self):
        self.assertGreaterEqual(SRC.count('slw.reset()'), 2)                    # 캘리브레이션 끝 · 추적 끊김
        self.assertGreaterEqual(SRC.count('xw.reset()'), 2)

    def test_base_width_from_calibration(self):
        self.assertIn('stand_width(lms, w / h)', SRC)
        i = SRC.index('base_width  = sum(s[6] for s in samples) / n')
        self.assertLess(SRC.index('stand_width(lms, w / h)'), i)
        self.assertLess(i, SRC.index("print('캘리브레이션 완료')"))
        self.assertIn('base_width = 0.0', SRC)

    def test_log_has_base_width(self):
        self.assertIn('(base_hip, leg, base_stag2d, base_stagz, base_width)', SRC)

    def test_python311_syntax(self):
        ast.parse(SRC, feature_version=(3, 11))



class ReportWiringTest(unittest.TestCase):
    """12/09 결과 화면 (설계 7-1 ① ②): 언리얼 "비워" 신호 → 게이트 비우기 → 확인 답, 모델 기본 켜기."""

    def test_reset_listener_and_answer(self):
        self.assertIn('from jellygym.modelctl import ModelControl, RESETOK_ADDR', SRC)
        self.assertIn('ctl = ModelControl.shared()', SRC)
        i = SRC.index('    if ctl.take_reset():')
        self.assertLess(SRC.index('    while True:'), i)
        self.assertLess(i, SRC.index('        frame = cam.read(0.1)'))        # 카메라가 다시 열리는 중에도 답함
        self.assertIn("osc.send_message(RESETOK_ADDR, 1)", SRC)
        self.assertIn('gate.crunch_rule_only = True', SRC)

    def test_runtime_turns_the_model_on_by_default(self):
        with open(os.path.join(VISION, 'jellygym', 'managed_runtime.py'), encoding='utf-8') as f:
            rt = f.read()
        self.assertIn('os.environ.setdefault("JELLY_MODEL_GATE", "1")', rt)
        self.assertIn('os.environ.setdefault("JELLY_MODEL_OSC", "1")', rt)
        self.assertNotIn('JELLY_MODEL_GATE_ACTIONS', rt)


if __name__ == '__main__':
    unittest.main()
