# 성공 이펙트 + 속도선 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 성공한 동작 (점프 스쿼트 도약 · 착지, 스쿼트 슬라이딩, 오블리크 줄 이동 · 보스 깡총) 에 버니 3D 효과를, 메인 달리기 속도에 화면 가장자리 속도선을 붙인다.

**Architecture:** 효과 에셋 (그림 · 머티리얼 · Niagara · 카메라 흔들림) 을 먼저 만들고, `BP_Bunny` 에 Niagara 컴포넌트 4개 + 이벤트 `SpawnGhosts` (새 액터 `BP_BunnyGhost`) 를 붙여 이미 있는 소리 자리 (JumpTimeline 시작 · 끝, DoDuck) 와 성공 갈래에서 부른다. 속도선은 새 위젯 `WBP_SpeedLines` 를 `BP_GameManager` 가 속도 비율 (`SpeedAlpha`) 로 움직인다.

**Tech Stack:** UE 5.8.4 에디터 파이썬 (BlueprintTools · `bp_build_helpers.py`), ProgrammaticToolset + NiagaraToolset (`build_wind_ns.py` 방식), Pillow (그림), Play 자동 테스트 (가짜 OSC, `pie_mainstage_driver.py` 방식).

**Spec:** `Docs/AI_Handoff/specs/2026-12-06-success-fx-design.md` (사용자 승인 12/06 16:31)

## Global Constraints
- 블루프린트를 고치기 전에 Play 가 아닌지 (`IsPIERunning` false), 사용자 커밋이 끝났는지 확인 (지금 `beff692`)
- BP 수정 · 컴파일은 L_Home 에서. **L_MainStage · L_JellyRoom · L_Art 는 저장하지 않음**. 커밋하지 않는 파일 (CLAUDE.md 0장) 은 건드리지 않음
- 큰 BP (`BP_Player` · `BP_Bunny` · `BP_GameManager` · `BP_BossArena`) 는 새 노드를 다 만든 뒤 옛 연결을 바꿈, 반쯤 고친 액터 BP 를 `reload_packages` 로 되돌리지 않음 (24-7)
- 화면 사진은 에디터 창이 떠 있을 때만 (`_safe_shot`), `PressKey` · `read_graph_dsl` 금지
- Image 의 Set Brush 같은 겹치는 type id 는 클래스를 4번째 인자로 (35-5)
- 새 BP 변수를 만든 뒤 Play 테스트 전에 `sync_instance_defaults.py` (레벨 인스턴스가 0 이 되는 문제)
- 실패 갈래 (자동 줄 이동 · 자동 도약) 에서 잔상 · 큰 도약 고리가 나오면 안 됨, HUD 를 가리면 안 됨, 규칙 · 시간 · 판정은 그대로
- 처음 값 (설계 문서): 속도선 시작 Alpha 0.1 · 최대 1.0 · 꺼짐 0.5초, 잔상 3개 · 0.07초 간격 · 수명 0.3초 · 처음 투명도 0.45 · 색 연한 하늘 (0.55, 0.85, 1.0), 슬라이드 먼지 0.8초

## Review Focus
1. 실패 판 (카드에 답하지 않음) 의 자동 줄 이동 · 자동 도약 → 잔상 0개, `FX_JumpBurst` 안 켜짐 (Task 6 'fail' 판)
2. 효과가 켜진 채 남음 — 도약 중 달리기가 끝나거나 (보스 공터 · 게임오버) 착지 전에 다른 일이 생김 → 달리기가 끝나면 버니 효과 4개 모두 꺼짐 (Task 6 'ok' 판 끝)
3. 무거운 의상 (겨울, 삼각형 57만) 에서 잔상 3개 → 프레임 시간이 효과 전보다 크게 늘지 않음 (Task 6, 평균 프레임 시간 기록 · 30 % 넘게 늘면 잔상 수 줄이기)
4. 속도선이 보스 공터 · 게임오버 · 클리어 화면에 남거나 HUD 위에 그려짐 → 달리기 끝 0.6초 뒤 `Strength` 0, 위젯 ZOrder 가 `WBP_Subtitle` 보다 낮음 (Task 5)
5. 입은 의상과 다른 잔상 → 잔상 메시 = 버니가 지금 입은 메시 (Task 4)

---

### Task 1: 그림 · 머티리얼 · 카메라 흔들림

