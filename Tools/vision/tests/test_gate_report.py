"""fittory_gate.py 에 Fittory 가 더한 것 (12/09, 결과 화면 설계 7-1 ③): 판 비우기 · 마지막 값 보내기 · 오블리크만 채점.
Tools/vision 에서: python -m unittest discover -s tests"""
import os
import sys
import tempfile
import unittest
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_fittory_gate import VISION, WEIGHTS, feed  # noqa: E402
import fittory_gate as fg  # noqa: E402


class GateReportTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.g = fg.ModelGate(WEIGHTS)
        self.g.load_refs(VISION)
        self.g.open_log(self.dir, 'model_log_test.csv')
        self.sent = []
        self.g.want_osc = True
        self.g.attach_osc(SimpleNamespace(send_message=lambda a, v: self.sent.append((a, list(v)))))

    def tearDown(self):
        if self.g.log is not None:
            self.g.log.close()
        if self.g.pose is not None:
            self.g.pose.close()

    def reports(self, action):
        return [v for a, v in self.sent if a == '/jelly/model/report' and v[0] == action]

    def test_reset_empties_the_round(self):
        t = feed(self.g, 2.0); t = feed(self.g, 2.0, t0=t, squat=True)
        self.g.score('squat', t - 2.0); self.g.note_fail('squat'); self.g.check('stretch_left')
        self.assertTrue(self.g.summary()['report'])
        self.g.reset()
        s = self.g.summary()
        self.assertEqual((s['report'], s['signals'], s['rule_shallow_fails'], s['similarity']), ({}, {}, {}, {}))
        self.assertEqual((self.g._rep_sent, self.g._rec_sent, self.g._obl_t, self.g.vetoes), ({}, None, [], 0))
        self.assertIsNone(self.g._hip); self.assertIsNone(self.g._knee)

    def test_reset_leaves_a_log_line(self):
        feed(self.g, 1.0); self.g.reset(); self.g.log.flush()
        with open(self.g._log_path, encoding='utf-8') as f:
            self.assertIn(',reset,', f.read())

    def test_same_report_is_sent_again_after_reset(self):
        t = feed(self.g, 2.0); t = feed(self.g, 2.0, t0=t, squat=True)
        self.g.score('squat', t - 2.0)
        self.assertEqual(len(self.reports('squat')), 1)
        self.g.reset(); t = feed(self.g, 1.5, t0=t)
        self.g.score('squat', t - 1.5)
        self.assertEqual(len(self.reports('squat')), 2)

    def test_last_score_inside_one_second_is_flushed_by_tick(self):
        self.g.on_rep = lambda kind, t0, t1: None       # 스스로 찾은 1회는 채점 안 함 = 보낸 것은 flush 뿐
        t = feed(self.g, 2.0); t = feed(self.g, 2.0, t0=t, squat=True)
        self.g.score('squat', t - 2.0)                 # 보냄
        self.g.note_fail('squat')                      # 1초 안 -> 건너뜀
        self.assertEqual(len(self.reports('squat')), 1)
        feed(self.g, 1.5, t0=t)                        # tick 이 1.2초 안에 다시 부름
        self.assertEqual(len(self.reports('squat')), 2)
        self.assertEqual(self.reports('squat')[-1][1], self.reports('squat')[0][1])   # 같은 횟수, 바뀐 값은 깊이 달성률

    def test_crunch_allowed_default_is_always(self):
        self.assertTrue(self.g._crunch_allowed(10.0, 11.0))

    def test_crunch_allowed_needs_oblique_signal_in_window(self):
        self.g.crunch_rule_only = True
        t = feed(self.g, 1.0)
        self.assertFalse(self.g._crunch_allowed(t - 1.0, t))
        self.g.check('stretch_right')                  # _obl_t 에 마지막 프레임 시각
        ts = self.g._obl_t[-1]
        self.assertTrue(self.g._crunch_allowed(ts - 0.5, ts + 0.5))
        self.assertTrue(self.g._crunch_allowed(ts + 0.3, ts + 1.0))    # 시작 - 0.3초까지
        self.assertFalse(self.g._crunch_allowed(ts + 0.31, ts + 1.0))
        self.assertFalse(self.g._crunch_allowed(ts - 2.0, ts - 0.01))  # 끝 뒤 신호는 안 셈

    def test_knee_rep_is_scored_only_when_allowed(self):
        scored = []
        self.g.score = lambda name, t0: scored.append(name)
        t = feed(self.g, 1.0)
        self.g._votes.append((t - 0.5, 'crunch_left', 0.9, 0.9))
        self.g.crunch_rule_only = True
        self.g._rep_done('knee', t - 1.0, t)           # 오블리크 신호 없음 = 크로스 크런치 흉내
        self.assertEqual(scored, [])
        self.g.check('stretch_left'); self.g._rep_done('knee', t - 1.0, t + 0.1)
        self.assertEqual(scored, ['crunch'])
        self.g.crunch_rule_only = False; self.g._obl_t.clear()
        self.g._rep_done('knee', t - 1.0, t + 0.1)     # 꺼져 있으면 팀장님 동작 그대로
        self.assertEqual(scored, ['crunch', 'crunch'])



