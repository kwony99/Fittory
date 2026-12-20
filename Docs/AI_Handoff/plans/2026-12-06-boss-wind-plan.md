# 보스 드론 바람 공격 다듬기 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 바람 공격 때 드론이 버니 쪽으로 45° 숙여 프로펠러 원 4개가 보이고, 흐린 회전 원판 · 나이아가라 바람 줄기 · 바닥 먼지가 나오며, 보스 카메라 화각이 80 → 70 → 80 으로 움직인다.

**Architecture:** 보이는 것만 바꿈 (게임 규칙 그대로). `BP_Drone` 에 원판 4개 + 바람 나이아가라 4개 + `WindFx(On)`, `BP_BossArena` 에 바람 자리 · 기울기 · 화각 변수 + Tick 화각 함수 + 바닥 먼지 나이아가라 + 켜고 끄기. 에셋 (그림 · 머티리얼) 은 에디터 파이썬 `build_boss_wind.py`, 나이아가라 시스템은 MCP NiagaraToolset (30-2 와 같음).

**Tech Stack:** UE 5.8.4 에디터 파이썬 (`bp_build_helpers.py`), MCP NiagaraToolset_System, 컨테이너 파이썬 (Pillow · numpy) 그림.

**Spec:** `Docs/AI_Handoff/specs/2026-12-06-boss-wind-design.md`

## Global Constraints
- 게임 규칙 그대로: `WindDuration` 6 · `WindHoldNeed` 3 · 성공 / 실패 흐름 · 밀림 · 태엽
- 바람 자리 (51150, 버니 Y, 760), 기울기 Pitch −45 (Yaw 180), 화각 바람 동안 70 · 평소 80
- L_MainStage 는 저장하지 않음. BP 는 그 BP 가 놓이지 않은 맵 (L_Home) 에서, Play 중이 아닐 때만 고치고 컴파일
- 에디터 튕김 방지 (32-9): MetaSound 빌더 해제 · `changed_since.py` · 경로의 `//` · 액터 BP `reload_packages` 안 씀, 화면 사진은 SceneCapture (또는 창이 떠 있을 때만), `bp_build_helpers` 를 exec 하는 파일에 `OUT` 변수 금지
- 효과가 오른쪽 위 행동 카드 · 카메라 미리보기 · 아래 자막을 가리지 않음 (반투명, 화면 가운데 위주)
- 커밋 메시지는 한국어, 커밋은 사용자가 Git Bash 로

## Review Focus
1. 실패 판에서 태엽이 0 (게임오버) 이 되는 경우에도 바람 효과 · 화각이 꺼지고 되돌아가야 함 → `WindFail` 의 IsDead 갈래 **앞**에서 끔 (Task 5, 테스트 'fail' 에서 끄는 순간 확인)
2. 다른 공격의 `RotorBoost` (등장 1.8 · 레이저 1.5 · 기절 0.35 · 재부팅 1.8) 에서는 원판이 안 보여야 함 → 원판 진하기는 RotorBoost 2.0 넘을 때만 (Task 4, 테스트에서 레이저 판 원판 0 확인)
3. 바람이 성공으로 빨리 끝날 때 (도착 직후 이미 스쿼트 중) 효과가 켜졌다 바로 꺼짐 — 남은 입자는 0.5초 안에 사라져야 함 (Deactivate, Task 3 · 6)
4. 화각이 바람 중이 아닐 때 다른 카메라 (`ExitCam` 등) 를 건드리지 않음 → `BossCam` 의 카메라 컴포넌트만 (Task 5)
5. 효과가 HUD 를 가리는지 → HUD 포함 사진 1장 (창이 떠 있을 때만, Task 6)

---

### Task 1: Play 테스트 먼저 (`claude_tools/pie_wind_test.py`)

**Files:**
- Create: `Docs/AI_Handoff/claude_tools/pie_wind_test.py`

**Interfaces:**
- Consumes: `pie_wind_preview.py` 의 진행 (BeginMainStage → 허리 돌리기 5 → 달리기 → `DebugJumpToBoss`)
- Produces: `RUN='fail'` (스쿼트 안 함) / `RUN='win'` (바람이 시작되면 `/jelly/squatdown` 유지) → `Saved/ClaudeSurvey/wind/test/wind_<RUN>.json` 의 `checks` (이름 → PASS/FAIL) + 사진 `w_<RUN>_<초>.png`, 로그 `CLAUDE| WNT`