**Files:**
- Create: `Docs/UI_Source/SuccessFX/tools/make_success_tex.py`, `Docs/UI_Source/SuccessFX/textures/T_FX_AirRing.png` (256 × 256, 가운데 빈 흰 고리, 바깥으로 갈수록 흐림), `T_FX_SpeedLines.png` (512 × 512, 가로 = 각도 · 세로 = 거리로 펼친 가는 줄 무늬, 위아래 이어짐)
- Create: `Docs/AI_Handoff/claude_tools/build_success_fx.py` (단계 'check' · 'tex' · 'mats' · 'shake' 부터, 뒤 Task 가 단계를 더함)
- Create (에셋, `/Game/_Jelly/FX/`): `T_FX_AirRing`, `T_FX_SpeedLines`, `M_FX_Ghost`, `M_UI_SpeedLines`, `CS_Land`

**Interfaces:**
- Produces: `M_FX_Ghost` (Unlit · Translucent · 양면 아님, 파라미터 `Opacity` 0.45 · `GhostColor` (0.55, 0.85, 1.0) · `FresnelPower` 2.5; 색 = GhostColor × (0.35 + Fresnel), 투명 = Opacity × (0.25 + 0.75 × Fresnel)), `M_UI_SpeedLines` (Domain User Interface, Translucent, 파라미터 `Strength` 0 · `Speed` 1.2 · `Tint` (0.9, 0.85, 1.0); 화면 UV → 가운데 기준 각도 · 거리 → `T_FX_SpeedLines` 를 거리 방향으로 시간 × Speed 만큼 안쪽으로 흘림, 투명 = 그림 × Strength × 가장자리 마스크 (거리 0.55 아래 0, 0.95 위 1)), `CS_Land` (LegacyCameraShake, 0.25초, 위아래 진폭 1.5, 빈도 18)

- [ ] **Step 1:** `build_success_fx.py` 'check' 를 씀: 위 5개 에셋이 있는지, 머티리얼 파라미터 이름, `CS_Land` 의 길이를 JSON 으로 (`Saved/ClaudeSurvey/successfx/check.json`, 로그 `CLAUDE| SFX`)
- [ ] **Step 2:** 'check' 실행 → Expected: 5개 모두 missing
- [ ] **Step 3:** `make_success_tex.py` (컨테이너 Pillow) → PNG 2장, 사진으로 확인 → PC 로 보내고 픽셀 확인
- [ ] **Step 4:** 'tex' (UI 설정 · 밉 없음, `T_FX_SpeedLines` 는 Wrap) · 'mats' (`build_boss_wind.py` 의 `material()` 방식, 남는 파라미터 노드 지우기 34-7) · 'shake' (`CS_ChallengeFail` 만든 방식 4장)
- [ ] **Step 5:** 'check' → Expected: 5개 ok, 파라미터 이름 맞음, 머티리얼 컴파일 오류 0

### Task 2: Niagara 4개

**Files:**
- Create: `Docs/AI_Handoff/claude_tools/build_success_ns.py` (ProgrammaticToolset 스크립트, `WHAT` = 'burst' · 'trail' · 'land' · 'slide', `build_wind_ns.py` 의 함수 그대로)
- Create (에셋): `NS_Bunny_JumpBurst`, `NS_Bunny_AirTrail`, `NS_Bunny_LandDust`, `NS_Bunny_SlideDust`

**Interfaces:**
- Produces (모두 컴포넌트 로컬 기준, 버니 앞 = +X, 위 = +Z):
  - `NS_Bunny_JumpBurst` (한 번, Loop Once): `Ring` 1개 (`T_FX_AirRing` 머티리얼 = 새 MI 또는 `M_FX_WindStreak` 그림 바꾼 MI, 바닥과 평행, 크기 40 → 260, 0.35초, 알파 0.6 → 0) + `Streaks` 10개 (`M_FX_WindStreak`, 뒤 (−X) · 아래로 900 ~ 1300, 0.25 ~ 0.4초, 길이 80 ~ 160)
  - `NS_Bunny_AirTrail` (계속, Deactivate 로 멈춤): `Streaks` 초당 30, 뒤로 300 ~ 500, 0.2 ~ 0.3초, 길이 60 ~ 120, 알파 0.25
  - `NS_Bunny_LandDust` (한 번): `Dust` 14개 (`M_FX_ImpactSmoke`, 바닥 따라 바깥으로 250 ~ 450, 0.6 ~ 0.9초, 크기 30 → 120, 알파 0.35) + `Debris` 10개 (위로 튀었다 중력, 크기 3 ~ 6)
  - `NS_Bunny_SlideDust` (계속): `Dust` 초당 28, 뒤 (−X) · 위로 300 ~ 550, 0.5 ~ 0.8초, 크기 25 → 110, 알파 0.3
