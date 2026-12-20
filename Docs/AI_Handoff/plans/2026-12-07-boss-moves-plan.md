# 보스전 동작 바꾸기 (사이드 런지 · 크로스 크런치) + 훈련소 연습 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 보스전 줄 이동을 사이드 런지로, 펀치를 크로스 크런치로 바꾸고 (파이썬 판정 2개 + 새 OSC 2개), 두 동작을 훈련소 운동 추가 목록에서 연습할 수 있게 한다.

**Architecture:** 판정은 `Tools/vision/jellygym/` 의 계산 전용 모듈 (새 `sidelunge.py`, `oblique.py` 에 크로스 크런치, 사이드 런지 중 스쿼트를 막으려고 스쿼트 상태 머신을 새 `squat.py` 로 꺼냄) 을 `runner_pose.py` 와 `pose_replay.py` 가 같이 쓴다. 언리얼은 `BP_GameManager` 보스 Switch 에 새 신호 2개, `BP_BossArena` 펀치 입구를 바꾸고, 훈련소는 운동 번호 5 · 6 을 모든 운동 배열 · 위젯에 더한다. BP 는 새 빌더 `claude_tools/build_boss_moves.py` (단계별, 다시 돌려도 됨) 로 고친다.

**Tech Stack:** 파이썬 3.11 (unittest, 가짜 자세 `tests/posegen.py`), Pillow (아이콘), UE 5.8.4 에디터 파이썬 (`bp_build_helpers.py` · UMGToolSet), Play 자동 테스트 (가짜 OSC: `pie_shadow_test.py` · `pie_train_test.py` · `pie_setup_test.py` 방식).

**Spec:** `Docs/AI_Handoff/specs/2026-12-07-boss-moves-design.md` (사용자 승인 12/07 02:02, 세는 법 번호만 계획 때 바로잡음)

## Global Constraints
- 브랜치 `ue58`, 지금 HEAD `833cca1` (39장, push 완료). 커밋 · push 는 사용자가 Git Bash 로, 메시지는 한국어. `git add .` 금지 (CLAUDE.md "커밋하지 않는 파일")
- BP 를 고치기 전: `IsPIERunning` false, 고칠 에셋이 `833cca1` 뒤로 안 바뀜 (`dirty_check.py` 0) → 새 커밋 없이 진행 (18-5 선례), 바뀐 것이 있으면 사용자에게 커밋부터 부탁
- 저장: L_MainStage · L_JellyRoom · L_Art 는 저장 안 함. L_Home 은 `HomeManager` 인스턴스 배열 때문에 저장 (18-8 선례)
- 기준값 (설계 5-1 · 5-2): `SL_WIDE` 0.45 · `SL_BENT` 140.0 · `SL_STRAIGHT` 155.0 · `SL_DOWN` 0.10 · `SL_UP` 0.05 · `SL_HOLD` 2 · `CX_DIST_ON` 0.35 · `CX_HOLD` 2 (무릎 들기는 `CR_LIFT_ON` · `CR_LIFT_OFF` 그대로)
- 새 OSC: `/jelly/sidelunge` ±1, `/jelly/crosscrunch` ±1 (−1 = 화면 왼쪽 = 플레이어 왼쪽, 거울 화면). 기존 신호 · 기존 기준값 · 옛 상수 줄은 그대로 (`test_old_constants_kept`)
- `jellygym/` 는 계산만 (cv2 · numpy · OSC 없음), 파이썬 3.11 문법
- 글자 (설계 그대로): 레이저 카드 "레이저 공격!" / "사이드 런지로 피하기", 공격 카드 "버니 공격!" / "크로스 크런치로 펀치", 첫 레이저 "레이저다! 옆으로 크게 내딛어 앉아서 피해!" (2.5초), 첫 공격 "무릎을 들고 반대쪽 팔꿈치로 콩! 크로스 크런치로 때리자!" (2.5초), 둘 다 목소리 없음 · 그 보스전에서 처음 한 번
- 훈련소: 운동 번호 5 = 사이드 런지, 6 = 크로스 크런치. **세는 법 (`ExKinds`) 은 5 · 6** (설계 표의 4 · 5 는 4 가 이미 런지 카메라라 바로잡음). 이름 · 횟수 · 부위 · 대사 = 설계 5-5 표, `ExAnims` = `Idle_V3`
- 사용자 저장 (`Locker.sav` · `Training.sav`) 은 `save_guard.py` backup / restore 로 지킴, 지우거나 바꾸지 않음
- 화면 사진은 에디터 창이 떠 있을 때만, 보낼 때 사용자 웹캠 칸은 가림. `PressKey` · `read_graph_dsl` 금지. 겹치는 type id 는 클래스를 4번째 인자로. 새 BP 변수 뒤 Play 테스트 전에 `sync_instance_defaults.py`

