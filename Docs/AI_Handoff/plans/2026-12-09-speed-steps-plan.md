# 메인 달리기 속도 3단계 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 메인 달리기 속도를 계단 3번 (300 → 400 → 500 → 600) 으로 바꾸고, 오를 때만 버니 자막 · 바람 소리 · 속도선 · 화각 툭을 내고, 버니 달리기 애니를 속도에 맞춰 1.0 → 1.3배로.

**Architecture:** `BP_GameManager.UpdateStageSpeed` (Tick) 를 다시 만듦: 지난 X 개수로 단계를 정하고, 단계가 오르면 `StartSpeedStep` 이 대사 · 소리 · 시간 0, 매 프레임 smoothstep 으로 속도 · 화각을 올림. `UpdateSpeedLines` 의 세기는 `SpeedBurst` (오른 뒤 1.6초 = 1). `BP_Bunny.PlayRun` 이 `RunAnimRate` 를 재생 속도로.

**Tech Stack:** UE 5.8 블루프린트 (에디터 파이썬 + `claude_tools/bp_build_helpers.py`), Play 테스트 (에디터 파이썬 틱 콜백 + 가짜 OSC)

**Spec:** `Docs/AI_Handoff/specs/2026-12-09-speed-steps-design.md`

## Global Constraints
- `SpeedStepX` 7080, 19930, 37890 · `SpeedStepSpeed` 300, 400, 500, 600 · `SpeedStepFOV` 70, 74, 78, 82
- `SpeedStepLines` "빨라진다! 속도 올린다!" · "더 빨라진다! 호흡 유지하자!" (12/09 17:00 바꿈) · "마지막 스퍼트! 최고 속도야!" (버니 `Say`, 2.2초)
- `StepRampTime` 1.2 · `BurstTime` 1.6 · `BurstFOV` 5 · 애니 = 1 + 0.3 × (속도 − 300) / 300 · 발소리 높이 = 1 + 0.5 × (애니 − 1)
- 소리 `BOSS_WindMode_loop` 2D 0.7 → `Adjust Volume` 1.8초에 0 → `Stop Delayed` 1.9
- 튜토리얼 · 보스전 바꾸지 않음, L_MainStage 저장 안 함, `LeapDistance = MainRunSpeed × LeapSeconds` 그대로
- Play 중이면 BP 를 고치거나 컴파일하지 않음 (`IsPIERunning`), 커밋은 사용자 (Git Bash)

## Review Focus
1. 한 번에 여러 X 를 지남 (B 키 보스 이동, 프레임 끊김): 대사 · 소리가 3번 겹치지 않고 마지막 단계로 한 번만 → Task 3 단계 계산 = "지난 X 개수", Task 4 `jump` 검사
2. 오르는 중 게임오버 · 달리기 끝: 바람 소리가 남지 않음 (소리가 스스로 1.9초에 멈춤), 속도선은 원래 조건 (게임오버면 0) → Task 4 `run_end` 검사
3. 점프 · 휘청 중에 오름: 원래처럼 그동안 `RunSpeed` 는 안 바꾸고 착지 뒤 맞춤 → Task 4 단계 속도 검사는 점프 아닌 프레임만
4. 점프 · 미끄럼 애니 뒤 다시 달릴 때 배속: `PlayRun` 이 다시 맞춤 → Task 4 `rate` 검사 (점프 카드 지난 뒤)
5. 카드 실패로 느려짐: X 기준이라 단계는 그대로 → (판정 바꾸지 않음, 기록만)

---

### Task 1: 타임라인 테스트에 검사 넣기 (RED)

**Files:**
- Modify: `Docs/AI_Handoff/claude_tools/pie_run_timeline.py` (12/09 만든 기록 도구)