- [ ] **Step 1:** `build_success_fx.py` 'check' 에 4개 시스템 · 이미터 이름 · Loop 를 더함 → 실행 → Expected: 4개 missing
- [ ] **Step 2:** `build_success_ns.py` 를 WHAT 4개로 차례로 (스크립트 하나가 80초를 넘지 않게)
- [ ] **Step 3:** 'check' → Expected: 4개 ok, 이미터 이름 · Loop 맞음
- [ ] **Step 4:** Play 없이 미리 보기: L_Home 에 임시 Niagara 액터를 놓고 하나씩 켜서 SceneCapture 사진 → 지움 (L_Home 은 저장 안 함, 끝나고 dirty_check 0). 모양이 이상하면 숫자 손봄

### Task 3: 버니 도약 · 착지 · 슬라이딩 (②③④)

**Files:**
- Modify (`build_success_fx.py` 'bunny' · 'player'): `BP_Bunny` (컴포넌트 4개, 변수 `BigLeap`, JumpTimeline 시작 · Finished, `DoDuck`), `BP_Player` (`GapLeap`, 자기 LeapTo 의 JumpTimeline Finished)
- Create: `Docs/AI_Handoff/claude_tools/pie_success_fx_test.py` (이 Task 는 'leap' · 'slide' 검사까지)

**Interfaces:**
- Produces: `BP_Bunny` 컴포넌트 `FX_JumpBurst` · `FX_AirTrail` · `FX_LandDust` · `FX_SlideDust` (Niagara, 부모 = Root (캡슐/씬), 위치 (0, 0, 발 높이), Auto Activate 끔), 변수 `BigLeap` (bool, 기본 false)
- 흐름 (기존 소리 노드 바로 뒤에 끼움):
  - JumpTimeline 시작 (`Snd_Jump` 뒤): Branch(`BigLeap`) ─True▷ `FX_JumpBurst.Activate(Reset true)` ─▷ (합류) `FX_AirTrail.Activate(Reset true)`
  - JumpTimeline Finished (`Snd_Land` 뒤): `FX_AirTrail.Deactivate` ─▷ `FX_LandDust.Activate(Reset true)` ─▷ Set `BigLeap` false
  - `DoDuck` (`Snd_Slide` 뒤): `FX_SlideDust.Activate(Reset true)` ─▷ (DoDuck 의 Delay 0.8 뒤 원래대로 돌리는 곳) `FX_SlideDust.Deactivate`
  - `BP_Player.GapLeap`: 버니 LeapTo 바로 전 `Set BigLeap (Target ← BunnyRef) = 이 판 성공` — 성공 값의 출처는 `bp_flow_dump.py` 로 `ChallengeTimeout` → `GapLeap` 순서를 보고 정함 (성공 갈래에서 `ChallengeSuccess` 를 false 로 되돌리기 전에 GapLeap 이 불리면 그 값, 아니면 성공 갈래에서 GapLeap 을 부르기 전에 직접 true)
  - `BP_Bunny.StartLeap` (튜토리얼 스쿼트 구간 뒤): LeapTo 전 `BigLeap` true
  - `BP_Player` 자기 LeapTo 의 JumpTimeline Finished: Branch(`ManagerRef.IsMainStage`) ─True▷ Start Camera Shake (`CS_Land`, Scale = 새 변수 `LandShakeScale` 0.6)
  - 메인 달리기가 끝날 때 (`MainStageEnd` 맨 앞): 버니 `FX_AirTrail` · `FX_SlideDust` Deactivate (Review Focus 2)