## Review Focus
1. 천천히 내려가는 사이드 런지 (무릎이 늦게 굽음) → 사이드 런지 자세가 잡히기 전에 엉덩이가 스쿼트 선을 넘지 않으면 `squatdown` 안 나감 (Task 2 `test_slow_side_lunge_no_squat`)
2. 캘리브레이션 뒤 카메라에 가까이 · 멀리 섬 → 벌어짐은 지금 프레임 다리 길이로 나눠서 같은 동작이면 같은 값, 그냥 서 있으면 안 셈 (Task 2 `test_scale_invariant`)
3. 두 팔꿈치가 다 무릎 가까이 온 엉성한 자세 → 오블리크 · 크로스 크런치 중 더 가까운 쪽 하나만, 둘 다는 절대 안 나감 (Task 3 `test_closer_elbow_wins`)
4. 보스전 중 오블리크 (`stretch`) · 공격 중 스쿼트 · 공격 밖 크로스 크런치 → 버니가 안 움직이고 펀치 안 함, 바람 스쿼트는 그대로 (Task 7 Play `stretch_ignored` · `squat_ignored` · `cross_outside` · `wind_ok`)
5. 옛 기록 · 옛 저장: `base_width` 칸이 없는 `pose_log.csv` 도 다시 돌려 봄, 운동 0 ~ 4 만 있는 `Training.sav` 기록 · 달력이 그대로 (Task 5 `test_old_log_without_base_width`, Task 8 `oldsave`)

---

### Task 1: 스쿼트 상태 머신을 `squat.py` 로 (동작 그대로)

**Files:**
- Create: `Tools/vision/jellygym/squat.py`, `Tools/vision/tests/test_squat.py`
- Modify: `Tools/vision/runner_pose.py` (스쿼트 상태 머신 블록, 약 421 ~ 442줄)

**Interfaces:**
- Produces: `squat_step(state: str, depth: float, blocked: bool, start: float, down: float, up: float) -> tuple[str, str | None]` — state 는 'stand' / 'descend' / 'down', 돌려주는 사건 = 'down' (descend 에서 depth ≥ down) / 'fail' (descend 에서 depth < up) / 'up' (down 에서 depth < up) / None. `blocked` 이면 'descend' → 'stand' (사건 없음), 'stand' · 'down' 은 그대로 (사건 없음)

- [ ] **Step 1: 테스트** `test_squat.py` (기준값은 runner 와 같은 0.10 · 0.29 · 0.10 을 넘김): `test_full_squat` 0 → 0.35 → 0 = ['down', 'up'] · `test_shallow` 0 → 0.2 → 0 = ['fail'] · `test_standing` = [] · `test_blocked_descend_silent` (0.2 에서 blocked → 'stand', 사건 없음, 그 뒤 blocked 풀고 0 으로 와도 []) · `test_blocked_down_holds` ('down' 에서 blocked 동안 0 으로 와도 사건 없음, 풀리면 'up') · `test_edges` (depth = down 정확히 → 'down', up 정확히 → 안 일어남) · `test_python311_syntax`
- [ ] **Step 2:** `python -m unittest tests.test_squat` → Expected: ImportError (모듈 없음)
- [ ] **Step 3:** `squat.py` 에 `squat_step` (runner 의 지금 if / elif 를 그대로 옮김 + blocked 규칙)
- [ ] **Step 4:** runner 의 상태 머신을 `sq_state, sq_ev = squat_step(sq_state, depth, side_lunging, SQ_START, SQ_DOWN, SQ_UP)` + 사건별로 지금과 같은 OSC · flash · print · `sq_count` 로 바꿈. 이 Task 에서는 `side_lunging = False` 한 줄을 바로 위에 둠 (Task 4 가 바꿈)
- [ ] **Step 5:** `python -m unittest discover -s tests` → Expected: 91 + 새 테스트 모두 OK (`test_runner_wiring` 그대로 통과)

### Task 2: 사이드 런지 판정 `sidelunge.py`

**Files:**
- Create: `Tools/vision/jellygym/sidelunge.py`, `Tools/vision/tests/test_sidelunge.py`
- Modify: `Tools/vision/tests/posegen.py` (가짜 자세 2개)

**Interfaces:**
- Consumes: `squat_step` (Task 1), `jellygym.lunge.lunge_step` · `StandBase` · `LungeWatch`, `jellygym.oblique.crunch_step` (섞임 테스트)
- Produces:
  - 상수 `SL_WIDE` · `SL_BENT` · `SL_STRAIGHT` · `SL_DOWN` · `SL_UP` · `SL_HOLD` (Global Constraints 값)
  - `stand_width(lms, aspect) -> float` = 두 발목 화면 x 거리 × aspect / 지금 다리 길이 (두 다리 중 긴 쪽의 엉덩이 → 발목 화면 거리, x 에 aspect). 랜드마크가 없으면 0.0
  - `SideFrame` (NamedTuple: `width` (= stand_width − base_width) · `bent` · `straight` (두 무릎 각도 중 작은 · 큰 것, 도, 엉덩이–무릎–발목, x 에 aspect) · `depth` (= (엉덩이 가운데 y − stand_hip) / leg) · `side` (굽힌 다리 발목이 다른 발목보다 화면 왼쪽 −1 / 오른쪽 +1) · `stance` (width ≥ SL_WIDE and bent < SL_BENT and straight > SL_STRAIGHT) · `seen` (stance and depth ≥ SL_DOWN 이면 side, 아니면 0)), `SL_NO_FRAME` (모두 0 · stance False)
  - `side_frame(lms, aspect, stand_hip, leg, base_width) -> SideFrame` (번호 묶음 (23, 25, 27) · (24, 26, 28) 은 위치로만, None · 칸 모자람 → `SL_NO_FRAME`)
  - `SideLungeWatch`: `reps` · `left` · `right` · `last_side` · `state` ('ready' / 'done'), `reset()` (진행 중인 것만), `busy(f) -> bool` (= state == 'done' or f.stance), `update(now, f) -> int` (ready 에서 같은 쪽 seen 이 SL_HOLD 프레임 → 그 프레임에 ±1 = **바닥에서 바로**, done 에서 depth < SL_UP 이면 ready)
  - `side_lunge_step(sw, now, lms, aspect, stand_hip, leg, base_width) -> tuple[int, SideFrame]`
  - posegen: `side_lunge_body(side=-1, width=1.0, depth=0.2, bend=110.0, arms='chest', swap=False, scale=1.0)` (width = 두 발목 x 거리 / 다리 길이, 곧은 다리는 엉덩이 → 발목 직선, `side_frame(lms, 1.0, 0.5, 0.4, 0.25)` 로 재면 width ≈ 인자 − 0.25 · bent ≈ bend (±1°) · straight ≥ 170 · depth ≈ 인자 · side = 인자), `wide_squat_body(depth=0.3, width=1.0)` (두 무릎이 같이 굽음, 두 각도 차 < 10°). `arms='chest'` = 두 손목 · 팔꿈치가 가슴 앞

