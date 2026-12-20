"""Fittory 모델 확인(게이트) v6 — 규칙이 낸 신호를 학습 모델이 옆에서 같이 보고 기록한다. 끝나면 유사도와 추천을 남긴다.

runner_pose.py 옆(Tools/vision)에 두고 쓴다. numpy 만 필요 (torch · onnxruntime · 추가 설치 없음).
환경 변수 JELLY_MODEL_GATE=1 일 때만 켜진다. 꺼져 있으면 runner_pose.py 는 이 파일을 건드리지 않는다.

모델: 동작 7종 (other / squat / jump_squat / lunge / side_lunge / crunch_left / crunch_right), 최근 1.5초의 12관절.
  crunch = 서서 한쪽 무릎을 들고 팔꿈치를 무릎으로 (같은 쪽 · 반대쪽 팔꿈치 모두). 쪽 = 든 무릎 쪽.
  옛 옆구리 기울이기는 게임에서 빠져서 other 로 배웠다.
하는 일
 ① 기록: 규칙이 신호(스쿼트 · 점프 스쿼트 · 런지 · 크런치)를 낼 때마다, 그리고 0.2초마다 모델의 판단을 model_log.csv 에 남긴다
    → model_log_report.py 가 이 기록으로 정확도 · F1 · 혼동표를 낸다.
 ② 막기 (선택): 규칙 신호와 모델 판단이 "다른 운동"으로 확실히 어긋나면 (VETO_P 이상) 그 신호를 보내지 않는다.
    기본은 아무것도 막지 않는다. JELLY_MODEL_GATE_ACTIONS=squat 처럼 켠다 (스쿼트 ↔ 런지만 공개 영상으로 검증함, v5 모델 때).
 ③ 유사도 (참고 점수): 1회가 끝날 때마다 그 1회를 기준 동작과 코사인 유사도로 비교한다. runner_pose 가 불러 줄 필요 없이
    이 파일이 1회를 스스로 찾는다 (아래 "1회 찾기"). 동작 = squat / lunge / side_lunge / crunch.
    similarity = 코사인 유사도 (좌우를 뒤집은 것과도 비교해 큰 쪽 — 어느 발 · 어느 무릎이든 같은 기준으로 본다),
    similarity_pct = 기준을 만든 동작들 가운데 이 값보다 낮은 비율(%) — 50 이면 기준 동작들의 보통 수준.
    "자세가 바른가" 가 아니라 "기준 동작들의 평균과 얼마나 닮았나" 다. 정면 카메라에서만 의미가 있다. 검증 수치는 MODEL_GATE_V6.md.
 ④ 요약 · 추천: 동작별 횟수 · 유사도 · 얕아서 실패한 횟수와, 그것으로 고른 "더 연습할 동작" 한 가지를 model_summary json 에 남긴다
    (recommend()). 결과 화면용으로 동작마다 값 세 가지 (깊이 달성률 · 기준 범위 비율 · 자세 점수) 도 같이 남긴다 (report()). 언리얼 Play 를 끄면 파이썬이 바로 죽을 수 있으므로 1초에 한 번까지 파일을 고쳐 쓴다.
 ⑤ (선택) 언리얼로 보내기: JELLY_MODEL_OSC=1 이면 /jelly/model/signal [신호 이름, 모델이 본 동작, 확률, 일치 1/0],
    /jelly/model/similarity [동작, 유사도, 백분위], /jelly/model/recommend [동작, 이유, 백분위 중앙값(없으면 -1)],
    /jelly/model/report [동작, 횟수, 깊이 달성률, 기준 범위 비율, 자세 점수] (값이 없으면 -1, 바뀔 때마다) 를 보낸다.
    언리얼 쪽 받는 노드는 아직 없다.
 (Fittory 가 더함, 2026-12-09 결과 화면 — 기본 동작은 그대로, 더한 줄은 # FITTORY)
    reset()                 이번 판 숫자 (신호 · 유사도 · 실패 · 감지 · 보낸 값) 를 처음 상태로. 언리얼이 판을 시작할 때 부른다 (jellygym/modelctl.py)
    1초 제한으로 못 보낸 요약은 tick() 이 1초가 지나면 다시 보낸다 (판의 마지막 점수가 남지 않게)
    crunch_rule_only=True   무릎 1회 안에 규칙의 오블리크 신호 (check('stretch_*')) 가 있을 때만 crunch 로 채점 (크로스 크런치 제외)
 ⑥ 관절 기록: model_log 옆에 model_pose csv (프레임마다 12관절 화면 좌표, 영상은 저장하지 않음, 최대 30분). JELLY_MODEL_POSE=0 이면 안 남김.
 ⑦ (선택) 런지를 모델로 세기: JELLY_MODEL_LUNGE=1. 엉덩이 오르내림 한 번 안에서 모델이 런지라고 LUNGE_P_ON 이상으로
    LUNGE_NEED 번(0.2초 간격) 연속 보면 1회. v5 모델 · runner_pose 의 깊이로 맞춘 값이라 v6 에서는 다시 확인해야 한다 (미검증).
모델이 판단 못 함 · 관절이 안 보임 · 오류일 때는 항상 통과 = 지금 게임과 같다.

1회 찾기 (이 파일이 스스로, 프레임마다)
  서 있는 엉덩이 높이 = 최근 8초 엉덩이 Y 의 아래 15% 값, 다리 길이 = 그때의 엉덩이 ~ 발목. (캘리브레이션 값을 받지 않는다)
  엉덩이 1회: 깊이 (내려감 / 다리 길이) 가 CYC_D_ON 을 넘으면 시작, CYC_D_OFF 아래로 돌아오면 끝.
     그 사이 모델이 가장 많이 본 동작이 squat / lunge / side_lunge 면 그 기준과 비교한다 (jump_squat · other 는 점수 없음).
  무릎 1회: 두 무릎 높이 차이가 KNEE_ON 을 넘으면 시작, KNEE_OFF 아래면 끝, 가장 클 때 KNEE_PEAK 이상, 엉덩이는 안 내려감,
     그 사이 모델이 크런치라고 봄 → crunch 기준과 비교한다.

환경 변수
  JELLY_MODEL_GATE=1                 켜기 (없으면 꺼짐)
  JELLY_MODEL_GATE_ACTIONS=none      막을 신호 (쉼표로: squat,jumpsquat,lunge,stretch / none = 기록만). 기본 none
  JELLY_MODEL_OSC=1                  모델 판단 · 유사도 · 추천을 언리얼로도 보낸다. 기본 꺼짐
  JELLY_MODEL_LUNGE=1                런지 횟수를 모델로 센다 (위 ⑦). 기본 꺼짐 = 규칙이 센다
  JELLY_GT=squat                     평가용: 이번 실행에서 실제로 하는 동작 (squat / jump_squat / lunge / side_lunge / crunch_left / crunch_right / other)

  gate = ModelGate.from_env()                 # 꺼져 있거나 가중치가 없으면 None
  gate.push(lms, w, h, time.time())           # 매 프레임 (lms = MediaPipe pose_landmarks[0] 또는 None)
  gate.tick()                                 # 매 프레임 (0.2초마다만 실제로 돈다)
  if gate.check('squat'): ...                 # 규칙이 신호를 내려는 순간. True = 보내지 않는다
                                              # 신호 이름: squat / jumpsquat / lunge / stretch_left / stretch_right (크런치, 화면 왼쪽 = -1)
  gate.note_fail('squat')                     # 규칙이 얕다고 실패 처리한 순간 (squat / lunge)
  gate.close()                                # 끝날 때
"""
import math
import os
from collections import deque

