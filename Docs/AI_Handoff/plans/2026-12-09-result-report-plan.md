# 스테이지 클리어 동작 리포트 — 구현 계획

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 보스를 이긴 뒤 나오는 클리어 화면에 이번 판 동작 카드 3장 (횟수 + 자세 점수 · 성공률 고리), 훈련소 추천, 칼로리, 버튼 3개를 보여 준다.

**Architecture:** 파이썬 (`runner_pose.py` + 팀장님 `fittory_gate.py`) 이 1회마다 자세 점수를 `/jelly/model/report` 로 보내고, 언리얼은 달리기 시작 때 `/jelly/model/reset` (UDP 7001) 을 보내 판을 비운 뒤 확인 답 (`resetok`) 이 온 다음 점수만 받아 둔다. 클리어 화면 (`WBP_StageClear2`) 은 새 시안에서 다시 만들고 블루프린트만 바꾼다 (C++ 빌드 없음).

**Tech Stack:** UE 5.8.4 블루프린트 + 에디터 파이썬 (`claude_tools/*`), Python 3.11 (jelly env: numpy, python-osc 1.10.2, unittest), UE OSC 플러그인.

**Spec:** `Docs/AI_Handoff/specs/2026-12-09-result-report-design.md` (사용자 승인 12/09 00:33)

## Global Constraints
- 블루프린트 · 파이썬만. C++ (`Plugins/JellyGymBridge`) 은 안 바꿈
- 팀장님 파일 `Tools/vision/fittory_gate.py` 는 **더하기만**, 기본 동작 그대로 (`crunch_rule_only` 기본 False), 더한 줄마다 `# FITTORY`
- `runner_pose.py` 에 더한 줄마다 `# REPORT`
- 막기는 계속 끔: `JELLY_MODEL_GATE_ACTIONS` 를 어디서도 설정하지 않음
- 포트: 언리얼 → 파이썬 `127.0.0.1:7001`, 파이썬 → 언리얼 `127.0.0.1:7000` (지금 그대로)
- 주소: `/jelly/model/reset` (값 없음), `/jelly/model/resetok` (정수 1), `/jelly/model/report [str 동작, int 횟수, float 깊이, float 범위, float 자세]` (없으면 −1, 팀장님 형식 그대로)
- 확인 답 기다리기: 1초마다 다시 보내기, 최대 30번
- 오블리크 채점 창: 무릎 1회 시작 − 0.3초 ~ 끝
- 고리 색 경계 70 (70 이상 초록), 값 없음 = "—" + 회색 고리
- 화면 글 (그대로): 제목 그림 "STAGE CLEAR", "동작 리포트", 카드 "스쿼트" · "오블리크" · "점프 스쿼트", 횟수 "{n}회", 고리 아래 "자세 점수" · "자세 점수" · "성공률", "훈련소 추천", "예상 소모 칼로리", "{n} kcal", 버튼 "훈련소 가기" · "홈으로" · "다시 플레이"
- 추천 문구 (그대로): "스쿼트 깊이 연습" / "얕게 앉은 스쿼트가 {n}회 있었어요", "스쿼트 자세 연습" / "자세 점수가 가장 낮았어요", "오블리크 자세 연습" / "자세 점수가 가장 낮았어요", "점프 스쿼트 연습" / "놓친 점프 스쿼트가 {n}번 있었어요", "고르게 잘했어요!" / "훈련소에서 다른 운동도 해 봐요"
- 칼로리 식 그대로: `floor(RepSquat × 0.6 + RepStretch × 0.3 + RepJump × 1.0)`
- 프로젝트 규칙 (CLAUDE.md 0장): Play 중엔 블루프린트를 고치거나 컴파일하지 않음 (`IsPIERunning`), `L_MainStage` · `L_Art` 저장 안 함, `BP_ObstacleTrigger` · 머티리얼 4개 안 건드림, 에디터 창이 최소화면 사진 안 찍음 (`editor_window_check.py`), `PressKey` 금지, `read_graph_dsl` 금지, Play 테스트 앞뒤 `pie_sound_test.py` pre / post + `save_guard.py`, 커밋 · push 는 사용자 (한국어 메시지, 파일 하나하나)
- 지금 커밋: `c5f2f5e` (push 완료) — 작업 시작 전 바뀐 파일 없음