- [ ] **Step 1: 테스트** (20 fps 로 `side_lunge_step` 에 넣는 `play()`, 서 있기 `_body` base_width 0.25):
  - `test_frame_values` · `test_standing_frame` (width ≈ 0, stance False) · `test_missing_points` · `test_aspect` (640/480 에서도 같은 결과)
  - `test_left` = [−1] · `test_right` = [1] · `test_alternate` L R L · `test_hold_counts_once` (바닥 60프레임) · `test_must_rise` (일어나지 않고 반대쪽으로 옮겨도 안 셈, 일어난 뒤엔 셈) · `test_signal_at_bottom` (사건 프레임 < 일어나기 시작한 프레임) · `test_one_frame_glitch`
  - `test_edges`: width SL_WIDE + 0.02 셈 / − 0.05 안 셈, bent SL_BENT − 3 셈 / + 5 안 셈, depth SL_DOWN + 0.02 셈 / − 0.03 안 셈
  - `test_label_swap_uses_screen_side` · `test_scale_invariant` (scale 0.6 · 1.4 에서 L R 그대로, scale 1.4 로 서 있기만 = [])
  - 섞임: `test_not_wide_stand` (넓게 서서 무릎 안 굽힘) · `test_not_wide_squat` · `test_not_squat` · `test_not_back_lunge` (`lunge_body` 양쪽) · `test_not_crunch` (`crunch` · cross=True) 모두 [] / `test_side_lunge_not_back_lunge` (사이드 런지 줄을 `lunge_step` 에 → 'rep' 없음) · `test_side_lunge_not_crunch` (`crunch_step` → 0 만)
  - 스쿼트 막기 (runner 처럼 depth_cal = (엉덩이 y − 0.5) / 0.4 를 `squat_step(…, busy, 0.10, 0.29, 0.10)` 에): `test_side_lunge_blocks_squat` (깊이 0.32 사이드 런지 → 스쿼트 사건 []; 같은 줄을 blocked=False 로 → 'down' 이 나옴 = 테스트가 의미 있음) · `test_slow_side_lunge_no_squat` (bend 150 으로 깊이 0.2 까지 → bend 110 · 깊이 0.32 → 일어남: 스쿼트 사건 [] — Review Focus 1) · `test_wide_squat_still_squats` (['down', 'up'])
  - `test_busy` (서 있기 False, stance True, 1회 뒤 일어날 때까지 True) · `test_counts_and_reset` · `test_python311_syntax` (sidelunge.py · posegen.py)
- [ ] **Step 2:** `python -m unittest tests.test_sidelunge` → Expected: ImportError
- [ ] **Step 3:** posegen 두 함수 → `test_frame_values` 의 자세 값만 먼저 맞춤 (가짜 자세가 틀리면 나머지가 다 무의미)
- [ ] **Step 4:** `sidelunge.py` 구현 → `python -m unittest tests.test_sidelunge` → Expected: 모두 OK
- [ ] **Step 5:** 일부러 넣은 버그 4개로 잡히는지 (HOLD 1 · 쪽을 27번 고정 · 일어나기 조건 없음 · 곧은 다리 조건 없음) → 각각 실패 확인 후 되돌림
- [ ] **Step 6:** `python -m unittest discover -s tests` → Expected: 모두 OK

### Task 3: 크로스 크런치 판정 (`oblique.py`)

**Files:**
- Modify: `Tools/vision/jellygym/oblique.py`, `Tools/vision/tests/posegen.py` (`crunch`), `Tools/vision/tests/test_oblique.py`

