# 훈련소 버니 따라 하기 — 만들기 계획

> 실행: Claude 가 이 대화에서 직접 (사용자가 정한 방식, 예전 일과 같음). 단계는 체크박스.

**목표:** 훈련소 버니가 운동마다 시범 1번 → 준비 자세 → 카메라 신호마다 그 운동의 구간 1번 (좌우는 거울).
**구조:** `BP_HomeManager` 에 변수 13개 + 함수 5개를 넣고, 기존 그래프 5군데에 끼움. 새 애니 · C++ 없음.
**도구:** 에디터 파이썬 (`bp_build_helpers.py` + `wake_graph_helpers.py`), 시험은 Play 자동 테스트 (`pie_train_test.py` 위에서 가짜 OSC).
**설계:** `Docs/AI_Handoff/specs/2026-12-14-training-follow-design.md` (구간 표 · 상태 · 끼우는 곳은 거기 값 그대로)

## 지킬 것 (CLAUDE.md)
- 고치기 전에 사용자 커밋 (557c987 뒤 깨끗한지 `git status`), `IsPIERunning` false 확인
- L_Home · L_Art · L_MainStage 저장 안 함. 새 변수는 인스턴스 편집 아님 → BP 기본값만 저장 (`BP_HomeManager.uasset` 하나)
- 콘솔 명령에 `|` 금지, 화면 사진 전에 `editor_window_check.py`, 테스트 전후 `save_guard.py` backup / restore
- 노드 이름 (K2Node_…) 은 12/14 읽은 것: `HandleMotion` Branch `K2Node_IfThenElse_25` (문) → `K2Node_IfThenElse_26` (squatup),
  `StartTraining` / `NextExercise` 의 `Play Animation` (`K2Node_CallFunction_347` / `_11`), `TrainTick` `K2Node_ExecutionSequence_5`,
  캘리브레이션 끝 `Vo_Cue` (`TrainTick` `K2Node_CallFunction_0`) → `SetTrainVersion` (`K2Node_VariableSet_47`). 'check' 가 이름 · 제목을 먼저 확인

## 주의할 입력 (테스트로 묶음)
1. 내려가는 중 squatup (빨리 일어남) → 바닥에 닿자마자 일어나야
2. 서 있는데 squatup 만 옴 (squatdown 놓침) → 내려갔다 일어나야, 멈춰 있으면 안 됨
3. 구간 중 신호 여러 개 → 1개만 이어서, 나머지 버림, 세기는 다 셈
4. 일시정지 중 → 버니 멈춤, 이어하기 → 구간 마저
5. 마지막 반복이 운동 바꿈 (TrainSwitching) 을 부름 → 그 구간이 다음 반쪽으로 넘어가지 않고 끝에서 멈춰야

---

### Task 1: Play 테스트 'follow' (먼저 실패 확인)
**파일:** `Docs/AI_Handoff/claude_tools/pie_follow_test.py` (FOLLOW_PLAN 'follow' 추가)
- [ ] 'follow' 계획: 훈련 시작 → `CalibLeft` 0.05 → 아래 기대값. 각 단계 probe = `FollowMode` · `FollowQueued` · `FollowPendUp` ·
      버니 `get_position()` · `is_playing()` · `CurEx` · `TrainCount` / `TrainLeft` / `TrainRight`
  | 장면 | 기대 |
  |---|---|
  | 캘리브레이션 끝 | mode 0 (시범) |
  | 시범 끝 (+2.8 s) | mode 1, 위치 0, 멈춤 |
  | squatdown → +1.0 s | mode 3, 위치 1.267 ± 0.03 |
  | squatup → +0.9 s | mode 1, 위치 2.333 ± 0.03, TrainCount 1 |
  | squatdown + 0.2 s squatup | 중간 mode 2 · PendUp, +1.6 s mode 1 위치 2.333, count 2 |
  | squatup 만 | +1.6 s mode 1, count 3 |
  | 6.3 s 가만히 | mode 0 |
  | squatdown → 일시정지 → 1 s | 위치 그대로, mode 2 → 이어하기 +1 s mode 3 → squatup |
  | SkipExercise → +2.4 s | CurEx 1, mode 0 |
  | jumpsquat ×3 (0.1 s 간격) | Queued true, +1.6 s 두 번째 (Queued false), +3.2 s mode 1, count +3 |
  | 런지 −1 (시범 중) | mode 2, 위치 2.0 ~ 4.0, 끝 mode 1 위치 4.0 / +1 → 끝 위치 2.0 |
  | 오블리크 −1 / +1 | 끝 위치 1.2 / 2.5 |
  | 사이드 런지에 'lunge' 신호 | mode 1 그대로 / sidelunge +1 → 끝 4.0 |
  | 크로스 크런치에 squatfail | 안 움직임 / crosscrunch −1 → 끝 1.2 |
  | CDO 표 | `FollowA0..B1` · `FollowRate` = 설계 표 7칸 (와이드 스쿼트 포함) |
- [ ] 실행 (지금 BP) → 기대: 'FollowMode' 없음으로 실패 (RED)

### Task 2: `build_follow.py` — 변수 · 함수 · 끼우기
**파일:** `Docs/AI_Handoff/claude_tools/build_follow.py` (새), `Content/_Jelly/Home/Blueprints/BP_HomeManager.uasset`
- [ ] 'check' (읽기만): 끼울 노드 이름 · 제목이 위와 같은지, 이미 있는 Follow 변수 · 함수 없음
- [ ] 'vars': 설계의 변수 13개 + 기본값 (배열 7칸 = 설계 표)
- [ ] 'funcs': `FollowDemo` · `FollowPlay(T0 float, T1 float, Down bool)` · `FollowRep(Dir int)` · `FollowSignal(Motion string, Dir int)` ·
      `FollowTick(Dt float)` — 상태는 설계 "상태" 그대로, 구간 끝 = `GetPosition >= FollowSegEnd − 0.01`, 시범 끝 = `>= GetPlayLength − 0.02`
- [ ] 'hooks': 5군데 (Play Animation 2개는 지우고 FollowDemo), 'verify': 컴파일 오류 0 · 노드 오류 0 · 끼운 곳 연결 확인 → 저장
- [ ] Task 1 테스트 다시 → 모두 PASS (GREEN)

### Task 3: 예전 테스트 다시
- [ ] `pie_train_test.py` 'full' · 'moves' · 'pause' — 세기 · 흐름 같음. 버니 애니 기대 (`Ex_*_V3`) 는 그대로여야 (시범이 같은 애니)
- [ ] 저장 안 된 것 0 (L_Home 은 컴파일 표시만이면 Don't Save), 사용자 저장 파일 되돌림

### Task 4: 사용자 확인 · 문서 · 커밋 안내
- [ ] 사용자 웹캠으로 운동 몇 개 → 의견 반영
- [ ] CLAUDE.md (3-6 훈련소 줄 · 5장) · HANDOFF.md 65장 + 맨 위 갱신 · README (build_follow · pie_follow_test) · `images/follow_sheet.png`
- [ ] 커밋 안내 (파일 하나하나, 한국어 메시지)
