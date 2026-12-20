# Ctrl+Space 스킵 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 전시 운영자가 Ctrl+Space 를 누르면 버니 깨우기 · 튜토리얼 · 메인 달리기 · 보스전 · 훈련소가 각자의 끝 장면으로 바로 넘어가고, 늦게 도는 연결이 뒤에 튀어나오지 않게.

**Architecture:** 키는 `BP_GameManager` · `BP_HomeManager` 의 Ctrl+Space 노드 → 각자의 `SkipKey` 이벤트가 상태를 보고 나눔. 실제 일은 상태를 가진 BP 가 함: `WBP_BunnyWake.SkipScene`, `BP_Player.SkipRun`, `BP_BossArena.SkipFight`, `BP_HomeManager.FinishExit`. 늦게 도는 연결은 Delay 뒤 첫 노드 앞에 Branch 가드 (`DroneDown` / `SkipLock`).

**Tech Stack:** UE 5.8 블루프린트 (에디터 파이썬 + `bp_build_helpers.py` · `wake_graph_helpers.py`), Play 테스트 (에디터 파이썬 Slate 틱 + 가짜 OSC UDP 7000)

> 🆕 실행 결과 (12/14 새벽): Task 1 ~ 5 끝, Play 13장면 113 / 113, 기록 = HANDOFF.md 62장, 만들면서 정한 것 = 설계 문서 끝 표 (①~④).

**Spec:** `Docs/AI_Handoff/specs/2026-12-14-skip-key-design.md`

## Global Constraints
- 키: `SpaceBar` + Ctrl (`K2Node_InputKey.control = True`), 그 노드 → 같은 BP 의 커스텀 이벤트 `SkipKey`
- 메인 순간이동 = 기존 `GM.DebugJumpToBoss` (플레이어 X 47500, 버니 47730). 기다림 간격 0.15초 (`SkipPoll`), 보스 대기 0.2초 (`BossSkipWait`), 태엽 채우기 간격 0.12초 (`SkipWarm`)
- 가드 = Branch(플래그) 를 대상 노드의 실행 입력 앞에 끼움 (들어오는 실행 선 전부를 Branch 로, Branch False → 대상). 플래그: 보스 `DroneDown`, 플레이어 `SkipLock`. 대상 노드는 이름 + 제목으로 확인하고, 하나라도 안 맞으면 그 BP 는 하나도 안 고침
- 모든 단계는 다시 돌려도 같은 결과 (이미 있는 가드 · 이벤트는 알아봄)
- Play 중엔 고치거나 컴파일하지 않음 (`IsPIERunning`). 레벨 저장 안 함 (L_JellyRoom · L_MainStage · L_Art · L_Home). 커밋은 사용자
- 테스트 전후 `pie_sound_test.py` SNT 'pre' / 'post' (스로틀 · 세이브 백업)

## Review Focus
1. 스킵을 안 누른 평소 흐름: 가드 플래그가 꺼져 있으면 모든 가드가 그대로 통과해야 함 → 'normal' 장면 (스킵 없이 보스 끝까지는 길어서, 기존 `pie_shadow_test.py STOP_AFTER='intro'` + 스킵 테스트 안 가드 대상이 평소에도 지나가는지 trace)
2. 두 번 누르기 (연타): `SkipLock` · `SkipQueued` · DroneDefeated 입구 가드 → 'main_warm' 에서 연타
3. 보스전에서 플레이어가 이미 쓰러짐 (게임오버) → GM 이 무시
4. 튜토리얼 스쿼트 구간 들어간 직후 (1.7초 안) 스킵 → 'tut_zone'
5. 훈련 중이 아닐 때 (홈 화면) 스킵 → 아무 화면도 안 뜸 → 'home'

---