**Interfaces:**
- Produces:
  - 상수 `CX_DIST_ON` 0.35 · `CX_HOLD` 2
  - `crunch_frame` 결과에 `cross` (든 무릎 ~ **반대쪽** 팔꿈치 거리 / 다리, 못 보면 inf) · `xseen` 더함. lift ≥ CR_LIFT_ON 일 때 같은 쪽이 더 가깝거나 같으면 (dist ≤ cross) `seen` = 쪽 if dist ≤ CR_DIST_ON, 반대쪽이 더 가까우면 `xseen` = 쪽 if cross ≤ CX_DIST_ON. 한 프레임에 둘 중 하나만. `NO_FRAME` 에 cross inf · xseen 0
  - `CrossWatch(CrunchWatch)` (HOLD 만 CX_HOLD, 실행 때 모듈 값을 읽음 — replay 가 바꿀 수 있게), `cross_step(xw, now, f) -> int` = `xw.update(now, f.xseen, f.lift)` (crunch_step 이 잰 f 를 그대로 씀)
  - posegen `crunch(…, dist2=None)`: 움직이지 않는 팔꿈치도 무릎 위 dist2 에 둠. `elbow_vis` 는 움직이는 팔꿈치 (cross 면 반대쪽) 에 적용

- [ ] **Step 1: 테스트** (`play_x()` = crunch_step 뒤 cross_step): `test_cross_frame_values` (side −1, cross ≈ 0.15, xseen −1, seen 0) · `test_left_cross` · `test_right_cross` · `test_cross_alternate` · `test_cross_hold_once` · `test_cross_must_lower_knee` · `test_cross_edges` (CX_DIST_ON − 0.02 셈 / + 0.05 안 셈) · `test_cross_label_swap` · `test_cross_elbow_hidden` (0.1 안 셈 · 0.4 셈) · `test_oblique_not_cross` (오블리크 `rep` → play_x []) · `test_closer_elbow_wins` (같은 쪽 0.10 · 반대 0.20 → 오블리크만, 바꾸면 크로스만, 어느 쪽도 둘 다 안 나옴 — Review Focus 3) · `test_cross_not_squat_lunge_lean` · `test_cross_busy`. 기존 `test_cross_body_not_counted` 는 그대로 둠 (오블리크로는 안 셈)
- [ ] **Step 2:** 실행 → Expected: AttributeError / ImportError (cross_step 없음)
- [ ] **Step 3:** 구현 → `python -m unittest tests.test_oblique` → Expected: 모두 OK
- [ ] **Step 4:** 일부러 넣은 버그 3개 (가까운 팔꿈치 비교 없음 · CX_HOLD 1 · 반대쪽 팔꿈치 신뢰도 무시) → 실패 확인 후 되돌림
- [ ] **Step 5:** `python -m unittest discover -s tests` → Expected: 모두 OK

### Task 4: `runner_pose.py` 연결

**Files:**
- Modify: `Tools/vision/runner_pose.py`, `Tools/vision/tests/test_runner_wiring.py`

**Interfaces:**
- Consumes: Task 1 · 2 · 3 의 이름 그대로
- Produces: OSC `/jelly/sidelunge` ±1 · `/jelly/crosscrunch` ±1, 깜빡 글자 `SIDE LUNGE L` / `SIDE LUNGE R` / `CROSS CRUNCH L` / `CROSS CRUNCH R` (언리얼 카메라 칸 사건 글자로도 감), `base_width` (캘리브레이션 평균)

- [ ] **Step 1: 테스트** (`test_runner_wiring.py` 에 더함): `test_side_lunge_wired` (가져오기, `sl_ev, sf = side_lunge_step(slw, time.time(), lms, w / h, sb.hip, leg, base_width)` 1번, `side_lunging = slw.busy(sf)` 가 `squat_step(` 보다 앞, 둘 다 `if tracking:` 판정 칸 안, `/jelly/sidelunge` 1번) · `test_squat_uses_squat_step` (`sq_state, sq_ev = squat_step(sq_state, depth, side_lunging, SQ_START, SQ_DOWN, SQ_UP)` 1번, 옛 `if sq_state == 'stand':\n                    if depth > SQ_START:` 없음, squatdown · squatfail · squatup OSC 글자 그대로) · `test_cross_wired` (`cx_ev = cross_step(xw, time.time(), cf)` 가 crunch_step 바로 다음, `crunching = cw.busy(cf.lift) or xw.busy(cf.lift)`, `/jelly/crosscrunch` 1번) · `test_jump_duck_blocked` (`if vpose == 'neutral' and not crunching and not side_lunging:`) · `test_new_resets` (`slw.reset()` · `xw.reset()` 각 2번 이상) · `test_base_width_from_calibration` (`stand_width(lms, w / h)` 가 samples 에, `base_width` 평균이 '캘리브레이션 완료' 앞) · `sf = SL_NO_FRAME` 기본값. 기존 `test_crunch_wired` 의 `"if vpose == 'neutral' and not crunching:"` 글자는 새 줄로 바꿈 (일부러 바꾼 것)
- [ ] **Step 2:** 실행 → Expected: 새 테스트 FAIL
- [ ] **Step 3:** runner 고침: 가져오기 · `slw = SideLungeWatch()` · `xw = CrossWatch()` · `base_width = 0.0` · 캘리브레이션 samples 7번째 칸 · reset 4곳 · 판정 칸 (`side_lunge_step` → `squat_step` → … → crunch_step → cross_step → 점프 · 숙이기 막기 → OSC) · HUD 상자 높이 270 → 330 + 두 줄 (y 290 `SIDELUNGE n (Ln/Rn) state  w +0.00/0.45 knee 000/140-000/155 d +0.00/0.10`, y 320 `CROSS n (Ln/Rn) state  lift +0.00/0.30 cross 0.00/0.35`) · `plog.write` base 에 `base_width`
- [ ] **Step 4:** `python -m unittest discover -s tests` → Expected: 모두 OK