- [ ] **Step 1:** `pie_success_fx_test.py` 'ok' 판 (L_MainStage, 가짜 OSC 로 모든 카드 성공, `pie_mainstage_driver.py` 의 답하기 그대로) 의 검사를 씀:
  - `leap_ok`: 점프 스쿼트 카드 성공 뒤 GapLeap → 0.2초 안에 `FX_JumpBurst.is_active()` 와 `FX_AirTrail.is_active()` 가 True
  - `land`: 버니 착지 0.2초 뒤 `FX_AirTrail` False · `FX_LandDust` True, `BigLeap` False
  - `slide`: 스쿼트 카드 성공 뒤 DoDuck 0.1초 안에 `FX_SlideDust` True, 1.0초 뒤 False
  - `end`: 달리기 끝 (`RunStarted` false) 0.5초 뒤 버니 FX 4개 모두 False
- [ ] **Step 2:** sync → L_MainStage Play → 'ok' 실행 → Expected: 컴포넌트가 없어서 FAIL ("FX_JumpBurst not found")
- [ ] **Step 3:** 'bunny' · 'player' 단계 구현 (L_Home, 컴파일 오류 0, 노드 수 기록) → `sync_instance_defaults.py`
- [ ] **Step 4:** Play 'ok' → Expected: `leap_ok` · `land` · `slide` · `end` PASS. 사진 (SceneCapture) 으로 고리 · 먼지 모양 확인, 필요하면 Task 2 숫자 손봄

### Task 4: 잔상 (⑤)

**Files:**
- Modify (`build_success_fx.py` 'ghost' · 'hooks'): 새 `/Game/_Jelly/Blueprints/BP_BunnyGhost`, `BP_Bunny` (이벤트 `SpawnGhosts`), `BP_Player` (`ChallengeTimeout` 성공 갈래), `BP_BossArena` (`StartDodge`)

**Interfaces:**
- Consumes: `M_FX_Ghost` (Task 1)
- Produces: `BP_BunnyGhost` (Actor, 컴포넌트 `Ghost` = PoseableMesh, 변수 `Life` 0.3 · `StartOpacity` 0.45 · `Age`, 함수 `InitGhost(Source: SkeletalMeshComponent)` = Source 의 메시를 그대로 받고 `Copy Pose From Skeletal Component` · 칸마다 `M_FX_Ghost` MID (`Opacity` = StartOpacity), Tick: Age += Dt → `Opacity` = StartOpacity × (1 − Age/Life) → Age ≥ Life 면 Destroy Actor; 충돌 · 그림자 없음)
- Produces: `BP_Bunny` 이벤트 `SpawnGhosts` (변수 `GhostCount` 3 · `GhostInterval` 0.07 · `GhostLeft`): GhostLeft = GhostCount → (반복) Spawn `BP_BunnyGhost` (버니 SkeletalMesh 의 월드 변환) → `InitGhost(SkeletalMesh)` → GhostLeft −1 → 0 보다 크면 Delay GhostInterval 뒤 다시
- 부르는 곳: `ChallengeTimeout` 성공 갈래의 `BunnyRef.StepLane(PendingDir)` 바로 뒤 `BunnyRef.SpawnGhosts` (실패 갈래의 StepLane 에는 안 붙임), `BP_BossArena.StartDodge` 의 Play Animation 뒤 `Get Bunny → SpawnGhosts`
- [ ] **Step 1:** `pie_success_fx_test.py` 에 검사 더함:
  - `ghost_ok` ('ok' 판): 오블리크 카드 성공 → 줄 이동 시작 0.3초 안에 `BP_BunnyGhost` 3개, 0.7초 뒤 0개, 잔상 메시 이름 = 버니 메시 이름 (Review Focus 5)
  - 'fail' 판 (오블리크 · 점프 스쿼트 카드 하나씩 답하지 않음): `ghost_fail` = 자동 줄 이동 동안 `BP_BunnyGhost` 0개, `leap_fail` = 자동 도약 때 `FX_JumpBurst` False · `FX_AirTrail` True (Review Focus 1)
  - 'boss' 판 (`DebugJumpToBoss` → 등장 끝 → `/jelly/stretch +1`): `ghost_boss` = 깡총 0.3초 안에 3개
  - `frame` (모든 판): 잔상이 나오기 전 1초 · 나온 동안 0.4초의 평균 프레임 시간 (`unreal.SystemLibrary` 대신 Tick dt 평균) 기록, 늘어난 비율 (Review Focus 3)
