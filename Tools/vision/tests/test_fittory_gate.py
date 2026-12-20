"""fittory_gate.py (모델 판단 기록 · 확인 · 유사도) — 카메라 없이 동작만 시험한다. 분류 정확도는 여기서 보지 않는다.
Tools/vision 에서: python -m unittest discover -s tests"""
import ast
import csv
import json
import math
import os
import sys
import tempfile
import unittest
from types import SimpleNamespace

VISION = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, VISION)
import fittory_gate as fg  # noqa: E402

WEIGHTS = os.path.join(VISION, fg.WEIGHTS)


def fake_pose(depth=0.0, vis=0.99):
    """서 있는 사람 33개 랜드마크 (정규화). depth 만큼 엉덩이 · 어깨가 내려가고 무릎이 굽는다."""
    p = [SimpleNamespace(x=0.5, y=0.5, z=0.0, visibility=vis) for _ in range(33)]
    def put(i, x, y):
        p[i] = SimpleNamespace(x=x, y=y, z=0.0, visibility=vis)
    d = depth * 0.2
    put(0, 0.5, 0.15 + d)
    put(11, 0.44, 0.25 + d); put(12, 0.56, 0.25 + d)
    put(13, 0.42, 0.37 + d); put(14, 0.58, 0.37 + d)
    put(15, 0.42, 0.48 + d); put(16, 0.58, 0.48 + d)
    put(23, 0.46, 0.50 + d); put(24, 0.54, 0.50 + d)
    put(25, 0.45 - depth * 0.04, 0.70 + d * 0.3); put(26, 0.55 + depth * 0.04, 0.70 + d * 0.3)
    put(27, 0.46, 0.90); put(28, 0.54, 0.90)
    return p


def feed(g, seconds=2.0, fps=20, t0=0.0, squat=False):
    n = int(seconds * fps)
    for i in range(n):
        depth = math.sin(math.pi * i / n) if squat else 0.0
        g.push(fake_pose(depth), 1280, 720, t0 + i / fps)
        g.tick()
    return t0 + n / fps


class GateTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.g = fg.ModelGate(WEIGHTS)
        self.g.load_refs(VISION)
        self.g.open_log(self.dir, 'model_log_test.csv')

    def tearDown(self):
        if self.g.log is not None:
            self.g.log.close()
        if self.g.pose is not None:
            self.g.pose.close()

    def test_pose_recorded_with_time_base_matching_log(self):
        feed(self.g, 1.0)
        self.g.pose.flush()
        with open(os.path.join(self.dir, 'model_pose_test.csv'), encoding='utf-8', newline='') as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 20)
        self.assertEqual(len(rows[0]), 5 + 36)
        self.assertEqual(rows[0]['ok0'], '1')

    def rows(self):
        self.g.log.flush()
        with open(os.path.join(self.dir, 'model_log_test.csv'), encoding='utf-8', newline='') as f:
            return list(csv.DictReader(f))

    def test_off_by_default(self):
        old = os.environ.pop('JELLY_MODEL_GATE', None)
        try:
            self.assertIsNone(fg.ModelGate.from_env())
        finally:
            if old is not None:
                os.environ['JELLY_MODEL_GATE'] = old

    def test_probabilities_sum_to_one(self):
        feed(self.g)
        p = self.g.probabilities()
        self.assertEqual(sorted(p), sorted(fg.CLASSES))
        self.assertAlmostEqual(sum(p.values()), 1.0, places=4)

    def test_no_pose_means_no_judgment_and_no_block(self):
        for i in range(40):
            self.g.push(None, 1280, 720, i / 20)
        self.g.veto_actions = {'squat', 'jumpsquat', 'lunge', 'stretch'}
        self.assertIsNone(self.g.probabilities())
        self.assertFalse(self.g.check('squat'))

    def test_hidden_arm_still_judged(self):
        for i in range(40):
            p = fake_pose()
            for j in (13, 15):
                p[j].visibility = 0.1
            self.g.push(p, 1280, 720, i / 20)
        self.assertIsNotNone(self.g.probabilities())

    def test_default_never_blocks(self):
        feed(self.g)
        self.g.probabilities = lambda: dict.fromkeys(fg.CLASSES, 0.0) | {'lunge': 1.0}
        self.assertFalse(self.g.check('squat'))
        self.assertEqual(self.g.stats['squat']['model_other'], 1)

    def test_blocks_only_confident_other_exercise(self):
        feed(self.g)
        self.g.veto_actions = {'squat'}
        self.g.probabilities = lambda: dict.fromkeys(fg.CLASSES, 0.0) | {'lunge': 0.9, 'squat': 0.1}
        self.assertTrue(self.g.check('squat'))
        self.assertFalse(self.g.check('lunge'))                      # lunge 는 막을 대상이 아님 (veto_actions)
        self.g.probabilities = lambda: dict.fromkeys(fg.CLASSES, 0.0) | {'lunge': 0.6, 'squat': 0.4}
        self.assertFalse(self.g.check('squat'))                      # 0.7 미만이면 통과
        self.g.probabilities = lambda: dict.fromkeys(fg.CLASSES, 0.0) | {'other': 1.0}
        self.assertFalse(self.g.check('squat'))                      # 'other' 로는 막지 않는다

    def test_seven_classes(self):
        self.assertEqual(fg.CLASSES, ['other', 'squat', 'jump_squat', 'lunge', 'side_lunge', 'crunch_left', 'crunch_right'])

    def test_crunch_side_names(self):
        feed(self.g)
        self.g.veto_actions = {'stretch'}
        self.g.probabilities = lambda: dict.fromkeys(fg.CLASSES, 0.0) | {'crunch_left': 0.95}
        self.assertTrue(self.g.check('stretch_right'))               # 반대쪽이라고 확신 → 막음
        self.assertFalse(self.g.check('stretch_left'))

    def test_score_and_log_and_summary(self):
        t = feed(self.g, 1.0)
        t1 = feed(self.g, 2.0, t0=t, squat=True)
        s = self.g.score('squat', t)
        self.assertIsNotNone(s)
        self.assertTrue(-1.0 <= s[0] <= 1.0 and 0.0 <= s[1] <= 100.0)
        self.g.check('squat'); self.g.note_fail('squat')
        kinds = {r['kind'] for r in self.rows()}
        self.assertTrue({'tick', 'rule', 'score', 'fail'} <= kinds)
        self.g.close()
        with open(os.path.join(self.dir, 'model_summary_test.json'), encoding='utf-8') as f:
            sm = json.load(f)
        self.assertEqual(sm['signals']['squat']['n'], 1)
        self.assertEqual(sm['rule_shallow_fails']['squat'], 1)
        self.assertGreaterEqual(sm['similarity']['squat']['n'], 1)
        self.assertIn('recommendation', sm)
        self.assertIn('report', sm)
        self.assertGreater(t1, t)

    def test_all_four_references_load(self):
        self.assertEqual(sorted(self.g.refs), sorted(fg.SCORED))

    def test_hip_cycle_is_found_without_the_runner(self):
        found = []
        self.g.on_rep = lambda kind, t0, t1: found.append((kind, round(t1 - t0, 1)))
        t = feed(self.g, 2.0)
        t = feed(self.g, 2.0, t0=t, squat=True)
        feed(self.g, 1.0, t0=t)
        self.assertEqual([k for k, _ in found], ['hip'])

    def test_knee_cycle_is_found(self):
        found = []
        self.g.on_rep = lambda kind, t0, t1: found.append(kind)
        t = feed(self.g, 2.0)
        for i in range(30):                                          # 1.5초 동안 왼 무릎을 들었다 내림
            p = fake_pose()
            p[25].y -= 0.15 * math.sin(math.pi * i / 30)
            self.g.push(p, 1280, 720, t + i / 20); self.g.tick()
        feed(self.g, 0.5, t0=t + 1.5)
        self.assertEqual(found, ['knee'])

    def test_similarity_ignores_left_right(self):
        ref = self.g.refs['crunch'][0]
        t = feed(self.g, 2.0)
        for i in range(30):
            p = fake_pose(); p[25].y -= 0.15 * math.sin(math.pi * i / 30)
            self.g.push(p, 1280, 720, t + i / 20)
        v = self.g.rep_vector(t)
        self.assertAlmostEqual(fg.cosine(v, ref), fg.cosine(fg.mirror_vec(v), ref), places=5)

    def test_report_values(self):
        self.assertEqual(fg.report({}, {}, {}), {})
        sim = {'squat': dict(n=10, median=0.9617, pct_median=80.0, above_pct10=9), 'crunch': dict(n=4, median=0.893, pct_median=27.0, above_pct10=4)}   # FITTORY 12/11: median (유사도) 로 점수
        sig = {'squat': dict(n=9), 'jumpsquat': dict(n=5), 'stretch_left': dict(n=2), 'stretch_right': dict(n=3)}
        r = fg.report(sim, {'squat': 3}, sig)
        self.assertEqual(r['squat']['count'], 9)
        self.assertEqual(r['squat']['depth_rate'], 75.0)
        self.assertEqual(r['squat']['in_range_rate'], 90.0)
        self.assertEqual(r['squat']['form_score'], 100.0)      # FITTORY 12/11: 기준 보통 = 100 (예전 백분위 80 = 85)
        self.assertEqual(r['jump_squat'], dict(count=5, shallow_fails=0, depth_rate=None, in_range_rate=None, form_score=None, scored_reps=0))
        self.assertEqual(r['crunch']['count'], 5)
        self.assertIsNone(r['crunch']['depth_rate'])
        self.assertEqual(r['crunch']['form_score'], 65.0)      # FITTORY 12/11: q0 ~ q50 가운데 (예전 백분위 27 = 42.5)
        self.assertNotIn('lunge', r)
        self.assertEqual(fg.form_score_pct('squat', 100), 100.0)   # FITTORY 12/11: 예전 눈금은 form_score_pct
        self.assertEqual(fg.form_score_pct('squat', 0), 0.0)
        self.assertEqual(fg.form_score_pct('lunge', 50), 85.0)
        self.assertIsNone(fg.form_score('jump_squat', 50))

    def test_recommend_rules(self):
        r = fg.recommend({}, {})
        self.assertEqual((r['action'], r['reason']), (None, 'no_data'))
        sim = {'squat': dict(n=10, pct_median=60.0), 'lunge': dict(n=5, pct_median=12.0), 'crunch': dict(n=2, pct_median=1.0)}
        r = fg.recommend(sim, {})
        self.assertEqual((r['action'], r['reason']), ('lunge', 'form'))      # 크런치는 2회뿐이라 후보가 아님
        r = fg.recommend(sim, {'squat': 6})
        self.assertEqual((r['action'], r['reason']), ('squat', 'shallow'))   # 얕아서 실패가 먼저
        r = fg.recommend({'squat': dict(n=10, pct_median=60.0), 'crunch': dict(n=8, pct_median=45.0)}, {})
        self.assertEqual((r['action'], r['reason']), ('crunch', 'ok'))
        self.assertTrue(r['message'])

    def test_model_lunge_counts_once_per_hip_cycle(self):
        g = self.g
        feed(g)
        g.on_rep = lambda *a: None
        g._lstreak = fg.LUNGE_NEED                                   # 모델이 런지라고 계속 보는 중이라고 치고
        self.assertEqual(g.model_lunge(0.02), 0)                     # 서 있음 → 안 셈
        self.assertNotEqual(g.model_lunge(0.20), 0)                  # 내려감 → 1회
        self.assertEqual(g.model_lunge(0.25), 0)                     # 같은 오르내림에서는 다시 안 셈
        self.assertEqual(g.model_lunge(0.02), 0)                     # 일어섬
        self.assertIn(g.model_lunge(0.20), (-1, 1))                  # 다음 오르내림 → 또 1회
        self.assertEqual(g.model_lunges, 2)
        self.assertIn('mlunge', {r['kind'] for r in self.rows()})

    def test_model_lunge_needs_the_model(self):
        g = self.g
        feed(g)
        g._lstreak = fg.LUNGE_NEED - 1                               # 모델이 아직 런지라고 확신하지 않음 (예: 스쿼트)
        self.assertEqual(g.model_lunge(0.30), 0)
        g.reset_lunge()
        self.assertEqual(g.model_lunge(0.30), 0)
        self.assertEqual(g.model_lunges, 0)

    def test_lunge_by_model_is_off_by_default(self):
        self.assertFalse(self.g.lunge_by_model)

    def test_score_without_reference(self):
        self.g.refs = {}
        feed(self.g)
        self.assertIsNone(self.g.score('squat', 0.5))

    def test_osc_only_when_asked(self):
        sent = []
        client = SimpleNamespace(send_message=lambda a, v: sent.append(a))
        feed(self.g)
        self.g.attach_osc(client); self.g.check('squat')
        self.assertEqual(sent, [])
        self.g.want_osc = True
        self.g.attach_osc(client); self.g.check('squat')
        self.assertEqual(sent, ['/jelly/model/signal'])