### Task 5: 기록 · 다시 돌려 보기 + PC 에 올리기

**Files:**
- Modify: `Tools/vision/jellygym/poselog.py`, `Docs/AI_Handoff/claude_tools/pose_replay.py`, `Tools/vision/tests/test_poselog.py`

**Interfaces:**
- Produces: `HEADER` 에 `base_width` (`base_stagz` 다음), `PoseLog.write(…, base, …)` 의 base 는 4칸 또는 5칸 (없으면 0.0). `replay()` 결과에 `'sidelunges': [(t, side, width, bent, depth)]` · `'crosses': [(t, side, lift, cross)]` · `'squats': [(t, ev)]` (사이드 런지가 막은 뒤 남은 스쿼트 사건, 기준값 SQ_START 0.10 · SQ_DOWN 0.29 · SQ_UP 0.10 사본), raise 결과에 `CROSS L` / `CROSS R`. `NAMES` 에 `SL_*` 6개 · `CX_DIST_ON` · `CX_HOLD`. 출력에 "side lunge" · "cross crunch" · "squat events" 칸. 판정 순서는 runner 와 같게 (추적 중 · good 줄: side_lunge_step → squat_step → crunch_step → cross_step, 그 뒤 lunge_step)

- [ ] **Step 1: 테스트**: `test_base_width_roundtrip` · `test_old_base_tuple_still_writes` (4칸 base → base_width 0) · `test_old_log_without_base_width` (칸을 뺀 CSV 도 replay 됨 — Review Focus 5) · `test_replay_side_lunges` (가짜 사이드 런지 L R 기록 → sidelunges [−1, 1], squats []) · `test_replay_crosses` · `test_replay_side_consts` (`SL_WIDE` 를 크게 → 0번) · `test_replay_main_prints_new_sections`
- [ ] **Step 2:** 실행 → Expected: FAIL
- [ ] **Step 3:** 구현 → `python -m unittest discover -s tests` → Expected: 모두 OK
- [ ] **Step 4:** 바뀐 · 새 파일 12개 (Task 1 ~ 5) 를 PC 로 (`device_commit_files`, 받아 둔 mtime 으로) → 다시 받아서 (CRLF 사본) 같은 명령 → Expected: 같은 수 OK. 커밋은 Task 9 에서 한 번에

### Task 6: 아이콘 그림 + 가져오기 + 튜토리얼 오블리크 확인

**Files:**
- Create: `Docs/UI_Source/GameHUD/tools/make_team_move_icons.py`, `Docs/UI_Source/GameHUD/source/team_icons/` (팀 원본 5장 그대로), `Docs/UI_Source/GameHUD/textures/T_GH_Card_SideLunge.png` · `T_GH_Card_CrossCrunch.png`, `Docs/UI_Source/Training/textures/T_UI_Ex_SideLunge.png` · `T_UI_Ex_CrossCrunch.png` · `T_UI_ExSq_SideLunge.png` · `T_UI_ExSq_CrossCrunch.png`
- Modify (그림만 다시): `T_GH_Card_Oblique_L.png` · `_R.png`, `T_GH_Demo_Oblique_L.png` · `_R.png`; `Docs/UI_Source/GameHUD/tools/make_oblique_sides.py` (맨 위에 "12/07 부터 make_team_move_icons.py — 돌리지 말 것")
- Create: `Docs/AI_Handoff/claude_tools/build_boss_moves.py` (로그 `CLAUDE| BMV`, `Saved/ClaudeSurvey/bossmoves/check.json`, 이 Task 에서 'check' · 'tex')

**Interfaces:**
- Produces (에셋): `/Game/_Jelly/UI/Textures/GameHUD/T_GH_Card_SideLunge` · `T_GH_Card_CrossCrunch` (+ Oblique_L/_R · Demo_L/_R 다시 가져옴, 이름 그대로), `/Game/_Jelly/Home/UI/Textures/T_UI_Ex_SideLunge` · `T_UI_Ex_CrossCrunch` · `T_UI_ExSq_SideLunge` · `T_UI_ExSq_CrossCrunch`
- 그림 규칙: 카드 = 팀 아이콘을 알파 bbox 로 자르고 높이 102 로 같은 비율 축소 (`T_GH_Card_SideLunge` ← `icon_side_lunge_right`, `CrossCrunch` ← `icon_cross_crunch`, `Oblique_L` ← `icon_oblique_left`, `Oblique_R` ← `icon_oblique_right`). 시범 = `T_GH_Demo_Oblique.png` (UI 팀 그림, 화면 왼쪽 무릎) 이 새 `_L`, 좌우 뒤집은 것이 새 `_R` (설계 6-1). 훈련 `T_UI_Ex_*` = 팀 아이콘 bbox 자름 (크기 그대로), `T_UI_ExSq_*` = `make_hud_tex.py` 방식 (높이 2 × h, 128 정사각 가운데, h: 사이드 런지 50 · 크로스 크런치 55). 가져오기 설정은 같은 줄의 기존 에셋 (`T_GH_Card_Lunge` · `T_UI_Ex_Lunge` · `T_UI_ExSq_Lunge`) 에서 그대로 복사, 다시 가져오는 4장은 자기 설정 유지