## Review Focus
1. 파이썬 받는 곳이 아직 안 떴을 때 (Play 직후 바로 시작) 언리얼의 첫 reset 이 사라짐 → 다시 보내기로 결국 확인 답을 받아야 함 (Task 6 테스트: 확인 답 전 reset 2번 이상)
2. `runner_pose.py` 가 오류로 같은 프로세스 안에서 다시 켜짐 (`managed_runtime.run_runner` 의 `runpy`) → 앞 실행의 7001 스레드가 포트를 쥐고 있어 새로 못 엶 → 같은 프로세스에선 한 개만 (Task 2 `shared` 테스트)
3. 확인 답 전에 도착한 앞 판 점수 → 버려야 함 (Task 6 테스트: ack 전 report 무시)
4. 1초 제한 안에 생긴 판의 마지막 점수 → 화면에 들어가야 함 (Task 1 flush 테스트)
5. 점수 값이 하나도 없음 (모델 꺼짐 · 포트 실패) → "—" 두 개 + 회색, 추천은 점프 스쿼트 기준, 0% 가 안 나옴 (Task 5 'none' 경우)

---

### Task 1: 모듈에 비우기 · 마지막 값 보내기 · 오블리크만 채점 (`fittory_gate.py`)

**Files:**
- Modify: `Tools/vision/fittory_gate.py` (`ModelGate.__init__`, `_save_summary`, `tick`, `check`, `_rep_done`, 새 `reset`, 새 `_crunch_allowed`, 맨 위 설명에 한 단락)
- Create: `Tools/vision/tests/test_gate_report.py`

**Interfaces:**
- Produces: `ModelGate.reset() -> None`, `ModelGate.crunch_rule_only: bool` (기본 False), `ModelGate._crunch_allowed(t0: float, t1: float) -> bool`, `ModelGate._obl_t: list[float]`, `ModelGate._sum_pending: bool`

- [ ] **Step 1: 실패하는 테스트 쓰기** — `tests/test_gate_report.py` (`from test_fittory_gate import fake_pose, feed, WEIGHTS, VISION`, setUp 은 `GateTest` 와 같게 + `self.sent = []`, `self.g.want_osc = True`, `self.g.attach_osc(SimpleNamespace(send_message=lambda a, v: self.sent.append((a, list(v)))))`)

```python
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
    t = feed(self.g, 2.0); t = feed(self.g, 2.0, t0=t, squat=True)
    self.g.score('squat', t - 2.0)                 # 보냄
    self.g.note_fail('squat')                      # 1초 안 → 건너뜀
    self.assertEqual(len(self.reports('squat')), 1)
    feed(self.g, 1.5, t0=t)                        # tick 이 1.2초 안에 다시 부름
    self.assertEqual(len(self.reports('squat')), 2)
    self.assertEqual(self.reports('squat')[-1][1], self.reports('squat')[0][1])   # 같은 횟수, 바뀐 값은 깊이 달성률

def test_crunch_allowed_default_is_always(self):
    self.assertTrue(self.g._crunch_allowed(10.0, 11.0))

def test_crunch_allowed_needs_oblique_signal_in_window(self):
    self.g.crunch_rule_only = True
    t = feed(self.g, 1.0)                          # 버퍼 시각 = t
    self.assertFalse(self.g._crunch_allowed(t - 1.0, t))
    self.g.check('stretch_right')                  # _obl_t 에 마지막 프레임 시각
    ts = self.g._obl_t[-1]
    self.assertTrue(self.g._crunch_allowed(ts - 0.5, ts + 0.5))
    self.assertTrue(self.g._crunch_allowed(ts + 0.3, ts + 1.0))    # 시작 − 0.3초까지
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
```

- [ ] **Step 2: 돌려서 실패 확인**

Run: `cd Tools/vision && python3 -m unittest tests.test_gate_report -v`
Expected: FAIL / ERROR (`'ModelGate' object has no attribute 'reset'` · `'_crunch_allowed'` · `'_obl_t'`)