- [ ] **Step 1: 테스트 작성** — 첫 바람 (`WindOn` 이 켜지는 순간 = t0) 기준 기록, 끝나면 `checks`:
  - `tilt`: 도착 뒤 드론 Pitch −45 ± 3, 위치 X 51150 ± 30 · Z 760 ± 30 (HoverAmp 15 포함)
  - `fov_in`: t0 + 1.0 초에 보스 카메라 FOV ≤ 71
  - `fov_out`: 바람이 끝나고 2.5초 뒤 FOV ≥ 79
  - `fx_on`: 바람 동안 드론 `WindFx_FL/FR/BL/BR` 4개 모두 IsActive, 아레나 `WindDust` IsActive
  - `fx_off`: 끝나고 1.5초 뒤 위 5개 모두 꺼짐
  - `blur_on`: 바람 동안 `RotorBlur_*` 의 머티리얼 `Blur` ≥ 0.9 / `blur_off`: 집에 돌아간 뒤 ≤ 0.05
  - `rules`: 'fail' = `WindFails` +1 · 태엽 −1, 'win' = `WindWins` +1 (규칙 그대로)
- [ ] **Step 2: 지금 상태로 'fail' 실행** — Expected: `tilt` · `fov_in` · `fx_on` · `blur_on` FAIL (컴포넌트 없음 = FAIL), `rules` PASS

### Task 2: 그림 · 머티리얼 (`Docs/UI_Source/Boss/tools/make_wind_tex.py` + `claude_tools/build_boss_wind.py` 'tex' · 'mats')

**Files:**
- Create: `Docs/UI_Source/Boss/tools/make_wind_tex.py`, `Docs/UI_Source/Boss/textures/T_FX_WindStreak.png` · `T_FX_RotorBlur.png`, `Docs/AI_Handoff/claude_tools/build_boss_wind.py`

**Interfaces:**
- Produces: `/Game/_Jelly/FX/T_FX_WindStreak` (가로로 긴 부드러운 흰 줄, 알파), `T_FX_RotorBlur` (원판: 가운데 구멍, 날개 흔적 줄무늬 + 바깥 고리, 알파), `M_FX_WindStreak` (Unlit · Translucent · 양면 · Used with Niagara Sprites, Emissive = tex.rgb × ParticleColor.rgb × `Glow` 1.5, Opacity = tex.a × ParticleColor.a), `M_FX_RotorBlur` (Unlit · Translucent · 양면, Emissive = tex.rgb × `Tint` (0.55, 0.55, 0.6) × `Bright` 0.6, Opacity = tex.a × `Blur` (0 ~ 1, 기본 0) × 0.55)

- [ ] **Step 1:** 'check' 단계 (에셋 있는지) 를 먼저 돌림 — Expected: 4개 MISSING
- [ ] **Step 2:** 그림 2장 (512 × 128 줄 · 512 × 512 원판) 을 그리고 'tex' · 'mats' 실행 (`build_boss_fx.py` 'tex' · 'mats' 와 같은 방식)
- [ ] **Step 3:** 'check' — Expected: 4개 있음, 머티리얼 컴파일 오류 0

### Task 3: 나이아가라 `NS_BossWind_Rotor` · `NS_BossWind_Dust` (MCP NiagaraToolset_System)

**Interfaces:**
- Consumes: `M_FX_WindStreak`, `M_FX_ImpactSmoke` (있는 연기 머티리얼), `M_FX_SparkAdd`
- Produces: `/Game/_Jelly/FX/NS_BossWind_Rotor` — 컴포넌트 +Z 쪽으로 부는 줄기 (원판 반지름 55 안에서 생김, 초당 28, 1300 ~ 2000 cm/s, 0.45 ~ 0.7초, 속도 방향 늘인 스프라이트 길이 140 ~ 300 · 폭 6 ~ 12, 흰색 알파 0.3 → 0, 컬 노이즈 약하게, 월드 기준 입자). `/Game/_Jelly/FX/NS_BossWind_Dust` — 컴포넌트 −X 쪽 (카메라 쪽) 으로: 바닥 먼지 덩어리 (연기 머티리얼, 갈색 알파 0.25, 크기 80 → 220) + 작은 부스러기 (어두운 점) + 스치는 긴 줄기 (`M_FX_WindStreak`, 버니 높이 둘레, 초당 6). 둘 다 Deactivate 하면 새로 안 생기고 남은 것은 수명대로 사라짐
- [ ] **Step 1:** GetSystemCompileState — Expected: 두 시스템 없음
- [ ] **Step 2:** 템플릿 이미터 (Fountain · DirectionalBurst 등) 로 만들고 값 설정 (30-2 방식)
- [ ] **Step 3:** 컴파일 상태 UpToDate