class FormScaleTest(unittest.TestCase):
    """12/11 새벽 사용자: "스쿼트와 오블리크의 자세 점수가 매우 낮게 나와 ... 판정을 더욱 유하게" (보스만 한 판: 스쿼트 4% · 오블리크 38%) → 눈금 "중간".
    자세 점수 = 유사도 (코사인) 중앙값을 동작별 기준 동작 눈금으로: 기준 동작 중 가장 덜 닮은 것 (q0) = 30점, 기준 동작의 보통 (q50) = 100점.
    예전 = 백분위 중앙값 → 바른 동작 보통 백분위가 85점 (기준 스쿼트는 5번째도 0.88 이라 0.87 이 4점)."""

    def test_user_boss_run_1211(self):
        # 01:26 판 (542F8A0D…) model_log 의 score 줄: 스쿼트 6번 중앙값 0.872 (백분위 4), 크런치 10번 0.935 (백분위 24)
        sim = {'squat': dict(n=6, median=0.872, pct_median=4.0, above_pct10=0),
               'crunch': dict(n=10, median=0.935, pct_median=24.0, above_pct10=10)}
        r = fg.report(sim, {}, {'squat': dict(n=6), 'stretch_left': dict(n=5), 'stretch_right': dict(n=5)})
        self.assertAlmostEqual(r['squat']['form_score'], 75.0, delta=1.0)
        self.assertAlmostEqual(r['crunch']['form_score'], 88.0, delta=1.0)

    def test_reference_median_is_100(self):
        for a, (lo, hi) in fg.FORM_SIM.items():
            self.assertEqual(fg.form_score(a, hi), 100.0)
            self.assertEqual(fg.form_score(a, 0.999), 100.0)

    def test_lowest_reference_is_floor(self):
        for a, (lo, hi) in fg.FORM_SIM.items():
            self.assertEqual(fg.form_score(a, lo), fg.FORM_FLOOR)
        self.assertEqual(fg.FORM_FLOOR, 30.0)

    def test_far_below_is_zero(self):
        self.assertEqual(fg.form_score('squat', 0.50), 0.0)
        self.assertLess(fg.form_score('squat', 0.65), 30.0)

    def test_no_value(self):
        self.assertIsNone(fg.form_score('jump_squat', 0.9))
        self.assertIsNone(fg.form_score('squat', None))

    def test_scale_matches_reference_file(self):
        import numpy as np
        z = np.load(os.path.join(VISION, fg.REF_FILE))
        for a, (lo, hi) in fg.FORM_SIM.items():
            q = z[a + '_quantiles']
            self.assertAlmostEqual(lo, float(q[0]), places=3)
            self.assertAlmostEqual(hi, float(q[len(q) // 2]), places=3)


if __name__ == '__main__':
    unittest.main()