- [ ] **Step 3: `fittory_gate.py` 에 더하기** (줄마다 `# FITTORY`)
  - `__init__`: `self.crunch_rule_only = False`, `self._obl_t = []`, `self._sum_pending = False`
  - `reset()`: 위 테스트의 값들을 처음 상태로 + `self.last_score = None`, `self.detects = {}`, `self.model_lunges = 0`, `self._hip = self._knee = None`, `self._sum_pending = False`, `self._write('reset', '', None)`, `self._save_summary(force=True)`. 모델 · 기준 · `buf` · `long` · `_votes` · `_base` · 기록 파일은 그대로
  - `_save_summary`: 1초 제한으로 건너뛸 때 `self._sum_pending = True`, 실제로 썼을 때 False
  - `tick()`: 0.2초 갈래 안에서 `if self._sum_pending and self._now - self._sum_at >= 1.0: self._save_summary()`
  - `check()`: `event` 가 `stretch_left` / `stretch_right` 면 `self._obl_t.append(self._now)` (최근 `LONG_SEC + 2` 초만 남김)
  - `_crunch_allowed(t0, t1)`: `crunch_rule_only` 가 False 면 True, 아니면 `any(t0 - 0.3 <= x <= t1 for x in self._obl_t)`
  - `_rep_done` 의 `kind == 'knee'` 갈래: 지금 조건 `and self._crunch_allowed(t0, t1)` 일 때만 `self.score('crunch', t0)`
  - 맨 위 설명 ⑤ 뒤에 한 단락: 리셋 · flush · `crunch_rule_only` (Fittory 가 더함, 12/09)

- [ ] **Step 4: 통과 확인 + 전체**

Run: `cd Tools/vision && python3 -m unittest tests.test_gate_report -v && python3 -m unittest discover -s tests`
Expected: 새 7개 OK, 전체 187 OK

### Task 2: "비워" 신호 받기 (`jellygym/modelctl.py`)

**Files:**
- Create: `Tools/vision/jellygym/modelctl.py`
- Create: `Tools/vision/tests/test_modelctl.py`

**Interfaces:**
- Produces: `RESET_ADDR = '/jelly/model/reset'`, `RESETOK_ADDR = '/jelly/model/resetok'`, `PORT = 7001`, `class ModelControl(port: int = PORT)` — `.ok: bool` (포트를 열었나), `.take_reset() -> bool` (새 reset 이 왔으면 한 번만 True, 스레드 안전), `.close() -> None`, `@classmethod shared(cls, port: int = PORT) -> ModelControl` (같은 프로세스 · 같은 포트면 같은 객체)

- [ ] **Step 1: 실패하는 테스트 쓰기** — `tests/test_modelctl.py` (포트는 테스트마다 다른 높은 번호, 예 57101 ~ 57104)

```python
def wait_reset(ctl, sec=1.0):
    end = time.time() + sec
    while time.time() < end:
        if ctl.take_reset():
            return True
        time.sleep(0.01)
    return False

def test_reset_message_is_taken_once(self):
    ctl = modelctl.ModelControl(57101); self.addCleanup(ctl.close)
    self.assertTrue(ctl.ok)
    SimpleUDPClient('127.0.0.1', 57101).send_message(modelctl.RESET_ADDR, [])
    self.assertTrue(wait_reset(ctl)); self.assertFalse(ctl.take_reset())

def test_other_addresses_are_ignored(self):
    ctl = modelctl.ModelControl(57102); self.addCleanup(ctl.close)
    SimpleUDPClient('127.0.0.1', 57102).send_message('/jelly/model/report', ['squat', 1, 1.0, 1.0, 1.0])
    self.assertFalse(wait_reset(ctl, 0.3))

def test_busy_port_does_not_raise(self):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.bind(('127.0.0.1', 57103)); self.addCleanup(s.close)
    ctl = modelctl.ModelControl(57103)
    self.assertFalse(ctl.ok); self.assertFalse(ctl.take_reset()); ctl.close()

def test_shared_is_one_per_port(self):
    a = modelctl.ModelControl.shared(57104); b = modelctl.ModelControl.shared(57104)
    self.addCleanup(a.close)
    self.assertIs(a, b); self.assertTrue(a.ok)
```

- [ ] **Step 2: 돌려서 실패 확인**

Run: `cd Tools/vision && python3 -m unittest tests.test_modelctl -v`
Expected: ERROR (`No module named 'jellygym.modelctl'`)

- [ ] **Step 3: `modelctl.py` 쓰기** — `pythonosc.dispatcher.Dispatcher` + `pythonosc.osc_server.ThreadingOSCUDPServer(('127.0.0.1', port))` 를 데몬 스레드 `serve_forever`, 핸들러는 `threading.Event.set()` 만, `take_reset` = `is_set()` 이면 `clear()` 하고 True. 포트를 못 열면 `print(f'[modelctl] port {port} busy: {e}', flush=True)` + `ok = False`. `shared` 는 모듈 사전 `_SHARED[port]` (패키지 모듈이라 `runpy` 로 runner 가 다시 켜져도 남음). 맨 위 설명: 왜 (판 비우기, 설계 7-1 ②), cv2 없음