- [ ] **Step 1:** 'check' 를 씀 (읽기만): 위 에셋 있음 / 없음 + 크기 · 압축 · 밉 · 그룹, GM · BossArena · WBP_Subtitle · 훈련 BP 의 이번 일 관련 값 (Task 7 · 8 Step 1 이 칸을 더함) → 실행 → Expected: 새 6장 missing
- [ ] **Step 2:** `make_team_move_icons.py <프로젝트 폴더>` (컨테이너) → 미리 보기 한 장 (`Docs/UI_Source/GameHUD/preview/team_move_icons.png`: 새 그림 10장 + 옛 카드 · 시범 나란히) 으로 쪽 · 여백 확인 → PC 로
- [ ] **Step 3:** 'tex' → 'check' → Expected: 10장 ok, 카드 높이 102, ExSq 128 × 128, 설정이 짝 에셋과 같음
- [ ] **Step 4:** 튜토리얼 회귀: L_JellyRoom 에서 `pie_oblique_test.py` (35장, 'pre' / 'post' 감싸기) → Expected: 7 / 7 PASS (텍스처 이름은 그대로), 연습 패널 사진에서 오른쪽 연습 = 무릎이 화면 오른쪽

### Task 7: 보스전 BP + Play 테스트

**Files:**
- Modify (에셋): `BP_GameManager`, `BP_BossArena`, `WBP_Subtitle`
- Modify: `build_boss_moves.py` (단계 'gm' · 'arena' · 'subtitle', 'check' 칸)
- Create: `Docs/AI_Handoff/claude_tools/pie_boss_moves_test.py` (`pie_shadow_test.py` 운전을 바탕으로, 로그 `CLAUDE| BMT`, `Saved/ClaudeSurvey/bossmoves/boss_test.json`)

**Interfaces:**
- Consumes: OSC 이름 (Task 4), `T_GH_Card_SideLunge` · `T_GH_Card_CrossCrunch` (Task 6)
- Produces:
  - `BP_GameManager` 보스 `Switch on String`: 새 칸 `sidelunge` → `BossStretch(Dir)` (Dir 는 지금 `stretch` 칸과 같은 데이터에서), `crosscrunch` → `BossCrossCrunch`, `stretch` 칸은 지움 (Default 비어 있음 = 무시). 키 **X** (안 쓰는 키인지 'check' 가 확인, 쓰이면 Y → Z 순서로 고르고 ledger) ▷ Pressed → Branch(BossActive) ─True▷→ BossArena.`BossCrossCrunch`
  - `BP_BossArena`: 새 이벤트 `BossCrossCrunch` ─▷→ Branch(`AttackOn`) ─True▷→ `DoPunch` (스쿼트 펀치가 쓰던 그 노드 묶음 그대로), `BossSquatDown` 의 `AttackOn` True 갈래는 아무것도 안 함 (False 갈래 · 바람은 그대로). 변수 `LaserTipDone` · `AttackTipDone` (bool, 기본 false). `StartLaser` 의 `Say` = Select(LaserTipDone: 옛 줄 2.0초 / 새 줄 2.5초) 뒤 Set LaserTipDone true. `StartAttackTurn` 의 `ShowActionCard` 바로 뒤 Branch(AttackTipDone) ─False▷→ Set true ─▷→ Say (새 줄, 2.5) — 2.2초 재촉 (BS_14, 펀치 0번일 때만) 은 그대로 둬서 그때만 자막이 바뀜 (Claude 결정). 카드 ActionName "사이드 런지로 피하기" · "크로스 크런치로 펀치"
  - `WBP_Subtitle.CardIconFor`: 맨 앞에 이름이 '사이드 런지' 또는 '가운데 줄로 이동' 을 품으면 `T_GH_Card_SideLunge`, '크로스 크런치' 면 `T_GH_Card_CrossCrunch` (지금 '런지' · '줄' 검사보다 먼저)