- [ ] **Step 2:** Play 'ok' · 'fail' · 'boss' → Expected: `ghost_*` FAIL (BP_BunnyGhost 없음)
- [ ] **Step 3:** 'ghost' · 'hooks' 구현 → 컴파일 오류 0 → sync
- [ ] **Step 4:** Play 3판 → Expected: `ghost_ok` · `ghost_fail` · `leap_fail` · `ghost_boss` PASS, `frame` 증가 30 % 아래 (넘으면 `GhostCount` 2 로 줄이고 다시). 사진으로 잔상 모양 확인. 겨울 의상으로도 'boss' 한 번 (`Locker.sav` 를 테스트 뒤 지움, 16-5)

### Task 5: 속도선 (①)

**Files:**
- Modify (`build_success_fx.py` 'speedwbp' · 'speedgm'): 새 `/Game/_Jelly/UI/WBP_SpeedLines`, `BP_GameManager`

**Interfaces:**
- Consumes: `M_UI_SpeedLines` (Task 1)
- Produces: `WBP_SpeedLines` (Canvas > Image `Lines` 화면 전체 · Not Hit-Testable, Construct 에서 MID 를 만들어 변수 `LinesMID`, 함수 `SetStrength(Value: float)`)
- Produces: `BP_GameManager` 변수 `SpeedAlpha` (UpdateStageSpeed 가 Alpha 를 저장) · `SpeedLinesWidget` · `SpeedLinesNow` · `SpeedLineStartAlpha` 0.1 · `SpeedLineMax` 1.0 · `SpeedLineFadeTime` 0.5, 함수 `UpdateSpeedLines(Dt: float)`: 목표 = (RunStarted AND IsMainStage AND NOT GameOverShown) 이면 MapRangeClamped(SpeedAlpha, StartAlpha, 1, 0, Max) 아니면 0 → `SpeedLinesNow` = FInterpToConstant(현재, 목표, Dt, 1/FadeTime) → IsValid(위젯) 이면 SetStrength. Event Tick 의 Sequence 에 끼움. 위젯은 `StartRun` 에서 Branch(IsMainStage) → 없을 때만 Create + Add to Viewport (ZOrder = `WBP_Subtitle` 의 ZOrder − 1, 그 값은 그래프에서 읽어 정함)
- [ ] **Step 1:** `pie_success_fx_test.py` 'ok' 판에 검사 더함: `speed_start` (첫 카드 전, Alpha < 0.1) `SpeedLinesNow` = 0, `speed_mid` (Alpha 0.5 근처) 0.35 ~ 0.6, `speed_late` (Alpha > 0.9) > 0.85, `speed_end` (달리기 끝 0.6초 뒤) = 0, `speed_z` 위젯 ZOrder < 자막 위젯 ZOrder
- [ ] **Step 2:** Play 'ok' → Expected: `speed_*` FAIL (변수 없음)
- [ ] **Step 3:** 'speedwbp' · 'speedgm' 구현 → 컴파일 오류 0 → sync
- [ ] **Step 4:** Play 'ok' → Expected: `speed_*` PASS. HUD 사진 (`shot showui`, 늦은 카드에서) 으로 가장자리 줄 · HUD 안 가림 확인

### Task 6: 전체 Play 확인 · 문서 · 커밋 안내

**Files:**
- Modify: `CLAUDE.md`, `Docs/AI_Handoff/HANDOFF.md` (새 37장 + 갱신 줄 + 커밋 표), `PROJECT_MAP.md`, `claude_tools/README.md`, 새 `Docs/UI_Source/SuccessFX/README.md`

- [ ] **Step 1:** 모든 검사를 처음부터 한 번에: 'check' + Play 'ok' · 'fail' · 'boss' + 튜토리얼 (L_JellyRoom) 한 판 (오블리크 연습 → 카드 2개 → 스쿼트 구간 → 도약: 오류 0, 잔상 · 도약 효과 켜짐) → Expected: 모든 PASS, 로그에 Blueprint 오류 0
- [ ] **Step 2:** 끝난 에디터 상태: Play 아님, 저장 안 된 맵 0 (L_MainStage 저장 안 함), `Locker.sav` 없음
- [ ] **Step 3:** 문서 (손볼 값 표 · 다시 만드는 순서 · 다음 Claude 가 알아 둘 것) → PC 로 보내고 md5 확인
- [ ] **Step 4:** 사용자에게 결과 · 사진 (HUD 사진은 사용자 카메라 칸이 보이면 그 칸을 가린 것만) · Git Bash 커밋 명령 (파일 하나하나)