- [ ] **Step 4: 통과 확인 + 전체**

Run: `cd Tools/vision && python3 -m unittest tests.test_modelctl -v && python3 -m unittest discover -s tests`
Expected: 4 OK, 전체 191 OK

### Task 3: runner · 런타임에 잇기 (모델 기본 켜기)

**Files:**
- Modify: `Tools/vision/runner_pose.py` (GATE 블록 뒤 import · 만들기, 메인 루프 맨 앞, `gate.attach_osc` 뒤)
- Modify: `Tools/vision/jellygym/managed_runtime.py` (`os.environ.setdefault("JELLY_HEADLESS", "1")` 옆)
- Modify: `Tools/vision/tests/test_runner_wiring.py`

**Interfaces:**
- Consumes: Task 1 `gate.reset()`, `gate.crunch_rule_only`; Task 2 `ModelControl.shared()`, `.take_reset()`, `RESETOK_ADDR`
- Produces: 파이썬이 7001 에서 `/jelly/model/reset` 을 받으면 → 게이트 비우기 → 7000 으로 `/jelly/model/resetok 1` (게이트가 꺼져도 답함)

- [ ] **Step 1: 실패하는 테스트 쓰기** — `test_runner_wiring.py` 에 `ReportWiringTest`

```python
def test_reset_listener_and_answer(self):
    self.assertIn('from jellygym.modelctl import ModelControl, RESETOK_ADDR', SRC)
    self.assertIn('ctl = ModelControl.shared()', SRC)
    i = SRC.index('    if ctl.take_reset():')
    self.assertLess(i, SRC.index('        frame = cam.read(0.1)'))        # 카메라가 다시 열리는 중에도 답함
    self.assertIn("osc.send_message(RESETOK_ADDR, 1)", SRC)
    self.assertIn('gate.crunch_rule_only = True', SRC)

def test_runtime_turns_the_model_on_by_default(self):
    with open(os.path.join(VISION, 'jellygym', 'managed_runtime.py'), encoding='utf-8') as f:
        rt = f.read()
    self.assertIn('os.environ.setdefault("JELLY_MODEL_GATE", "1")', rt)
    self.assertIn('os.environ.setdefault("JELLY_MODEL_OSC", "1")', rt)
    self.assertNotIn('JELLY_MODEL_GATE_ACTIONS', rt)
```

- [ ] **Step 2: 돌려서 실패 확인** — Run: `cd Tools/vision && python3 -m unittest tests.test_runner_wiring -v` / Expected: 2 FAIL

- [ ] **Step 3: 잇기** (`# REPORT` 표시)
  - GATE 블록 뒤: `from jellygym.modelctl import ModelControl, RESETOK_ADDR`, `ctl = ModelControl.shared()`; `gate` 가 있으면 `gate.crunch_rule_only = True`
  - `while True:` 바로 안 맨 위 (`frame = cam.read(0.1)` 앞): `if ctl.take_reset():` → `gate.reset()` (게이트가 있으면) → `osc.send_message(RESETOK_ADDR, 1)` → `print('-- 모델 점수 비움 (언리얼) --', flush=True)`
  - `managed_runtime.py`: `os.environ.setdefault("JELLY_MODEL_GATE", "1")`, `os.environ.setdefault("JELLY_MODEL_OSC", "1")` + 주석 (기록 · 점수만, 막기 없음, 설계 7-1 ①)

- [ ] **Step 4: 전체 통과** — Run: `cd Tools/vision && python3 -m unittest discover -s tests` / Expected: 193 OK

- [ ] **Step 5: PC 에 넣고 진짜 Play 로 확인** (사람 없이 웹캠만 켜짐): `device_commit_files` 로 4 파일 → L_MainStage 에서 StartPIE 40초 → StopPIE → `Saved/Fittory/Runtime/<id>/runtime.log` 에 `MODEL GATE ON  block=none` 한 줄, `[camfeed] camera … fps` 가 18 이상 · `pose … ms` 25 이하 (11/17 기준 19 ~ 20 fps, 12 ~ 20 ms), 오류 줄 0, 같은 폴더에 `model_log.csv` · `model_summary.json`. 크게 떨어지면 멈추고 사용자에게 (설계 8장)

### Task 4: 시안 그림 · 배치표 · 고리 머티리얼