- [ ] **Step 1:** 'check' 칸 더함: 보스 Switch 칸 이름, `BossCrossCrunch` 있음 · 그 갈래, `BossSquatDown` AttackOn True 에 이어진 노드 수, 두 변수, 카드 글자 2개, `StartLaser` · `StartAttackTurn` 의 새 줄, `CardIconFor` 첫 검사 3개, GM 키 목록 → 실행 → Expected: 모두 "옛 값" (RED 기록)
- [ ] **Step 2:** `pie_boss_moves_test.py` 를 씀 (가짜 OSC 7000, `VT='pre'` 뒤 L_MainStage StartPIE): 메인 시작 → 허리 돌리기 5 → `DebugJumpToBoss` → 바람 (스쿼트, `wind_ok`) · 그동안 crosscrunch −1 (`cross_outside`: AttackHits · 체력 그대로) → 레이저 1: 카드 이름 · 카드 그림 (`laser_card`), 자막 = 새 줄 (`laser_tip1`), 경고 중 stretch +1 → 0.6초 뒤 줄 그대로 (`stretch_ignored`), sidelunge +1 · −1 · +1 로 피함 (`sidelunge_moves`) → 부품: 버니가 옆 줄일 때 카드 그림 = SideLunge (`part_card`) → 가운데로 sidelunge → jumpsquat → 공격 1: 카드 이름 · 그림 (`attack_card`), 첫 공격 자막 (`attack_tip1`), squatdown · squatup ×2 → AttackHits 그대로 (`squat_ignored`), crosscrunch ±1 ×4 → 체력 −4 (`cross_punch`) → 다음 레이저: 자막 = 옛 줄 (`laser_tip2`) → 공격 2: 새 자막 없음 (`attack_tip2`) → 크로스 크런치로 체력 0 (`defeated`). 각 이름은 결과 JSON 의 PASS / FAIL 한 줄, 장면마다 SceneCapture + 창이 보이면 `shot showui`
- [ ] **Step 3:** 고치기 전에 테스트 실행 → Expected: `laser_card` · `laser_tip1` · `stretch_ignored` · `sidelunge_moves` · `attack_card` · `attack_tip1` · `squat_ignored` · `cross_punch` FAIL (RED), `wind_ok` PASS
- [ ] **Step 4:** 'gm' · 'arena' · 'subtitle' (L_Home 에서, 큰 BP 는 새 노드를 다 만든 뒤 옛 연결을 바꿈, 컴파일 오류 0) → `sync_instance_defaults.py` (L_MainStage, 저장 안 함) → 'check' → Expected: 모두 "새 값"
- [ ] **Step 5:** Play 테스트 다시 → Expected: 모든 이름 PASS, 사진에서 카드 아이콘 · 자막 줄바꿈 확인 → StopPIE → 'post' → `dirty_check` (L_MainStage · BP 컴파일 표시 말고 0)

### Task 8: 훈련소 운동 5 · 6 + Play 테스트

**Files:**
- Modify (에셋): `BP_HomeManager`, `WBP_TrainingHUD`, `WBP_TrainingSetup`, `WBP_TrainComplete`, `L_Home` (HomeManager 인스턴스)
- Modify: `build_boss_moves.py` (단계 'home' · 'hud' · 'setup' · 'done' · 'level', 'check' 칸), `pie_train_test.py` (순서 `moves` · `oldsave`), `pie_setup_test.py` (순서 `moves`)

**Interfaces:**
- Consumes: OSC 이름 `sidelunge` · `crosscrunch` (Task 4), 텍스처 (Task 6)
- Produces:
  - `BP_HomeManager` 배열 칸 5 · 6: `ExNames` 사이드 런지 · 크로스 크런치 / `ExCounts` "10회 × 2" · "10회 × 2" / `ExReps` 20 · 20 / `ExTags` 하체 · 코어 / `ExIcons` `T_UI_Ex_SideLunge` · `T_UI_Ex_CrossCrunch` / `ExKinds` **5 · 6** / `ExAnims` `Idle_V3` · `Idle_V3` / `ExCues` "옆으로 크게 내딛고 그쪽 무릎을 굽혀 앉아 보자!" · "무릎을 들면서 반대쪽 팔꿈치로 콩! 번갈아 해 보자!" / `ExKcal` 0.5 · 0.3 (Claude 결정: 런지 · 오블리크와 같게)
  - `HandleMotion` 규칙 `('sidelunge', 5, AddRep(Dir))` · `('crosscrunch', 6, AddRep(Dir))` (18-8 의 `lunge` 규칙과 같은 모양)
  - "좌우 따로" 자리 = 세는 법이 3 · 5 · 6 중 하나: 'check' 가 BP_HomeManager · WBP_TrainingHUD · WBP_TrainingSetup · WBP_TrainComplete 에서 `CurKind` 또는 `ExKinds[…]` 를 3 과 비교하는 노드를 모두 찾아 목록으로 남기고 (예상: AddRep · Counted · 넘기기 · SidePill 보이기 · SidePill 글 고르기 · 완료 화면 횟수 글), 'home' · 'hud' · 'done' 이 각각을 "3 또는 5 또는 6" 으로 바꿈. SidePill 글은 오블리크와 같은 "왼쪽 n / 10  ·  오른쪽 n / 10"
  - `WBP_TrainingHUD`: 묶음 `BannerEx5` · `BannerEx6` (`BannerEx1` (긴 이름) 배치 복사, 그림 · 이름 · 부위만 바꿈) + `Banners` 에 이어 붙임, `ExIconsSq` 7칸 (`T_UI_ExSq_SideLunge` · `T_UI_ExSq_CrossCrunch`)
  - `WBP_TrainingSetup`: 줄 `Btn_Ex4` · `Btn_Ex5` (`Btn_Ex2` 배치 · 버튼 모양 복사, 다음 줄 간격 그대로, 그림 = `T_UI_Ex_*` 를 `Btn_Ex2` 그림 높이에 맞춤, 이름 · "10회 × 2"), 클릭 → `RoutineAdd(AddIds[4])` · `[5]` (기존 줄과 같은 연결), `AddIds` [0, 4, 2, 1, 5, 6]
  - `WBP_TrainComplete`: `ExIconsSq` 7칸
  - 저장: `SG_Training` 은 운동 번호를 저장하지 않음 (Days · SessDay · SessStart · SessEnd · SessSec · SessKcal · SessText) — 'check' 가 변수 목록으로 확인

