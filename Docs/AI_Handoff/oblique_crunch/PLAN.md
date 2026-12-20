# 오블리크 크런치 판정 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 옆구리 기울이기 판정을 서서 하는 오블리크 크런치 판정으로 바꾸고, 같은 `/jelly/stretch ±1` 신호를 보낸다.

**Architecture:** 계산은 cv2 없는 새 모듈 `Tools/vision/jellygym/oblique.py` (런지의 `lunge.py` 와 같은 모양: 프레임 계산 + 상태 기계 + runner · replay 가 같이 쓰는 `crunch_step`). `runner_pose.py` 는 옛 스트레치 블록을 이 호출로 바꿈. 기록 (`poselog.py`) 에 팔 칸을 더하고 `pose_replay.py` 가 크런치도 다시 돌려 봄. 언리얼은 대사 글자만.

**Tech Stack:** Python 3.11 (PC jelly 환경), unittest (`Tools/vision` 에서 `python -m unittest discover -s tests`), MediaPipe 랜드마크 모양 (x, y, z, visibility), 언리얼 5.8 에디터 파이썬 (대사만).

**Spec:** `Docs/AI_Handoff/oblique_crunch/DESIGN.md`

## Global Constraints
- 신호: `/jelly/stretch` 값 −1 = 왼쪽 (플레이어 왼쪽 = 거울 화면 왼쪽), +1 = 오른쪽. 다른 OSC 주소 · 값은 그대로
- 처음 기준값: `CR_LIFT_ON = 0.30` · `CR_LIFT_OFF = 0.12` · `CR_DIST_ON = 0.30` · `CR_HOLD = 2` · `CR_ELBOW_VIS = 0.3`
- 쪽은 화면 위치로 (MediaPipe 왼 · 오 번호를 쓰지 않음)
- 옛 기울이기 (`LEAN_ON` · `LEAN_OFF` · `STRETCH_HOLD`, 손 머리 위 + 상체 기울기) 는 지움
- 다른 판정 상수 · 코드는 글자 그대로 (`test_runner_wiring.py` 가 지킴)
- 3.11 문법 (`ast.parse(…, feature_version=(3, 11))`)
- 언리얼 안전 규칙 = DESIGN.md "지킬 것"

## Review Focus
1. 스쿼트 · 점프 스쿼트 (두 무릎이 같이 굽음) → 크런치 0 (Task 1 `test_squat_not_crunch`)
2. 뒤로 내딛는 런지 (앞 무릎이 뒤 무릎보다 높음, 팔은 옆) → 크런치 0 (Task 1 `test_lunge_arms_down_not_crunch`)
3. 거울 때문에 MediaPipe 왼 · 오 번호가 바뀐 경우 → 화면 위치대로 쪽 (Task 1 `test_label_swap_uses_screen_side`)
4. 카메라에서 멀리 / 가까이 선 사람 → 같은 결과 (Task 1 `test_scale_invariant`)
5. 팔 칸이 없는 옛 기록 → replay 가 안 죽고 크런치 0 (Task 3 `test_old_log_without_arms`)

---

### Task 1: 크런치 판정 모듈

**Files:**
- Create: `Tools/vision/jellygym/oblique.py`
- Modify: `Tools/vision/tests/posegen.py` (가짜 크런치 자세 추가)
- Test: `Tools/vision/tests/test_oblique.py`

**Interfaces:**
- Produces:
  - `crunch_frame(lms, aspect=1.0) -> SimpleNamespace(side: int, lift: float, dist: float, seen: int)` — side = 더 높은 무릎의 화면 쪽 (다른 무릎보다 x 가 크면 +1), lift = (낮은 무릎 y − 높은 무릎 y) / 서 있는 다리 (엉덩이 가운데 y → 낮은 무릎 쪽 발목 y), dist = 같은 쪽 팔꿈치 (두 팔꿈치 중 그쪽 x 로 더 바깥) ~ 높은 무릎 화면 거리 (x 에 aspect 곱) / 같은 다리 길이 (팔꿈치 신뢰도 < `CR_ELBOW_VIS` 또는 없음 → `inf`), seen = lift ≥ ON 이고 dist ≤ DIST_ON 이면 side, 아니면 0. 무릎 · 발목 · 엉덩이가 없으면 모두 0 / inf
  - `class CrunchWatch`: `reset()`, `update(now, seen, lift) -> int` (1회면 ±1, 아니면 0; ready 에서 같은 seen 이 `CR_HOLD` 프레임 → done, done 에서 lift < `CR_LIFT_OFF` → ready), `busy(lift) -> bool` (done 이거나 lift > `CR_LIFT_OFF`), 속성 `reps` · `left` · `right` · `last_side` · `state`
  - `crunch_step(cw, now, lms, aspect) -> (ev: int, f)` — runner · replay 공통 1프레임
  - posegen: `crunch(side=0, lift=0.0, dist=0.15, swap=False, scale=1.0, elbow_vis=0.99, cross=False, arms='head', both_knees=0.0) -> lms`