**Files:**
- Create: `Docs/UI_Source/StageClear/tools/make_report_tex.py`, `Docs/UI_Source/StageClear/tools/spec_report.py`
- Create: `Docs/UI_Source/StageClear/textures/T_UI_Report_Title.png` · `T_UI_Report_Flame.png` · `T_UI_Report_BtnO.png` + `_meta_report.json`
- Modify: `Docs/UI_Source/StageClear/spec/spec_WBP_StageClear2.json` (새 시안 배치로 덮어씀, 옛 것은 git 에 남음), `Docs/UI_Source/StageClear/README.md`, `preview/prev_report_build.jpg`
- Create: `Docs/AI_Handoff/claude_tools/build_stage_clear3.py` (단계 'tex' · 'ring' 이 이 작업, 나머지 단계는 Task 5 ~ 7)
- 언리얼: `/Game/_Jelly/Home/UI/Textures/T_UI_Report_*` 3장, `/Game/_Jelly/UI/M_UI_Ring`

**Interfaces:**
- Produces (배치표 이름 = 위젯 이름, Task 5 가 씀): `Panel` · `PanelBg` · `Title` · `ReportLineL` · `ReportLabel` · `ReportLineR` · `Card0~2` (판) · `Card0Name` "스쿼트" · `Card1Name` "오블리크" · `Card2Name` "점프 스쿼트" · `SquatText` · `StretchText` · `JumpText` (변수) · `Ring0~2` (이미지, 변수) · `Ring0Pct~Ring2Pct` (변수) · `Ring0Cap` · `Ring1Cap` "자세 점수" · `Ring2Cap` "성공률" · `RecBox` · `RecLabel` "훈련소 추천" · `RecTitle` · `RecLine` (변수) · `KcalBox` · `KcalIcon` · `KcalLabel` "예상 소모 칼로리" · `KcalText` (변수) · `Btn_Train` + `TrainText` "훈련소 가기" (주황) · `Btn_Home` + `HomeText` "홈으로" · `Btn_Retry` + `RetryText` "다시 플레이" (남색)
- Produces: 머티리얼 `M_UI_Ring` (User Interface 도메인, Translucent) 파라미터 `Percent` (0 ~ 1, 12시부터 시계 방향), `FillColor`, `TrackColor`, `Thickness` (바깥 반지름 대비 고리 두께). 색 값은 시안에서 뽑아 `_meta_report.json` 에: `ring_green` · `ring_orange` · `ring_track` · `ring_grey`

- [ ] **Step 1: 점수가 실패할 수 있는지 먼저** — `python3 spec_report.py empty` (빈 화면) → Expected: 시안 UI 칸 평균 차이 FAIL (≥ 16)
- [ ] **Step 2: 그림 자르기** — `python3 make_report_tex.py x/report_mockup.jpg x/report_tex` (README "다시 만들 때" 와 같은 방법: 판 색 위 가장 작은 알파). Expected: 3장 + meta, 제목 테두리가 투명
- [ ] **Step 3: 배치표** — `python3 spec_report.py build` (시안 글 그대로 = 62% · 88% · 81% 대신 우리 카드 이름 "점프 스쿼트", 고리는 회색 원판 그림으로 미리 보기) → Expected: PASS (< 16), `preview/prev_report_build.jpg` 위 시안 · 가운데 배치 · 아래 차이
- [ ] **Step 4: 언리얼에 넣기** — 'tex' (`import_home_ui_assets.py` 길, `tex_dir` = `../StageClear/textures`) · 'ring' (`MaterialEditingLibrary` 로 `M_UI_Ring`: 텍스처 좌표 → 가운데 기준 각도 · 반지름 → 고리 마스크 × (각도 ≤ Percent ? FillColor : TrackColor)). Expected: 에셋 4개 저장, 'check' 가 파라미터 4개 이름을 읽음

### Task 5: 클리어 화면 다시 만들기 (`WBP_StageClear2`)

**Files:**
- 언리얼: `/Game/_Jelly/UI/WBP_StageClear2` (트리는 `build_home_ui.py` `only` 로 다시, 그래프는 `build_stage_clear3.py` 'widget')
- Modify: `Docs/AI_Handoff/claude_tools/build_stage_clear3.py` ('widget' · 'check'), `Docs/AI_Handoff/claude_tools/pie_stage_clear_test.py` (새 `SCT='cases'`)