### Task 1: 테스트 먼저 (RED)
**Files:** Create `Docs/AI_Handoff/claude_tools/pie_skip_test.py`
- [ ] 장면 (PST = 이름 또는 이름 목록): 'flow' (L_JellyRoom: SkipKey ×3 = 타이틀 · 오프닝 · 깨우기 → 달리기 → 3초 뒤 SkipKey = 튜토리얼 끝 → 완료 화면, 6초 동안 X 그대로), 'tut_zone' (스쿼트 구간 0.5초 만에), 'tut_oblique' (연습 2회 + 실전 5회 OSC → 오블리크 연습 중, 양쪽 다 한 0.3초 뒤), 'tut_card' (첫 카드 중: 태엽 그대로), 'main_warm' (L_MainStage: 시작 화면 → 태엽 감기 중 → X ≥ 47500 → 등장 연출 중 SkipKey ×2 → BossActive 되자마자 DroneDown → 클리어 화면), 'main_card' (자연 태엽 → 첫 카드 중), 'main_jump' (IsJumping 을 켜 두면 안 감 → 끄면 0.5초 안에 감), 'boss_wind', 'boss_shadow', 'boss_laser' (경고 중), 'boss_part' (던지기 단계), 'boss_stun' (펀치 차례), 'home' (홈 화면에서 SkipKey = 아무것도, 훈련 중 = 마무리 화면 · 기록 1개)
- [ ] 공통 검사: 스킵 뒤 태엽 안 줄어듦, 카드 · 카운트다운 숨김, Blueprint 실행 오류 없음 (로그는 따로)
- [ ] 돌림: 지금 BP 에 `SkipKey` 가 없으니 모든 장면 FAIL ("SkipKey exists") — RED 확인

### Task 2: BP_Player (`build_skip.py` 'player')
**Files:** Create `Docs/AI_Handoff/claude_tools/build_skip.py`
**Produces:** `BP_Player.SkipRun()`, 변수 `SkipLock`, `TutEndDone`
- [ ] 'check' (읽기만): 가드 대상 노드 이름 · 제목이 설계대로인지, 쓸 노드 타입이 모두 찾아지는지 → 하나라도 아니면 멈춤
- [ ] 'player': 변수 2, `CancelChallenge` (ChallengeActive · ChallengeSuccess false, HUD HideActionCard · StopTimeBar · StopCountdown), `SkipRun` / `SkipWarm` / `SkipPoll` (설계 표), 가드 6, TutorialEnd 입구 가드 → 컴파일 오류 0 이면 저장

### Task 3: BP_BossArena ('arena')
**Produces:** `BP_BossArena.SkipFight()`
- [ ] `SkipFight`: Branch(DroneDown OR ExitOn) True = 끝 / 정리 (설계 표) → DroneHP 0 · HP 바 SetHP(0) → `DroneDefeated`
- [ ] 가드 34 (설계 목록), 컴파일 · 저장

### Task 4: WBP_BunnyWake ('wake') · BP_GameManager ('gm') · BP_HomeManager ('home')
**Consumes:** Task 2 · 3 의 이벤트
- [ ] wake: `SkipScene` = Branch(Phase < 7) → Phase 6 → GoTogether
- [ ] gm: 변수 `SkipQueued`, 이벤트 `SkipKey` · `BossSkipWait`, Ctrl+Space 키 노드, 일반 SpaceBar 2개 앞 Branch(Ctrl 안 누름)
- [ ] home: Ctrl+Space 키 → `SkipKey` → Branch(TrainOn) → FinishExit
- [ ] 'verify': 키 노드 (control True → SkipKey), 이벤트 · 가드 개수, 컴파일 상태

### Task 5: GREEN + 문서
- [ ] `pie_skip_test.py` 장면 전부 PASS, 로그에 "Accessed None" · "Blueprint Runtime Error" 없음, dirty_check (레벨 저장 안 됨)
- [ ] HANDOFF.md 62장 · CLAUDE.md · claude_tools/README.md · PROJECT_MAP (없음 — 새 에셋 없음), 사용자 확인표 + 커밋 안내