import numpy as np

CLASSES = ['other', 'squat', 'jump_squat', 'lunge', 'side_lunge', 'crunch_left', 'crunch_right']
MP_JOINTS = (11, 12, 23, 24, 25, 26, 27, 28, 13, 14, 15, 16)   # LS RS LH RH LK RK LA RA LE RE LW RW
MIRROR_PERM = (1, 0, 3, 2, 5, 4, 7, 6, 9, 8, 11, 10)
WINDOW_SEC = 1.5     # 모델이 보는 길이 (학습과 같음)
VETO_P = 0.7         # p(lunge) 가 이 이상이면 스쿼트 신호를 막는다 (검증 사람 2명으로 정함, README)
VIS_MIN = 0.5
WEIGHTS = 'fittory_gate_v6cnn.npz'
REF_FILE = 'fittory_refs_v6.npz'   # 유사도 기준 동작 4종 (없으면 유사도만 건너뜀)
SCORED = ('squat', 'lunge', 'side_lunge', 'crunch')
KO = {'squat': '스쿼트', 'lunge': '런지', 'side_lunge': '사이드 런지', 'crunch': '크런치'}
CYC_D_ON, CYC_D_OFF = 0.10, 0.07     # 엉덩이 1회: 깊이 시작 · 끝
KNEE_ON, KNEE_OFF, KNEE_PEAK = 0.15, 0.10, 0.25   # 무릎 1회: 두 무릎 높이 차이 / 다리 길이
CYC_MIN_SEC, CYC_MAX_SEC = 0.4, 7.0  # 1회 길이가 이 밖이면 버린다
BASE_PCT = 15                        # 서 있는 엉덩이 높이 = 최근 8초 엉덩이 Y 의 아래 이 % 값
VOTE_P = 0.5                         # 1회 안에서 모델이 이 이상으로 본 동작만 센다
# 추천 기준 (내가 정한 기본값, 게임 기록으로 맞춘 값이 아니다)
REC_MIN_REPS = 3       # 이만큼은 해야 그 동작을 추천 후보로 본다
REC_FAIL_RATE = 0.3    # 얕아서 실패한 비율이 이 이상이면 '깊이' 로 추천
REC_LOW_PCT = 30       # 유사도 백분위 중앙값이 이 아래면 '자세' 로 추천
# 결과 화면용 (report()). 처음 보는 '바른 동작' 의 백분위 중앙값 (공개 영상, MODEL_GATE_V6.md) — 이 값이 SCORE_GOOD 점이 되게 눈금을 맞춘다
GOOD_PCT = {'squat': 80.0, 'lunge': 50.0, 'crunch': 54.0, 'side_lunge': 37.0}
SCORE_GOOD = 85.0
# FITTORY 12/11: 자세 점수 눈금 (사용자 '더 유하게' → '중간'). 유사도 (코사인) 중앙값 → 점수: 기준 동작 중 가장 덜 닮은 것 (q0) = FORM_FLOOR,
# 기준 동작의 보통 (q50) = 100, q0 아래는 0.15 만큼 내려가면 0. 값 = fittory_refs_v6.npz 의 <동작>_quantiles [0] · [50] (test_gate_report 가 지킴).
# 예전 눈금 (백분위 → GOOD_PCT 가 85점) 은 form_score_pct() 로 남김. 게임 웹캠에선 기준 스쿼트 5번째 (0.88) 에도 못 미쳐 4점이 나왔음 (HANDOFF 56장)
FORM_SIM = {'squat': (0.7156, 0.9617), 'lunge': (0.8143, 0.9758), 'crunch': (0.8286, 0.9574), 'side_lunge': (0.6651, 0.9492)}  # FITTORY
FORM_FLOOR = 30.0  # FITTORY
LONG_SEC = 8.0       # 유사도용으로 관절을 보관하는 길이 (1회가 이보다 길면 점수 없음)
LUNGE_P_ON, LUNGE_NEED = 0.6, 3      # 모델 런지 확률 · 연속 횟수 (검증 사람 2명으로 정함)
LUNGE_D_ON, LUNGE_D_OFF = 0.10, 0.07 # 엉덩이 깊이 (내려감 / 다리 길이): 1회 시작 · 끝
POSE_MAX_SEC = 1800.0   # 관절 기록 최대 길이
REP_LEAD = 0.2       # 1회 시작 시각보다 이만큼 앞에서부터 본다 (기준을 만들 때와 같음)
TICK_SEC = 0.2       # 이 간격으로 모델 판단을 기록한다
DETECT_P, DETECT_NEED = 0.6, 3   # 모델 단독 감지: 같은 동작이 DETECT_P 이상으로 DETECT_NEED 번 연속 (0.6초)
# 규칙 신호 이름 → 모델이 이 동작이라고 보면 "일치" / 이 동작이라고 확신하면 "다른 운동" (막을 대상)
AGREE = {'squat': ('squat', 'jump_squat'), 'jumpsquat': ('jump_squat', 'squat'), 'lunge': ('lunge',),
         'stretch_left': ('crunch_left',), 'stretch_right': ('crunch_right',)}