**Interfaces:**
- Consumes: Task 4 이름들, `M_UI_Ring` 파라미터
- Produces (화면 변수, 모두 인스턴스 편집): `SquatReps` · `StretchReps` · `JumpReps` (Int, 지금 것), `FormSquat` · `FormCrunch` (Float, 기본 −1), `JumpCards` · `JumpCardsOk` · `SquatFails` (Int); 함수 `ApplyRecord()`; 커스텀 이벤트 `GoTraining` · `GoHome` · `Retry`
- 동작 (설계 4장 표):
  - 고리 값: 스쿼트 = `FormSquat` (≥ 0 일 때), 오블리크 = `FormCrunch`, 점프 = `JumpCards > 0` 이면 `round(100 × JumpCardsOk / JumpCards)`. 글 = 반올림 정수 + "%", 없으면 "—"
  - 고리 머티리얼: `Percent` = 값 / 100 (없으면 0), `FillColor` = 값 ≥ 70 초록 / 아래 주황, 없으면 `TrackColor` 회색
  - 추천: 값이 있는 고리 중 가장 낮은 것 (같으면 스쿼트 → 오블리크 → 점프), 모두 ≥ 70 이면 "고르게 잘했어요!" 줄, 문구는 Global Constraints. 스쿼트 갈래는 `SquatFails ≥ 1` 이면 깊이, 0 이면 자세
  - 칼로리 식 그대로, `BunnyLine` 은 트리에서 뺌
  - `GoTraining` = `Open Level (by Name) [L_Home, Options "Training"]`, `GoHome` = `L_Home`, `Retry` = `L_MainStage`. 버튼 On Clicked → 각각

- [ ] **Step 1: 실패하는 Play 테스트 쓰기** — `pie_stage_clear_test.py` `SCT='cases'`: L_MainStage Play 시작 화면에서 `arena.ShowStageClear` 를 바로 부르고, 경우마다 화면 변수를 넣고 `ApplyRecord` → 글 · `Percent` · `FillColor` 를 읽음

| 경우 | 넣는 값 (Squat/Stretch/Jump Reps, FormSquat, FormCrunch, JumpCards/Ok, SquatFails) | 기대 |
|---|---|---|
| `mock` | 12, 10, 8, 62.4, 88.0, 8/6, 3 | "12회" · "10회" · "8회", "62%" 주황 · "88%" 초록 · "75%" 초록, "스쿼트 깊이 연습" / "얕게 앉은 스쿼트가 3회 있었어요", "18 kcal" |
| `none` | 12, 10, 8, −1, −1, 8/5, 0 | "—" · "—" 회색 `Percent` 0, "63%" 주황, "점프 스쿼트 연습" / "놓친 점프 스쿼트가 3번 있었어요" |
| `good` | 6, 6, 8, 91, 74, 8/8, 0 | "고르게 잘했어요!" / "훈련소에서 다른 운동도 해 봐요", 세 고리 초록 |
| `formsq` | 6, 6, 8, 40, 80, 8/8, 0 | "스쿼트 자세 연습" / "자세 점수가 가장 낮았어요" |
| `obl` | 6, 6, 8, 80, 55, 8/7, 2 | "오블리크 자세 연습" / "자세 점수가 가장 낮았어요" |
| `tie` | 6, 6, 8, 60, 60, 8/8, 1 | 스쿼트 갈래 ("스쿼트 깊이 연습") |
| `nojump` | 0, 0, 0, −1, −1, 0/0, 0 | 고리 셋 "—", "고르게 잘했어요!" 줄 (값 있는 고리 없음 = 낮은 것 없음), "0 kcal" |

  + 키보드 포커스 = `Btn_Train`, `BunnyLine` 없음, 사진 1장 (`mock`, 창이 떠 있을 때만)
- [ ] **Step 2: 지금 화면으로 돌려서 실패 확인** — Expected: FAIL (변수 · `Ring0` · `RecTitle` 없음)
- [ ] **Step 3: 트리 다시 만들기 + 'widget' 그래프** (`ApplyRecord` 는 함수 3개로 나눔: `SetRing(Index, Value)` · `PickAdvice()` · 칼로리 — 노드 수를 줄여 다시 짜기 쉽게). 컴파일 오류 0, 에셋 저장
- [ ] **Step 4: 통과 확인** — `SCT='cases'` 7 경우 모두 OK, 사진을 시안과 나란히 (`Docs/AI_Handoff/images/stage_clear_report_compare.jpg`)

### Task 6: 받기 · 세기 (`BP_GameManager` · `BP_Player` · `BP_BossArena`)