class WiringTest(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(VISION, 'runner_pose.py'), encoding='utf-8') as f:
            self.src = f.read()

    def test_gate_is_optional(self):
        self.assertIn('gate = ModelGate.from_env()', self.src)
        self.assertIn('gate = None', self.src)
        # 신호를 보내는 줄은 그대로 있어야 한다 (게이트가 없으면 지금과 같은 길)
        for addr in ('/jelly/squatdown', '/jelly/squatup', '/jelly/jumpsquat', '/jelly/lunge', '/jelly/lungefail', '/jelly/stretch'):
            self.assertIn(f"'{addr}'", self.src)

    def test_gate_calls(self):
        for call in ("gate.push(lms, w, h, time.time())", "gate.tick()", "gate.check('squat')", "gate.check('jumpsquat')",
                     "gate.check('lunge')", "gate.check('stretch_right' if cr_ev > 0 else 'stretch_left')", "gate.note_fail('squat')",
                     "gate.note_fail('lunge')", "gate.close()", "gate.model_lunge()", "gate.reset_lunge()", "gate.lunge_by_model"):
            self.assertIn(call, self.src)

    def test_python311_syntax(self):
        for name in ('runner_pose.py', 'fittory_gate.py', 'model_log_report.py'):
            with open(os.path.join(VISION, name), encoding='utf-8') as f:
                ast.parse(f.read(), feature_version=(3, 11))


if __name__ == '__main__':
    unittest.main()