- [ ] **Step 1: 테스트 쓰기** `test_oblique.py`: `test_standing_no_crunch` (0회) · `test_left_crunch` (−1 한 번) · `test_right_crunch` (+1 한 번) · `test_knee_only_not_crunch` (lift 0.5, 팔꿈치 머리 옆 → 0) · `test_elbow_down_knee_low_not_crunch` · `test_hold_counts_once` (30프레임 유지 → 1) · `test_alternate` (왼 · 오 · 왼 = −1 +1 −1) · `test_must_lower_knee` (내리지 않고 다시 → 1회) · `test_squat_not_crunch` · `test_lunge_arms_down_not_crunch` · `test_label_swap_uses_screen_side` · `test_cross_body_not_counted` · `test_elbow_hidden_not_counted` · `test_one_frame_glitch_ignored` · `test_old_lean_stretch_not_counted` · `test_scale_invariant` (scale 0.6 · 1.4) · `test_busy_while_knee_up` · `test_reset` · `test_python311_syntax`
- [ ] **Step 2: 돌려서 실패 확인** — `python -m unittest tests.test_oblique` → ImportError (모듈 없음)
- [ ] **Step 3: `jellygym/oblique.py` 구현** (위 Interfaces 그대로)
- [ ] **Step 4: 전체 테스트** — `python -m unittest discover -s tests` → 모두 OK (전 60 + 새 것)

### Task 2: runner_pose.py 잇기

**Files:**
- Modify: `Tools/vision/runner_pose.py` (상수 34-40, 상태 256-259, 프레임 계산 319-355, 점프 · 숙이기 막기 474-476, 스트레치 상태 기계 491-504, HUD 532-534, 캘리브레이션 끝 382, 추적 끊김 405-408)
- Test: `Tools/vision/tests/test_runner_wiring.py`

**Interfaces:**
- Consumes: Task 1 `crunch_step`, `CrunchWatch`, `CR_*`

- [ ] **Step 1: 테스트 바꾸기**: `test_imports` 에 `from jellygym.oblique import`, 새 `test_crunch_wired` (`crunch_step(cw, ` 가 화면 표시 줄 전 `if tracking:` 안, `osc.send_message('/jelly/stretch', ev)`, `cw.reset()` 2번 이상, `LEAN_ON` · `arm_up` · `st_state` 없음), `test_old_constants_kept` 에서 `LEAN_ON` 줄 빼기
- [ ] **Step 2: 실패 확인** — 새 assert 들 FAIL
- [ ] **Step 3: runner_pose.py 고치기** — 크런치 중 (`cw.busy(lift)`) 점프 · 숙이기 막기, 깜빡 글자 `OBLIQUE LEFT` / `OBLIQUE RIGHT`, run.bat HUD 줄 (lift · dist / 기준값), 추적 끊김 · 캘리브레이션 끝에 `cw.reset()`
- [ ] **Step 4: 전체 테스트 OK**

### Task 3: 기록 · 다시 돌려 보기

**Files:**
- Modify: `Tools/vision/jellygym/poselog.py` (`ARM_IDS = (13, 14, 15, 16)`, HEADER 의 wz 뒤 · ev 앞, `row_landmarks` 가 있으면 채움)
- Modify: `Docs/AI_Handoff/claude_tools/pose_replay.py` (크런치도 `crunch_step` 으로, 결과 `crunches`, 출력 줄, 바꿔 볼 이름에 `CR_*`)
- Test: `Tools/vision/tests/test_poselog.py`

- [ ] **Step 1: 테스트**: `test_arm_columns_roundtrip` · `test_old_log_without_arms` · `test_replay_crunches` (왼 2 · 오 1) · `test_replay_crunch_consts` (`CR_DIST_ON=0.05` → 0)
- [ ] **Step 2: 실패 확인**
- [ ] **Step 3: 구현** — `good` 은 지금처럼 9점 (`POSE_IDS`) 만
- [ ] **Step 4: 전체 테스트 OK**

### Task 4: 진짜 runner_pose.py 끝까지 돌려 보기 (일회용, 커밋 안 함)
- [ ] 가짜 cv2 · mediapipe · pythonosc · 카메라 · 시계로 runner_pose.py 를 그대로 실행: 서 있기 4초 (캘리브레이션) → 왼 크런치 → 서기 → 오른 크런치 → 스쿼트 1번
- [ ] 기대: OSC `/jelly/stretch` −1 · +1 (그 순서로 한 번씩), `/jelly/jump` · `/jelly/duck` 0, 스쿼트는 squatdown · squatup 한 번씩, 예외 없음

### Task 5: PC · Play
- [ ] 파일 보내기 → 다시 받아 md5, PC 사본 (CRLF) 으로 테스트 OK
- [ ] Play 연기 테스트 (L_MainStage): runtime.log 에 파이썬 오류 없음, pose_log.csv 머리에 팔 칸, Stop

### Task 6: 옛 동작 대사 (언리얼)
- [ ] 찾기: 훈련소 `ExCues[3]`, 튜토리얼 트리거 `BunnyLine` (L_JellyRoom), 그 밖 "기울" · "늘려" · "머리 위"
- [ ] 안전 확인 (Play 꺼짐, 커밋 뒤 바뀐 에셋 0) 뒤 글자만 바꾸고 컴파일 · 저장, 다시 읽어 확인. 맵을 바꿔야 하는데 저장 안 된 것이 있으면 하지 않고 기록

### Task 7: 문서 · 커밋 목록
- [ ] HANDOFF 25장 (+ 소리 원인 한 줄), CLAUDE.md, PROJECT_MAP, claude_tools/README, 커밋 명령 (파일 하나하나)