**Files:**
- 언리얼: `BP_GameManager`, `BP_Player`, `BP_BossArena` (`build_stage_clear3.py` 'gm' · 'player' · 'arena')
- Modify: `pie_stage_clear_test.py` (새 `SCT='report'`), `pie_mainstage_driver.py` 를 따라 만든 카드 답하기 (테스트 안 함수)

**Interfaces:**
- Consumes: Task 3 파이썬 프로토콜, Task 5 화면 변수 · `GoTraining`
- Produces: `BP_GameManager` 변수 `ModelClient` (OSC Client) · `ModelAcked` (Bool) · `ResetTries` (Int) · `ResetTimer` (Timer Handle) · `FormSquat` · `FormCrunch` (Float, −1) · `RepSquatFail` (Int), 커스텀 이벤트 `ResetModel` · `SendModelReset`; `BP_Player` 변수 `JumpCards` · `JumpCardsOk` (Int)
- 동작:
  - `ResetModel` 을 부르는 곳: 메인에서 `RunStarted` 를 true 로 만드는 `StartRun` 의 끝 (`IsMainStage` 일 때만)
  - `ResetModel`: Form 두 개 −1, `ModelAcked` false, `ResetTries` 0, `SendModelReset`, `ResetTimer` = 1초 반복 `SendModelReset`
  - `SendModelReset`: `ModelAcked` 거나 `ResetTries ≥ 30` 이면 타이머 멈춤 · 끝. 아니면 (`ModelClient` 가 없으면 `Create OSC Client 127.0.0.1 7001`) `/jelly/model/reset` 보내고 `ResetTries + 1`
  - OSC 받기 맨 앞 (지금 `CountRep` 앞): `Method == "resetok"` → `ModelAcked` true + 타이머 멈춤 + 끝; `Method == "report"` → `ModelAcked` 면 문자열[0] 이 `squat` → `FormSquat` = 실수[2], `crunch` → `FormCrunch` = 실수[2] + 끝; 그 밖은 지금 길로
  - `CountRep`: `squatfail` → `RepSquatFail + 1` (같은 조건)
  - `BP_Player.StartChallenge`: `Action` 이 `jumpsquat` 로 시작 → `JumpCards + 1`; `ChallengeTimeout` 성공 갈래 같은 조건 → `JumpCardsOk + 1`
  - `BP_BossArena.ShowStageClear`: 지금 Reps 넣는 곳 뒤에 `FormSquat` · `FormCrunch` · `SquatFails` (← 매니저 `RepSquatFail`) · `JumpCards` · `JumpCardsOk` (← PlayerRef), 포커스 `Btn_Train`
  - 매니저 Enter 클리어 갈래: `ClearWidget.GoHome` → `ClearWidget.GoTraining`

- [ ] **Step 1: 실패하는 Play 테스트 쓰기** — `SCT='report'` (L_MainStage, 처음에 런타임 멈추기 = 7001 비우기, 테스트가 7001 UDP 소켓을 열어 받은 주소를 적음, 섞인 타입 OSC 를 보내는 `osc_msg(addr, *args)` 를 테스트에 둠)
  1. 시작 → 허리 돌리기 OSC ×5 → 달리기 시작 2.5초 안에 `/jelly/model/reset` 2번 이상 (확인 답이 없으니 1초마다)
  2. 확인 답 전 `report squat 1 −1 −1 50.0` 보냄 → `FormSquat` −1 그대로
  3. `resetok 1` → `ModelAcked` true, 그 뒤 1.5초 동안 reset 0번
  4. `report squat 3 80 90 62.4` · `report crunch 2 −1 95 88.0` · `report jump_squat 4 −1 −1 −1` · `signal squat squat 0.9 1` · `similarity squat 0.8 70` · `recommend squat form 40` → `FormSquat` 62.4, `FormCrunch` 88.0, 버니 줄 · `RepSquat` 은 그대로 (모델 메시지가 판정에 안 낌)
  5. 카드는 `pie_mainstage_driver.py` 처럼 답하되 점프 스쿼트 카드 3번째 · 6번째는 안 답함, `squatfail` 3번은 카드가 없을 때 (`ChallengeActive` false) 보냄 → 끝 지점에서 `JumpCards` 8 · `JumpCardsOk` 6 · `RepSquatFail` 3, 게임오버 안 됨
  6. `DebugJumpToBoss` → `DroneDefeated` → 클리어 화면: 스쿼트 "62%" · 오블리크 "88%" · 점프 "75%", 추천 "스쿼트 깊이 연습" / "얕게 앉은 스쿼트가 3회 있었어요", 포커스 `Btn_Train`