CONFLICT = {'squat': ('lunge', 'side_lunge'), 'jumpsquat': ('lunge', 'side_lunge'), 'lunge': ('squat', 'jump_squat', 'side_lunge'),
            'stretch_left': ('squat', 'jump_squat', 'lunge', 'side_lunge', 'crunch_right'),
            'stretch_right': ('squat', 'jump_squat', 'lunge', 'side_lunge', 'crunch_left')}
_erf = np.vectorize(math.erf, otypes=[np.float32])


def _gelu(x):
    return x * 0.5 * (1.0 + _erf(x / math.sqrt(2.0)))


def _conv1d(x, w, b):
    """x (C,T), w (O,C,K), same padding."""
    k = w.shape[2]
    xp = np.pad(x, ((0, 0), (k // 2, k // 2)))
    win = np.lib.stride_tricks.sliding_window_view(xp, k, axis=1)      # C,T,K
    return np.einsum('ctk,ock->ot', win, w, optimize=True) + b[:, None]


class Net:
    def __init__(self, path):
        z = np.load(path)
        if list(z['classes']) != CLASSES:
            raise ValueError('class list mismatch')
        self.p = {k: z[k].astype(np.float32) for k in z.files if k != 'classes'}

    def probabilities(self, x48x24):
        p = self.p
        z = np.asarray(x48x24, np.float32).T
        for i in (0, 2, 5):
            z = _gelu(_conv1d(z, p[f'encoder.{i}.weight'], p[f'encoder.{i}.bias']))
        f = np.concatenate((z.mean(1), z.max(1), z[:, -1]))
        h = _gelu(p['action.0.weight'] @ f + p['action.0.bias'])
        o = p['action.3.weight'] @ h + p['action.3.bias']
        e = np.exp(o - o.max())
        return dict(zip(CLASSES, (e / e.sum()).tolist()))


def _hang(xy, sh, e, w):
    axis = xy[:, 2:4].mean(1) - xy[:, :2].mean(1)
    torso = np.linalg.norm(axis, axis=-1, keepdims=True) + 1e-6
    down = axis / torso
    xy[:, e] = xy[:, sh] + down * torso * .45
    xy[:, w] = xy[:, sh] + down * torso * .9
    return xy


def window_px(c, ok):
    """c (T,12,2) 픽셀, ok (T,12) bool -> (T',12,2). 핵심 8관절이 부족하면 ValueError. (jellygym.arm_tolerant 와 같은 규칙)"""
    core = ok[:, :8].all(1)
    ids = np.flatnonzero(core)
    if len(ids) < 8 or core.mean() < .8 or np.diff(ids, prepend=ids[0]).max() > 8:
        raise ValueError('insufficient core tracking')
    xy = c.astype(np.float32).copy()
    t = np.arange(len(c))
    for j in range(8):
        for d in range(2):
            xy[:, j, d] = np.interp(t, ids, xy[ids, j, d])
    for sh, e, w in ((0, 8, 10), (1, 9, 11)):
        seen = ok[:, e] & ok[:, w]
        if seen.mean() >= .5:
            sid = np.flatnonzero(seen)
            for j in (e, w):
                for d in range(2):
                    xy[:, j, d] = np.interp(t, sid, xy[sid, j, d])
        else:
            xy = _hang(xy, sh, e, w)
    return xy[ids[0]:ids[-1] + 1]


def preprocess(xy):
    """(T,12,2) 픽셀 -> (48,24). 구간 가운데 골반 기준, 몸통 길이로 나눔."""
    xy = np.asarray(xy, np.float32)
    if len(xy) < 8 or not np.isfinite(xy).all():
        raise ValueError('too short')
    hip = xy[:, 2:4].mean(1)
    scale = float(np.median(np.linalg.norm(xy[:, :2].mean(1) - hip, axis=1)))
    if scale < 1e-6:
        raise ValueError('degenerate torso')
    c = (xy - np.median(hip, axis=0)[None, None]) / scale
    q = np.linspace(0, len(xy) - 1, 48)
    lo = np.floor(q).astype(int)
    hi = np.minimum(lo + 1, len(xy) - 1)
    w = (q - lo).astype(np.float32)[:, None, None]
    out = c[lo] * (1 - w) + c[hi] * w
    if np.abs(out).max() > 20:
        raise ValueError('implausible coordinates')
    return out.reshape(48, 24)


def mirror_vec(v):
    """(1152,) 전처리된 1회를 좌우로 뒤집는다 (관절 이름 바꾸고 x 부호 반대)."""
    a = np.asarray(v, np.float32).reshape(48, 12, 2)[:, list(MIRROR_PERM)].copy()
    a[:, :, 0] *= -1
    return a.ravel()


def cosine(v, ref):
    """좌우를 뒤집은 것과도 비교해 큰 쪽."""
    n = np.linalg.norm(v) * np.linalg.norm(ref) + 1e-9
    return float(max(v @ ref, mirror_vec(v) @ ref) / n)


def recommend(similarity, fails):
    """요약 숫자 → 더 연습할 동작 한 가지. similarity: {동작: {n, pct_median}}, fails: {squat/lunge: 얕아서 실패한 횟수}.
    순서: ① 얕아서 실패한 비율이 높은 동작 ② 기준 동작과 가장 덜 닮은 동작 ③ 없으면 '고르게 했음'.
    REC_* 기준은 기본값이다 (게임 기록으로 맞춘 값이 아님). 유사도는 정면 카메라에서만 믿을 수 있다."""
    per = {}
    for a in SCORED:
        s = similarity.get(a) or {}
        n, f = int(s.get('n', 0)), int(fails.get(a, 0))
        if n + f:
            per[a] = dict(reps=n, shallow_fails=f, fail_rate=round(f / (n + f), 2), pct_median=s.get('pct_median'))
    out = dict(action=None, reason='no_data', pct_median=None, message='아직 기록된 동작이 부족해서 추천할 수 없어요.', per_action=per)
    deep = [(v['fail_rate'], a) for a, v in per.items() if v['reps'] + v['shallow_fails'] >= REC_MIN_REPS and v['fail_rate'] >= REC_FAIL_RATE]
    form = [(v['pct_median'], a) for a, v in per.items() if v['reps'] >= REC_MIN_REPS and v['pct_median'] is not None]
    if deep:
        r, a = max(deep)
        out.update(action=a, reason='shallow', pct_median=per[a]['pct_median'],
                   message=f"{KO[a]}를 더 깊이 내려가 보세요. {per[a]['reps'] + per[a]['shallow_fails']}번 중 {per[a]['shallow_fails']}번이 얕았어요.")
    elif form:
        p, a = min(form)
        if p < REC_LOW_PCT:
            out.update(action=a, reason='form', pct_median=p,
                       message=f"{KO[a]}를 조금 더 연습해 보세요. 기준 동작과 닮은 정도가 가장 낮았어요 (기준 동작 100개 중 아래에서 {p:.0f}번째 수준).")
        elif len(form) == 1:
            out.update(action=a, reason='ok', pct_median=p,
                       message=f"{KO[a]}를 기준 동작과 비슷하게 했어요 (기준 동작 100개 중 아래에서 {p:.0f}번째 수준).")
        else:
            out.update(action=a, reason='ok', pct_median=p,
                       message=f"고르게 잘했어요. 굳이 하나를 고르면 {KO[a]}예요 (기준 동작 100개 중 아래에서 {p:.0f}번째 수준).")
    return out


def form_score_pct(action, pct):  # FITTORY: 12/11 까지의 form_score (이름만 바뀜)
    """백분위 (동작마다 눈금이 다름) → 0~100 자세 점수. 바르게 한 사람의 보통 수준이 SCORE_GOOD 이 되게 꺾은선으로 옮긴다.
    공개 영상으로만 맞춘 눈금이다 (게임 기록으로 맞춘 값이 아님)."""
    g = GOOD_PCT.get(action)
    if g is None or pct is None:
        return None
    pct = min(100.0, max(0.0, float(pct)))
    v = SCORE_GOOD * pct / g if pct <= g else SCORE_GOOD + (100.0 - SCORE_GOOD) * (pct - g) / (100.0 - g)
    return round(v, 1)


def form_score(action, sim):  # FITTORY 12/11
    """유사도 (코사인, 보통 중앙값) → 0~100 자세 점수. FORM_SIM 의 (가장 덜 닮은 기준 동작, 기준 동작의 보통) 을 (FORM_FLOOR, 100) 으로 곧게 잇는다.
    가장 덜 닮은 기준 동작보다 낮으면 0.15 아래에서 0. 기준이 없거나 값이 없으면 None."""
    r = FORM_SIM.get(action)
    if r is None or sim is None:
        return None
    lo, hi = r
    sim = float(sim)
    if sim >= lo:
        v = FORM_FLOOR + (100.0 - FORM_FLOOR) * min(1.0, (sim - lo) / (hi - lo))
    else:
        v = FORM_FLOOR * max(0.0, 1.0 - (lo - sim) / 0.15)
    return round(v, 1)


def report(similarity, fails, signals):
    """결과 화면 (동작 리포트) 에 넣을 수 있는 값 세 가지를 동작마다 모두 낸다 — 어느 것을 보여 줄지는 화면 쪽에서 고른다.
      count          규칙이 센 횟수 (크런치 = 왼쪽 + 오른쪽). 규칙 신호가 없으면 유사도가 난 횟수
      depth_rate     깊이 달성률 % = 센 횟수 / (센 횟수 + 얕아서 안 센 횟수). 스쿼트 · 런지만 (규칙이 얕음을 알려 주는 동작)
      in_range_rate  기준 범위 비율 % = 유사도가 난 횟수 중 기준 동작의 아래 10% 보다 닮은 횟수
      form_score     자세 점수 0~100 = 유사도 중앙값을 동작별 눈금으로 옮긴 값 (form_score(), FITTORY 12/11 — 예전엔 백분위 중앙값)
    값이 없으면 None. jump_squat 는 유사도 기준이 없어 count 만 있다. 유사도 값은 정면 카메라에서만 의미가 있다."""
    sig = lambda k: int((signals.get(k) or {}).get('n', 0))
    counts = dict(squat=sig('squat'), jump_squat=sig('jumpsquat'), lunge=sig('lunge'), side_lunge=0,
                  crunch=sig('stretch_left') + sig('stretch_right'))
    out = {}
    for a in ('squat', 'jump_squat', 'lunge', 'side_lunge', 'crunch'):
        s = similarity.get(a) or {}
        n, f = int(s.get('n', 0)), int(fails.get(a, 0))
        c = counts[a] or n
        if not (c or f):
            continue
        out[a] = dict(count=c, shallow_fails=f,
                      depth_rate=round(100.0 * c / (c + f), 1) if a in ('squat', 'lunge') and c + f else None,
                      in_range_rate=round(100.0 * s['above_pct10'] / n, 1) if n and 'above_pct10' in s else None,
                      form_score=form_score(a, s.get('median')) if n else None, scored_reps=n)  # FITTORY 12/11: 유사도 중앙값 (예전 백분위)
    return out


class ModelGate:
    def __init__(self, weights, mirrored=True, window=WINDOW_SEC, veto_p=VETO_P):
        self.net = Net(weights)
        self.mirrored, self.window, self.veto_p = mirrored, window, veto_p
        self.buf = deque()            # (time, (12,3) x_px y_px ok)
        self.long = deque()           # 같은 내용을 LONG_SEC 동안 (유사도용)
        self.refs = {}
        self.last_score = None        # (similarity, pct)
        self.want_osc = False
        self.lunge_by_model = False   # JELLY_MODEL_LUNGE=1
        self.model_lunges = 0
        self._lstreak = 0             # p(lunge) >= LUNGE_P_ON 이 이어진 tick 수
        self._lcycle = False          # 엉덩이가 내려가 있는 중
        self._ldone = False           # 이번 오르내림에서 이미 셌다
        self.last = None              # 마지막 확률 (디버그 표시용)
        self.vetoes = 0
        self.veto_actions = set()      # 막을 신호 (stretch = 좌우 모두). 비어 있으면 기록만
        self.stats = {}                # 신호별 {n, model_agree, model_other, no_judgment, blocked}
        self.sims = {}                 # 동작별 유사도 목록
        self.detects = {}              # 모델 단독 감지 횟수
        self._log_path = None
        self.fails = {}                # 규칙이 '얕음' 으로 실패 처리한 횟수 (squat / lunge)
        self.osc = None                # JELLY_MODEL_OSC=1 일 때 runner_pose 가 넣어 준다
        self._sum_at = -1e9
        self.pose = None               # 관절 기록 파일
        self._t0 = None                # 기록 시각의 0점 = 첫 프레임 (model_log 와 model_pose 가 같은 시계)
        self.gt = ''
        self.log = None
        self._next_tick = 0.0
        self._streak = (None, 0)       # 모델 단독 감지 (동작, 연속 횟수)
        self._now = 0.0
        self._base = self._leg = None  # 서 있는 엉덩이 Y (px) · 다리 길이 (px), tick 마다 다시 잰다
        self._hip = None               # 엉덩이 1회 진행 중: [시작 시각, 가장 깊은 값]
        self._knee = None              # 무릎 1회 진행 중: [시작 시각, 가장 큰 높이 차이, 그동안 가장 깊은 엉덩이 값]
        self._votes = deque()          # (시각, 모델이 본 동작, 확률, 크런치 확률 합)
        self._lost_at = None
        self._depth = 0.0
        self._rec_sent = None
        self._rep_sent = {}
        self.on_rep = None             # 기준을 만들 때만 쓴다: f(kind, t0, t1) 이 있으면 점수 대신 그걸 부른다
        self.crunch_rule_only = False  # FITTORY: True = 오블리크 신호가 있는 무릎 1회만 crunch 로 채점
        self._obl_t = []               # FITTORY: 규칙 오블리크 신호 (check('stretch_*')) 시각
        self._sum_pending = False      # FITTORY: 1초 제한으로 못 쓴 요약이 있다 (tick 이 다시 부름)

    @classmethod
    def from_env(cls):
        """JELLY_MODEL_GATE=1 이고 가중치를 읽을 수 있으면 게이트, 아니면 None (= 지금 게임 그대로)."""
        if os.environ.get('JELLY_MODEL_GATE') != '1':
            return None
        try:
            here = os.path.dirname(os.path.abspath(__file__))
            g = cls(os.path.join(here, WEIGHTS))
            acts = os.environ.get('JELLY_MODEL_GATE_ACTIONS', 'none').replace(' ', '').lower()
            g.veto_actions = set() if acts == 'none' else set(acts.split(','))
            g.gt = os.environ.get('JELLY_GT', '').strip()
            g.open_log(os.environ.get('JELLY_CONTROL_DIR') or os.path.join(here, 'model_logs'))
            g.load_refs(here)
            g.want_osc = os.environ.get('JELLY_MODEL_OSC') == '1'
            g.lunge_by_model = os.environ.get('JELLY_MODEL_LUNGE') == '1'
            print(f'MODEL GATE ON  block={sorted(g.veto_actions) or "none"}  lunge={"model" if g.lunge_by_model else "rule"}  gt={g.gt or "-"}', flush=True)
            return g
        except Exception as e:                       # 가중치 없음 · 깨짐 → 게임은 그대로 돈다
            print(f'MODEL GATE OFF ({e})')
            return None

    def push_row(self, row, w, h, now):
        """row: (33,4) x y z visibility (0~1 정규화) 또는 None."""
        if row is None:
            j = np.zeros((12, 3), np.float32)
        else:
            r = np.asarray(row, np.float32)[list(MP_JOINTS)]
            ok = np.isfinite(r).all(1) & (r[:, 3] >= VIS_MIN) & (r[:, :2] >= 0).all(1) & (r[:, :2] <= 1).all(1)
            j = np.column_stack((np.nan_to_num(r[:, 0]) * w, np.nan_to_num(r[:, 1]) * h, ok)).astype(np.float32)
        if self._t0 is None:
            self._t0 = now
        self.buf.append((now, j))
        self.long.append((now, j))
        if self.pose is not None:
            try:
                if now - self._t0 <= POSE_MAX_SEC:
                    self.pose.write(f'{now - self._t0:.3f},{w},{h},{int(self.mirrored)},{self.gt},'
                                    + ','.join(f'{a:.1f},{b:.1f},{int(c)}' for a, b, c in j) + '\n')
                    if len(self.long) % 20 == 0:
                        self.pose.flush()
            except (OSError, ValueError):
                self.pose = None
        while self.buf and now - self.buf[0][0] > self.window:
            self.buf.popleft()
        while self.long and now - self.long[0][0] > LONG_SEC:
            self.long.popleft()
        self._wh = (w, h)
        self._cycles(now, j)

    def push(self, lms, w, h, now):
        """lms: MediaPipe pose_landmarks[0] (33개, .x .y .visibility) 또는 None."""
        if not lms:
            return self.push_row(None, w, h, now)
        self.push_row([(p.x, p.y, 0.0, 1.0 if getattr(p, 'visibility', None) is None else p.visibility)
                       for p in lms], w, h, now)

    def probabilities(self):
        """최근 window 초의 확률 dict, 판단할 수 없으면 None."""
        try:
            if len(self.buf) < 8 or self.buf[-1][0] - self.buf[0][0] < self.window * .6:
                return None
            a = np.stack([j for _, j in self.buf])
            xy = window_px(a[:, :, :2], a[:, :, 2] > .5)
            if self.mirrored:                        # 거울 화면(cv2.flip) → 실제 사람 기준으로 되돌린다
                xy = xy[:, list(MIRROR_PERM)]
                xy[:, :, 0] = self._wh[0] - xy[:, :, 0]
            self.last = self.net.probabilities(preprocess(xy))
            return self.last
        except Exception:
            return None

    # ---------------- 기록 ----------------
    def open_log(self, folder, name=None):
        """folder/model_log(_시각).csv 를 연다. 못 열면 기록 없이 계속 돈다."""
        try:
            import time as _t
            os.makedirs(folder, exist_ok=True)
            name = name or ('model_log.csv' if os.environ.get('JELLY_CONTROL_DIR') else _t.strftime('model_log_%Y%m%d_%H%M%S.csv'))
            self._log_path = os.path.join(folder, name)
            self.log = open(self._log_path, 'w', encoding='utf-8', newline='')
            self.log.write('t,kind,event,gt,model_top,p_top,blocked,' + ','.join('p_' + c for c in CLASSES) + ',similarity,similarity_pct\n')
            if os.environ.get('JELLY_MODEL_POSE', '1') != '0':
                self.pose = open(self._log_path.replace('model_log', 'model_pose'), 'w', encoding='utf-8', newline='')
                self.pose.write('t,w,h,mirrored,gt,' + ','.join(f'{c}{i}' for i in range(12) for c in ('x', 'y', 'ok')) + '\n')
        except OSError as e:
            self.log = None
            print(f'[model gate] cannot open log: {e}', flush=True)

    def _write(self, kind, event, p, blocked=0, sim=None):
        if self.log is None:
            return
        try:
            if self._t0 is None:
                self._t0 = self._now
            if p is None:
                row = ['', ''] + [str(blocked)] + [''] * len(CLASSES)
            else:
                top = max(p, key=p.get)
                row = [top, f'{p[top]:.3f}', str(blocked)] + [f'{p[c]:.3f}' for c in CLASSES]
            row += ['', ''] if sim is None else [f'{sim[0]:.4f}', f'{sim[1]:.0f}']
            self.log.write(','.join([f'{self._now - self._t0:.2f}', kind, event, self.gt] + row) + '\n')
            self.log.flush()
        except (OSError, ValueError):
            self.log = None

    def summary(self):
        """이번 실행 요약 (dict). 횟수는 '규칙이 신호를 낸 횟수' 다 — 언리얼이 미션 성공으로 센 횟수가 아니다."""
        out = dict(gt=self.gt, blocking=sorted(self.veto_actions), lunge_counted_by='model' if self.lunge_by_model else 'rule',
                   model_lunges=self.model_lunges, signals=self.stats, rule_shallow_fails=self.fails,
                   model_only_detections=self.detects, similarity={})
        for k, v in self.sims.items():
            a = sorted(x for x, _ in v); b = sorted(y for _, y in v)
            out['similarity'][k] = dict(n=len(v), median=round(a[len(a) // 2], 3), min=round(a[0], 3), max=round(a[-1], 3),
                                        pct_median=round(b[len(b) // 2], 1), above_pct10=sum(y >= 10 for y in b))
        out['recommendation'] = recommend(out['similarity'], self.fails)
        out['report'] = report(out['similarity'], self.fails, self.stats)
        return out

    def attach_osc(self, client):
        """runner_pose 의 OSC 클라이언트. JELLY_MODEL_OSC=1 일 때만 쓴다."""
        self.osc = client if self.want_osc else None

    def _send(self, addr, args):
        if self.osc is not None:
            try:
                self.osc.send_message(addr, args)
            except Exception:
                self.osc = None

    def _save_summary(self, force=False):
        if not self._log_path:
            return
        if not force and self._now - self._sum_at < 1.0:
            self._sum_pending = True                 # FITTORY: tick 이 1초 뒤에 다시 부른다
            return
        self._sum_pending = False                    # FITTORY
        self._sum_at = self._now
        try:
            import json
            tmp = self._log_path.replace('model_log', 'model_summary')[:-4] + '.json'
            with open(tmp + '.tmp', 'w', encoding='utf-8') as f:
                json.dump(self.summary(), f, indent=1, ensure_ascii=False)
            os.replace(tmp + '.tmp', tmp)
            sm = self.summary()
            for a, v in sm['report'].items():
                row = [a, int(v['count'])] + [float(-1 if v[k] is None else v[k]) for k in ('depth_rate', 'in_range_rate', 'form_score')]
                if self._rep_sent.get(a) != row:
                    self._rep_sent[a] = row
                    self._send('/jelly/model/report', row)
            r = sm['recommendation']
            key = (r['action'], r['reason'])
            if r['action'] and key != self._rec_sent:
                self._rec_sent = key
                self._send('/jelly/model/recommend', [r['action'], r['reason'], float(-1 if r['pct_median'] is None else r['pct_median'])])
        except Exception:
            pass

    def reset(self):  # FITTORY
        """이번 판 숫자를 처음 상태로 (언리얼이 판을 시작할 때, jellygym/modelctl.py). 모델 · 기준 · 관절 버퍼 · 기록 파일은 그대로."""
        if self.buf:
            self._now = self.buf[-1][0]
        self.stats, self.sims, self.detects, self.fails = {}, {}, {}, {}
        self.vetoes = self.model_lunges = 0
        self.last_score = None
        self._rep_sent, self._rec_sent = {}, None
        self._hip = self._knee = None
        self._obl_t = []
        self._sum_pending = False
        self._write('reset', '', None)
        self._save_summary(force=True)

    def note_fail(self, name):
        """규칙이 '얕음' 으로 실패 처리한 순간 (squat / lunge). 기록 · 요약용."""
        if self.buf:
            self._now = self.buf[-1][0]
        self.fails[name] = self.fails.get(name, 0) + 1
        self._write('fail', name, self.probabilities())
        self._save_summary()

    def close(self):
        """기록을 닫고 요약을 찍는다 (model_log 옆에 model_summary json)."""
        try:
            s = self.summary()
            self._save_summary(force=True)
            print('---- MODEL SUMMARY ----')
            for e, c in s['signals'].items():
                print(f"{e:<14} 규칙 신호 {c['n']}회 / 모델도 같은 동작 {c['model_agree']} / 다른 동작 {c['model_other']} / 판단 못 함 {c['no_judgment']} / 막음 {c['blocked']}")
            for k, d in s['similarity'].items():
                print(f"{k} 유사도: {d['n']}회, 중앙값 {d['median']:.3f} (백분위 {d['pct_median']:.0f}), 최저 {d['min']:.3f}")
            if self.lunge_by_model:
                print(f'모델이 센 런지: {self.model_lunges}회')
            print('추천:', s['recommendation']['message'])
            for k, n in s['rule_shallow_fails'].items():
                print(f'{k} 얕아서 실패: {n}회')
        except Exception as e:
            print(f'[model gate] summary failed: {e}', flush=True)
        if self.log is not None:
            self.log.close()
            self.log = None
        if self.pose is not None:
            self.pose.close()
            self.pose = None

    # ---------------- 판단 ----------------
    def tick(self):
        """매 프레임 불러도 된다. TICK_SEC 마다 모델 판단을 기록하고, 모델 단독 감지(연속 DETECT_NEED 번)를 'detect' 줄로 남긴다."""
        if not self.buf:
            return
        self._now = self.buf[-1][0]
        if self._now < self._next_tick:
            return
        self._next_tick = self._now + TICK_SEC
        if self._sum_pending and self._now - self._sum_at >= 1.0:   # FITTORY: 못 보낸 마지막 값
            self._save_summary()
        p = self.probabilities()
        self._lstreak = self._lstreak + 1 if (p is not None and p['lunge'] >= LUNGE_P_ON) else 0
        self._write('tick', '', p)
        self._measure_base()
        top = max(p, key=p.get) if p else None
        if p:
            self._votes.append((self._now, top, p[top], p['crunch_left'] + p['crunch_right']))
        while self._votes and self._now - self._votes[0][0] > LONG_SEC + 2:
            self._votes.popleft()
        if top is None or top == 'other' or p[top] < DETECT_P:
            self._streak = (None, 0)
            return
        n = self._streak[1] + 1 if self._streak[0] == top else 1
        self._streak = (top, n)
        if n == DETECT_NEED:                      # 같은 동작이 이어지는 동안 한 번만
            self.detects[top] = self.detects.get(top, 0) + 1
            self._write('detect', top, p)

    def check(self, event):
        """규칙이 신호를 내려는 순간에 부른다. event: squat / jumpsquat / lunge / stretch_left / stretch_right.
        True = 모델이 다른 운동이라고 확신 → 그 신호를 보내지 않는다. 항상 한 줄 기록한다."""
        if self.buf:
            self._now = self.buf[-1][0]
        if event in ('stretch_left', 'stretch_right'):                  # FITTORY: 오블리크 신호 시각
            self._obl_t = [x for x in self._obl_t if self._now - x <= LONG_SEC + 2] + [self._now]
        p = self.probabilities()
        blocked = False
        if p is not None and event.split('_')[0] in self.veto_actions:
            blocked = any(p[c] >= self.veto_p for c in CONFLICT.get(event, ()))
        if blocked:
            self.vetoes += 1
        c = self.stats.setdefault(event, dict(n=0, model_agree=0, model_other=0, no_judgment=0, blocked=0))
        c['n'] += 1; c['blocked'] += int(blocked)
        if p is None:
            c['no_judgment'] += 1
        elif max(p, key=p.get) in AGREE.get(event, ()):
            c['model_agree'] += 1
        else:
            c['model_other'] += 1
        self._write('rule', event, p, int(blocked))
        if p is not None:
            top = max(p, key=p.get)
            self._send('/jelly/model/signal', [event, top, float(p[top]), int(top in AGREE.get(event, ()))])
        self._save_summary()
        return blocked

    def veto_squat(self):
        return self.check('squat')

    # ---------------- 런지를 모델로 세기 ----------------
    def model_lunge(self, depth=None):
        """추적 중 매 프레임 부른다 (tick() 다음). depth = (엉덩이 y - 서 있을 때 엉덩이 y) / 다리 길이 (스쿼트 판정과 같은 값).
        런지 1회를 센 프레임에 뒤로 뺀 발 쪽 -1 (화면 왼쪽) / +1 (오른쪽) 을, 그 밖엔 0 을 돌려준다."""
        if depth is None:
            depth = self._depth        # 이 파일이 잰 깊이
        if not self._lcycle and depth > LUNGE_D_ON:
            self._lcycle, self._ldone = True, False
        elif self._lcycle and depth < LUNGE_D_OFF:
            self._lcycle = False
        if not (self._lcycle and not self._ldone and self._lstreak >= LUNGE_NEED):
            return 0
        self._ldone = True
        self.model_lunges += 1
        side = self._back_foot_side()
        if self.buf:
            self._now = self.buf[-1][0]
        self._write('mlunge', 'lunge_left' if side < 0 else 'lunge_right', self.last)
        self._save_summary()
        return side

    def reset_lunge(self):
        """추적 끊김 · 캘리브레이션 끝: 진행 중인 1회를 버린다."""
        self._lcycle, self._ldone, self._lstreak = False, False, 0
        self._hip = self._knee = None

    def _back_foot_side(self):
        """뒤로 뺀 발 = 최근 0.6초 동안 화면에서 더 위에 있던 발목. 그 발목이 골반 가운데보다 화면 왼쪽이면 -1, 아니면 +1
        (규칙 lunge.py 의 화면 판정과 같은 생각). 발목이 안 보이면 +1. 어림값이다."""
        try:
            a = np.stack([j for _, j in list(self.buf)[-12:]])
            la, ra = a[:, 6], a[:, 7]
            ok = (la[:, 2] > .5) & (ra[:, 2] > .5)
            if not ok.any():
                return 1
            hipx = a[ok][:, 2:4, 0].mean()
            back = la if la[ok, 1].mean() < ra[ok, 1].mean() else ra
            return -1 if back[ok, 0].mean() < hipx else 1
        except Exception:
            return 1

    # ---------------- 1회 찾기 ----------------
    def _measure_base(self):
        """서 있는 엉덩이 높이 · 다리 길이를 최근 LONG_SEC 초에서 다시 잰다 (tick 마다)."""
        try:
            a = np.stack([j for _, j in self.long])
            hips = a[:, 2:4]
            ok = (hips[:, :, 2] > .5).all(1)
            if ok.sum() < 8:
                return
            hy = hips[:, :, 1].mean(1)
            base = float(np.percentile(hy[ok], BASE_PCT))
            ank = a[:, 6:8]
            st = ok & (ank[:, :, 2] > .5).all(1) & (hy <= np.percentile(hy[ok], 30))
            if st.any():
                leg = float(np.median(ank[st][:, :, 1].mean(1) - hy[st]))
                if leg > 10:
                    self._leg = leg
            self._base = base
        except Exception:
            pass

    def _cycles(self, now, j):
        """프레임마다: 엉덩이 1회 · 무릎 1회의 시작과 끝을 찾는다. 끝나면 _rep_done."""
        if self._base is None or not self._leg:
            return
        if not (j[2, 2] > .5 and j[3, 2] > .5):          # 엉덩이가 안 보임
            self._lost_at = self._lost_at if self._lost_at is not None else now
            if now - self._lost_at > 0.5:
                self._hip = self._knee = None
            return
        self._lost_at = None
        depth = self._depth = float((j[2:4, 1].mean() - self._base) / self._leg)
        if self._hip is None:
            if depth > CYC_D_ON:
                self._hip, self._knee = [now, depth], None
        else:
            self._hip[1] = max(self._hip[1], depth)
            if depth < CYC_D_OFF:
                t0, self._hip = self._hip[0], None
                if CYC_MIN_SEC <= now - t0 <= CYC_MAX_SEC:
                    self._rep_done('hip', t0, now)
            elif now - self._hip[0] > CYC_MAX_SEC:
                self._hip = None
            return
        if not (j[4, 2] > .5 and j[5, 2] > .5):
            return
        lift = float(abs(j[4, 1] - j[5, 1]) / self._leg)
        if self._knee is None:
            if lift > KNEE_ON and self._hip is None:
                self._knee = [now, lift, depth]
        else:
            k = self._knee
            k[1], k[2] = max(k[1], lift), max(k[2], depth)
            if lift < KNEE_OFF:
                self._knee = None
                if k[1] >= KNEE_PEAK and k[2] < CYC_D_ON and CYC_MIN_SEC <= now - k[0] <= CYC_MAX_SEC:
                    self._rep_done('knee', k[0], now)
            elif now - k[0] > CYC_MAX_SEC:
                self._knee = None

    def _rep_done(self, kind, t0, t1):
        """1회가 끝남 → 그동안 모델이 본 동작으로 기준을 고르고 유사도를 기록한다."""
        if self.on_rep is not None:
            return self.on_rep(kind, t0, t1)
        try:
            self._now = t1
            p = self.probabilities()
            votes = [(v[1], v[2], v[3]) for v in self._votes if t0 <= v[0] <= t1]
            if p:
                top = max(p, key=p.get)
                votes.append((top, p[top], p['crunch_left'] + p['crunch_right']))
            if kind == 'knee':
                if any(c >= VOTE_P for _, _, c in votes) and self._crunch_allowed(t0, t1):   # FITTORY
                    self.score('crunch', t0)
                return
            n = {}
            for top, pt, _ in votes:
                if pt >= VOTE_P and top in ('squat', 'jump_squat', 'lunge', 'side_lunge'):
                    n[top] = n.get(top, 0) + 1
            if n:
                a = max(n, key=n.get)
                if a != 'jump_squat' and (n[a] >= 2 or len(votes) <= 2):
                    self.score(a, t0)
        except Exception:
            pass

    def _crunch_allowed(self, t0, t1):  # FITTORY
        """crunch_rule_only 일 때: 무릎 1회 (t0 ~ t1) 안 (시작 0.3초 전부터) 에 규칙 오블리크 신호가 있었나. 꺼져 있으면 항상 True."""
        if not self.crunch_rule_only:
            return True
        return any(t0 - 0.3 <= x <= t1 for x in self._obl_t)

    # ---------------- 유사도 (참고 점수) ----------------
    def load_refs(self, folder):
        try:
            z = np.load(os.path.join(folder, REF_FILE))
            for name in SCORED:
                if name + '_ref' in z.files:
                    self.refs[name] = (z[name + '_ref'].astype(np.float32), z[name + '_quantiles'].astype(np.float32))
        except Exception as e:
            print(f'[model gate] no similarity references: {e}', flush=True)

    def rep_vector(self, t_start):
        """t_start - REP_LEAD 부터 지금까지를 전처리한 (1152,) 벡터. 관절이 부족하면 None."""
        try:
            rows = [j for t, j in self.long if t >= t_start - REP_LEAD]
            if len(rows) < 8 or self.long[0][0] > t_start - REP_LEAD + 0.5:
                return None
            a = np.stack(rows)
            return preprocess(window_px(a[:, :, :2], a[:, :, 2] > .5)).ravel()
        except Exception:
            return None

    def score(self, name, t_start):
        """1회가 끝난 순간에 부른다 (보통은 _rep_done 이 부른다). name: squat / lunge / side_lunge / crunch.
        (유사도, 백분위) 를 돌려주고 한 줄 기록한다. 기준이 없거나 관절이 부족하면 None."""
        try:
            ref, q = self.refs[name]
            v = self.rep_vector(t_start)
            if v is None:
                return None
            sim = cosine(v, ref)
            pct = float(np.searchsorted(q, sim) / (len(q) - 1) * 100)
            self.last_score = (sim, min(pct, 100.0))
            self.sims.setdefault(name, []).append(self.last_score)
            self._now = self.long[-1][0]
            self._write('score', name, None, 0, self.last_score)
            self._send('/jelly/model/similarity', [name, float(sim), float(self.last_score[1])])
            self._save_summary()
            return self.last_score
        except Exception:
            return None