**Interfaces:**
- Consumes: `BP_GameManager` 변수 `SpeedStep` (int) · `SpeedLinesNow` · `SpeedStepX` · `SpeedStepSpeed` · `SpeedStepFOV` · `SpeedStepLines`, `BP_Player` `RunSpeed` · `CamBaseFOV` · `IsJumping` (없으면 건너뜀), 버니 메시 `get_play_rate()`
- Produces: 결과 `Saved/ClaudeSurvey/speed/timeline.json` 의 `checks` {이름: PASS/FAIL, 값}, 로그 `CLAUDE| RTL check …` · `stop: … pass N fail M`

- [ ] **Step 1:** 검사 추가 (`CHECK=True` 기본)
  - `step_x_<i>`: `SpeedStep` 이 i 가 된 프레임의 플레이어 X − `SpeedStepX[i-1]` 이 0 ~ +150
  - `step_line_<i>`: 단계 i 가 된 뒤 0.3초 안에 자막 (버니) = `SpeedStepLines[i-1]`
  - `step_speed_<i>`: 단계 i 뒤 1.5초 첫 "점프 아님" 프레임의 `RunSpeed` = `SpeedStepSpeed[i]` ± 3, 그리고 `speed_0`: 달리기 2 ~ 6초 사이 300 ± 3
  - `step_fov_<i>`: 단계 i 뒤 2.0초 `CamBaseFOV` = `SpeedStepFOV[i]` ± 0.3
  - `burst_<i>`: 단계 i 뒤 1.0초 `SpeedLinesNow` > 0.8, 3.0초 < 0.05
  - `quiet`: 단계 사이 (오른 뒤 3초 ~ 다음 단계 전) 모든 표본의 `SpeedLinesNow` < 0.05
  - `rate_<i>`: 단계 i 뒤 2.5초 이후 첫 "점프 아님" 표본의 버니 배속 = 1 + 0.1 × i ± 0.02, `rate_0`: 단계 1 전 1.0
  - `cards`: 카드 20개 모두 성공
  - `run_end`: 달리기가 끝나고 2초 뒤 `SpeedLinesNow` < 0.05
- [ ] **Step 2:** L_MainStage Play → 실행. Expected (지금 BP): `SpeedStep` 이 없어 `step_*` 모두 FAIL (또는 "SpeedStep 없음"), `rate_0` PASS, `rate_1` FAIL (1.0)

### Task 2: 버니 달리기 배속 (`BP_Bunny`)

**Files:**
- Create: `Docs/AI_Handoff/claude_tools/build_speed_steps.py` (단계 'bunny' · 'vars' · 'stage' · 'lines' · 'save' · 'sync' · 'check', 로그 `CLAUDE| SPS`)
- Modify (에셋): `Content/_Jelly/Blueprints/BP_Bunny.uasset`

**Interfaces:**
- Produces: `BP_Bunny` 변수 `RunAnimRate` (float, 기본 1.0), `PlayRun` = `StopWarmupAnim` ▷ `Play Animation (A_Run_V3, 반복)` ▷ **`Set Play Rate (SkeletalMesh, RunAnimRate)`**

- [ ] **Step 1:** 'bunny' 단계: 변수 + `PlayRun` 끝에 Set Play Rate (이미 있으면 건너뜀)
- [ ] **Step 2:** 컴파일 오류 0 확인 ('check')

### Task 3: 단계식 속도 (`BP_GameManager`)

**Files:**
- Modify: `build_speed_steps.py` ('vars' · 'stage' · 'lines' · 'save' · 'sync' · 'check'), 에셋 `Content/_Jelly/Blueprints/BP_GameManager.uasset`

**Interfaces:**
- Consumes: Task 2 `RunAnimRate`, `BP_Bunny` 함수 `Say(Line: String, Duration: Float)` · 변수 `FootAudio` · `SkeletalMesh`
- Produces: 변수 (Global Constraints 값) `SpeedStepX` · `SpeedStepSpeed` · `SpeedStepFOV` (float 배열) · `SpeedStepLines` (string 배열) · `SpeedStep` (int 0) · `StepT` (99) · `StepFromSpeed` · `StepFromFOV` · `StepRampTime` · `BurstTime` · `BurstFOV` · `RunAnimGain` 0.3 · `SpeedBurst` (float) · `StepSound` (SoundBase = BOSS_WindMode_loop) · `StepLineTime` 2.2; 함수 `StartSpeedStep(NewStep: int)`