- [ ] **Step 2: 돌려서 실패 확인** — Expected: 1번에서 FAIL (reset 0번)
- [ ] **Step 3: 'gm' · 'player' · 'arena' 그래프** — 컴파일 오류 0, BP 저장, 열린 레벨 인스턴스 값 맞춤 (`sync_instance_defaults.py`), L_MainStage 는 저장 안 함
- [ ] **Step 4: 통과 확인** — `SCT='report'` 모두 OK, 끝에 저장 안 된 것 = L_MainStage 만 (BP 컴파일 표시) 또는 0

### Task 7: 훈련소 탭으로 열기 + 버튼 길 (`BP_HomeManager`)

**Files:**
- 언리얼: `BP_HomeManager` (`build_stage_clear3.py` 'home')
- Modify: `pie_stage_clear_test.py` (새 `SCT='nav'`)

**Interfaces:**
- Consumes: Task 5 `GoTraining` · `GoHome` · `Retry`; `WBP_Home.StartTab` (Int, 인스턴스 편집, Event Construct 가 `SetTab(StartTab)`)
- Produces: `BP_HomeManager` BeginPlay 의 `Create Widget (WBP_Home)` 과 `Add to Viewport` 사이: `HasOption(GetGameMode.OptionsString, "Training")` 이면 `Set StartTab (1)` (설계는 `SetTab(1)` — 같은 결과, 기존 "← 훈련소" 길과 같은 방법)

- [ ] **Step 1: 실패하는 Play 테스트** — `SCT='nav'`: ① 클리어 화면 `GoTraining` → L_Home, `WBP_Home.Tab` 1 · `TrainContent` 보임 ② 다시 L_MainStage → 클리어 → `GoHome` → `Tab` 0 ③ `Retry` → L_MainStage 시작 화면, 달리기 시작 때 reset 이 다시 옴 (Task 6 소켓)
- [ ] **Step 2: 실패 확인** — Expected: ① 에서 `Tab` 0
- [ ] **Step 3: 'home' 그래프** — 컴파일 0, BP 저장, L_Home 인스턴스에 새 값 없음 (변수 안 만듦)
- [ ] **Step 4: 통과 확인** — `SCT='nav'` OK

### Task 8: 되돌림 확인 · 문서 · 사용자 차례

**Files:**
- Modify: `Docs/AI_Handoff/claude_tools/pie_train_test.py` (`moves` 에 모델 메시지 섞기 한 줄), `CLAUDE.md`, `Docs/AI_Handoff/HANDOFF.md` (45장 + 갱신 줄), `Docs/AI_Handoff/claude_tools/README.md`, `Docs/AI_Handoff/MODEL_GATE_V6.md` (Fittory 가 더한 것 한 단락), `Docs/AI_Handoff/PROJECT_MAP.md`

- [ ] **Step 1: 훈련소에 모델 메시지가 안 끼는지** — `moves` 의 사이드 런지 중간에 `osc_msg('/jelly/model/report', 'squat', 3, 80.0, 90.0, 62.0)` · `signal` 한 번 → 기존 기대값 그대로 (`TrainCount` 안 바뀜). Run: `PLAN_NAME='moves'` → 12 / 12 (+1), `full` → 23 / 23
- [ ] **Step 2: 보스 되돌림** — `pie_boss_moves_test.py` → 14 / 14
- [ ] **Step 3: 파이썬 전체** — `python3 -m unittest discover -s tests` → 193 OK
- [ ] **Step 4: 문서** — HANDOFF 45장 (바꾼 것 · 확인 · 커밋할 파일), CLAUDE.md 3-1 (모델 기본 켜짐 · 7001) · 3-3 (`WBP_StageClear2`) · 5장 줄, README 새 도구 줄 (`build_stage_clear3.py` · `make_report_tex.py` · `spec_report.py`), `changed_since.py` 로 커밋 목록 (CHG_CUT = `c5f2f5e` 시각)
- [ ] **Step 5: 사용자 커밋 + 웹캠 한 판** — Git Bash 명령 (파일 하나하나, 한국어 메시지) → `.git` 로 확인 → 사용자가 메인 한 판 → Claude 가 `runtime.log` · `model_summary.json` 으로 fps · 점수 확인