### Task 4: `BP_Drone` — 원판 · 바람 효과 · `WindFx(On)` (`build_boss_wind.py` 'drone', L_Home)

**Interfaces:**
- Produces: 컴포넌트 `RotorBlur_FL/FR/BL/BR` (Plane, 부모 `RotorPivot_*`, 위치 (0, 0, 8), 배율 0.66, `M_FX_RotorBlur`, 충돌 없음), `WindFx_FL/FR/BL/BR` (NiagaraComponent, 부모 `HoverRoot`, 위치 = 각 `RotorPivot_*` 상대 위치, 회전 0 = +Z, Auto Activate 끔, `NS_BossWind_Rotor`), 함수 `WindFx(On: bool)` (켜면 Activate (Reset 켬) · 끄면 Deactivate), Tick 끝에 원판 진하기 `Blur` = clamp((RotorBoost − 2.0) / 0.5, 0, 1) → 4개에 Set Scalar Parameter Value On Materials
- [ ] **Step 1:** 'check' — Expected: 컴포넌트 · 함수 없음
- [ ] **Step 2:** 'drone' 실행 → 컴파일 오류 0 · 저장
- [ ] **Step 3:** 'check' — Expected: 8개 컴포넌트 · 함수 있음

### Task 5: `BP_BossArena` — 자리 · 기울기 · 화각 · 바닥 먼지 · 켜고 끄기 (`build_boss_wind.py` 'arena', L_Home)

**Interfaces:**
- Consumes: Task 4 의 `WindFx(On)` (type id `Class|BPDrone|WindFx`)
- Produces: 변수 `WindPosX` 51150 · `WindPosZ` 760 · `WindTilt` −45 · `WindCamFov` 70 · `BossCamFov` 80 · `CamFovSpeed` 4 · `WindFovOn` (bool); 컴포넌트 `WindDust` (Niagara, `NS_BossWind_Dust`, 월드 (50900, 0, 370) 에서 −X 쪽, Auto Activate 끔); 함수 `CamFovUpdate(Dt)` (Event Tick 맨 끝: BossCam 의 카메라 컴포넌트 FOV 를 `WindFovOn ? WindCamFov : BossCamFov` 쪽으로 FInterpTo); `StartWind` 의 Move Component To 목적지 = (WindPosX, 버니 Y, WindPosZ) · 회전 (Pitch WindTilt, Yaw 180), 그 앞에 `Set WindFovOn` true; 도착 (`Set WindOn` true) 뒤 `WindFx(true)` + `WindDust` Activate (Y = 버니 Y 로 옮겨서); `WindSuccess` · `WindFail` 의 `Set WindOn` false 바로 뒤 `WindFx(false)` + `WindDust` Deactivate + `Set WindFovOn` false (IsDead 갈래 앞)
- [ ] **Step 1:** 'check' — Expected: 변수 · 함수 · 컴포넌트 없음
- [ ] **Step 2:** 'arena' 실행 → 컴파일 오류 0 · 저장, `bp_flow_dump.py` 로 StartWind · WindSuccess · WindFail · Tick 흐름 확인

### Task 6: Play 확인 · 손보기

- [ ] **Step 1:** `pie_wind_test.py` RUN='fail' · 'win' — Expected: `checks` 모두 PASS
- [ ] **Step 2:** 사진으로 모습 확인 (줄기 방향 · 양 · 원판 · 먼지), 필요하면 나이아가라 값 · `WindTilt` · `WindPos*` 만 손봄 → 다시 Step 1
- [ ] **Step 3:** 레이저 판에서 원판 0 (Review Focus 2) — 'win' 실행이 레이저 판까지 기록 (`blur_laser` ≤ 0.05)
- [ ] **Step 4:** HUD 포함 사진 1장 (창 확인 `editor_window_check.py` 뒤 `shot showui`, 창이 내려가 있으면 건너뜀)

### Task 7: 문서 · 커밋 목록
- [ ] HANDOFF 34장 (+ 맨 위 갱신 줄 · 1장 표), CLAUDE.md (마지막 갱신 · 5장 · 3-2 BP_BossArena / BP_Drone), PROJECT_MAP, claude_tools/README, Docs/UI_Source/Boss/README → 사용자에게 Git Bash 커밋 명령