- [ ] **Step 1:** 'check' 칸 더함: 배열 길이 · 칸 5 · 6 값 (CDO 와 L_Home 인스턴스 둘 다), HandleMotion 규칙, "3 과 비교" 자리 목록 · 각 자리가 5 · 6 을 받는지, 위젯 `BannerEx5` · `BannerEx6` · `Btn_Ex4` · `Btn_Ex5`, `AddIds`, `SG_Training` 변수, 운동 번호로 읽는 길이 5 배열이 더 있는지 (`RewardOrder` 는 의상 순서라 아님) → 실행 → Expected: 모두 옛 값
- [ ] **Step 2:** 테스트 순서: `pie_train_test.py` `moves` (L 상태, `Routine` = [5, 6] 으로 훈련 시작 → 배너 `BannerEx5` · 대사 · 버니 `Idle_V3` · 알약 "왼쪽 0 / 10  ·  오른쪽 0 / 10" → stretch · lunge · squatup 안 셈 → sidelunge −1 ×11 (11번째 안 셈) · +1 ×10 → "사이드 런지 끝! 다음은 크로스 크런치야!" → sidelunge 안 셈 · crosscrunch ±1 ×10 → 완료 화면 줄 이름 · "좌 10회 · 우 10회" · 그림 · 16 kcal) · `oldsave` (사용자 `Training.sav` 사본을 그대로 불러 기록 팝업 · 달력이 전과 같음 — Review Focus 5) / `pie_setup_test.py` `moves` (운동 추가 판 → 스크롤 끝 → `Btn_Ex4` · `Btn_Ex5` 보임 · 글자 · 그림 → 누르면 오늘의 훈련 줄 "사이드 런지 · 10회 × 2", "크로스 크런치 · 10회 × 2", 6개면 거절 그대로)
- [ ] **Step 3:** 고치기 전에 실행 → Expected: 새 순서 FAIL (RED), `full` · 기존 순서 PASS
- [ ] **Step 4:** 'home' · 'hud' · 'setup' · 'done' → 'level' (L_Home `HomeManager` 인스턴스에 새 배열 값 → L_Home 저장) → 'check' → Expected: 모두 새 값, 컴파일 오류 0
- [ ] **Step 5:** 테스트 다시 (`save_guard` backup → 실행 → restore) → Expected: `moves` · `oldsave` · setup `moves` PASS + `full` · `lunge` · `six` · `done6` 회귀 PASS, 사진 (`hud_sidelunge` · `hud_cross` · `setup_moves` · `done_moves`) 에서 긴 이름이 숫자 칸을 넘지 않음 → `dirty_check` 0

### Task 9: 문서 + 커밋 안내

**Files:**
- Modify: `Docs/AI_Handoff/HANDOFF.md` (맨 위 갱신 (58) + **40장**: 판정 · 신호 · 보스 · 훈련소 · 아이콘 · 테스트 · 기준값 맞추기 남음), `CLAUDE.md` (3-1 OSC 목록 · 3-2 BossArena · HomeManager · 5장), `PROJECT_MAP.md`, `claude_tools/README.md` (`build_boss_moves.py` · `pie_boss_moves_test.py` · 바뀐 테스트 순서), `Docs/UI_Source/GameHUD/README.md` (팀 아이콘), 설계 · 이 계획 (PC 에 같이)

- [ ] **Step 1:** 문서 고침 → PC 로 → 다시 받아 고친 줄 확인
- [ ] **Step 2:** 사용자에게 커밋 명령 (Git Bash, 파일 하나하나, 한국어 메시지 + Co-Authored-By · Claude-Session 줄) → 끝나면 `.git/logs/HEAD` · `origin/ue58` 로 확인

### Task 10: 웹캠 기록으로 기준값 맞추기 (사용자 필요, 설계 5-6)

**Files:**
- Modify (필요하면): `Tools/vision/jellygym/sidelunge.py` · `oblique.py` 기준값, 테스트 가장자리 값, HANDOFF 40장

- [ ] **Step 1:** 사용자: L_MainStage Play → 시작 화면에서 (캘리브레이션 3초 뒤) 사이드 런지 왼 5 · 오 5, 크로스 크런치 왼 5 · 오 5, 스쿼트 5, 오블리크 왼 3 · 오 3 (순서대로, 동작 사이 2초 쉼) → Play 끔
- [ ] **Step 2:** 그 `pose_log.csv` 를 받아 `pose_replay.py` → Expected 목표: sidelunges 왼 5 · 오 5, crosses 왼 5 · 오 5, 오블리크 3 · 3, 사이드 런지 구간의 squats 0, 스쿼트 5 = squatdown 5. 빗나가면 구간 표의 값 (width · bent · depth · cross) 으로 기준값을 정하고 다시 돌림
- [ ] **Step 3:** 기준값을 바꿨으면 테스트 가장자리 값을 맞춰 `python -m unittest discover -s tests` 모두 OK → PC 로 → 사용자 한 판 더 (보스전 레이저 · 공격) → 커밋 안내