- [ ] **Step 1:** 'vars' + 컴파일
- [ ] **Step 2:** 'stage': `UpdateStageSpeed` 안을 다시 (입구 ▷ `Snd_BgmRunB` 그대로 → 아래). 단계 = (X ≥ X0) + (X ≥ X1) + (X ≥ X2), 그게 `SpeedStep` 보다 크면 `StartSpeedStep(그 값)` (한 번만 — 여러 개를 한꺼번에 지나도 마지막 대사 1번). `StepT += World Delta Seconds`. e = smoothstep(clamp(StepT / StepRampTime)), `MainRunSpeed = Lerp(StepFromSpeed, SpeedStepSpeed[SpeedStep], e)`, `LeapDistance`, `CamBaseFOV = Lerp(StepFromFOV, SpeedStepFOV[SpeedStep], e) + BurstFOV × sin(π × clamp(StepT / BurstTime))` (StepT < BurstTime 일 때), `SpeedBurst = StepT < BurstTime ? 1 : 0`, `SpeedAlpha` 는 예전 식 그대로 (다른 곳 대비). 플레이어 · 버니 `RunSpeed` 갈래는 원래대로, 버니 갈래 True 끝에 `RunAnimRate` 넣기 + `Set Play Rate (버니 메시)` + `FootAudio.Set Pitch Multiplier` (StepT < StepRampTime + 0.2 일 때만 — 점프 · 미끄럼 애니를 건드리지 않게)
  - `StartSpeedStep(NewStep)`: `StepFromSpeed ← PlayerRef.MainRunSpeed`, `StepFromFOV ← SpeedStepFOV[SpeedStep]` (툭 뺀 바탕), `SpeedStep ← NewStep`, `StepT ← 0`, `JellyRef.Say(SpeedStepLines[NewStep−1], StepLineTime)`, `Spawn Sound 2D (StepSound, 0.7)` ▷ `Adjust Volume (1.8, 0)` ▷ `Stop Delayed (1.9)`
- [ ] **Step 3:** 'lines': `UpdateSpeedLines` 의 `MapRangeClamped.Value` ← `SpeedBurst` (전 `SpeedAlpha`), 나머지 그대로
- [ ] **Step 4:** 'save' (컴파일 오류 0 일 때만) · 'sync' (열린 L_MainStage GameManager 인스턴스에 새 변수 기본값, `sync_instance_defaults.py` 방식) · 'check'
- [ ] **Step 5:** Task 1 테스트 → Expected: 모든 검사 PASS

### Task 4: 되돌림 · 문서

**Files:**
- Modify: `Docs/AI_Handoff/claude_tools/pie_success_fx_test.py` (속도선 검사: `speed_mid` · `speed_late` (진행 비율) → `speed_quiet` (단계 사이 < 0.05) · `speed_burst` (단계 뒤 1초 > 0.8)), 문서 (HANDOFF 48장 + 갱신 (67), CLAUDE.md, README, PROJECT_MAP), 35장 피드백 B 멈춤 메모
- Test: `pie_success_fx_test.py` 'ok' · 'tut', `pie_boss_moves_test.py`, Task 1 `jump` (B 키로 보스 이동 → 대사 1번, 단계 3)

- [ ] **Step 1:** `pie_success_fx_test` 고치기 → 'ok' GREEN, 'tut' GREEN (튜토리얼 속도선 위젯 없음 그대로)
- [ ] **Step 2:** `pie_boss_moves_test.py` → 14 / 14
- [ ] **Step 3:** 문서 + 커밋 명령 (사용자)
