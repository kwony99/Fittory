# 승리 만세 + 표정 (팀원 Bunny_Victory + Head_Color_Happy) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 팀원이 보낸 만세 애니(`Bunny_Victory`)와 웃는 얼굴(`Head_Color_Happy`)을 클리어 화면 · 드론 쓰러짐 · 훈련 완료 버니에 넣는다 (기본 버니 + 의상 5벌).

**Architecture:** 애니는 21장 길 그대로 (`SK_BunnyEx` 뼈대로 가져와 `RTG_BunnyExV3` 로 V3 뼈대에 리타깃). 몽타주 대신 `Ex_Victory_V3` (전체 0~124, 1번) + `Ex_VictoryLoop_V3` (28~124, 반복). 표정은 애니 곡선 `FaceBlend` (Material 표시) → 버니 머티리얼 스칼라 `FaceBlend` → 머리 그림 Lerp(기본, 웃음).

**Tech Stack:** UE 5.8.4 에디터 파이썬 (`unreal`), 컨테이너 파이썬 (FBX 손질 `bunny_ex_prep.py`, PIL), MCP (Slate Type / Logs / PIE).

**Spec:** 대화에서 승인된 표 (12/03 10:51 "이 계획대로 진행하자 … 드론을 쓰러뜨린 순간도 새 만세로") + 팀원 가이드 (`/mnt/user-data/uploads/e705af70-attachment.txt`)

## Global Constraints
- C++ 빌드 금지 (오늘, 멈춘 에디터 PID 50880 가 Live Coding 잠금)
- `L_Art` 저장 금지, `L_MainStage.umap` 저장 안 함 (11/22 부터 커밋 밖 — 인스턴스 값은 기본값을 따르게), 머티리얼 4개 · `BP_ObstacleTrigger` 손대지 않음
- Play 중이면 블루프린트 고치기 · 컴파일 금지 (`IsPIERunning`)
- 에디터 창 최소화 중 사진 금지 (`_safe_shot`)
- FaceBlend: 0 @ 0초, 1 @ 0.5초 (24 fps 12프레임), Constant 보간. 반복 애니는 처음부터 끝까지 1
- 반복 구간 = 프레임 28 ~ 124 (28 = 124 자세, FBX 에서 확인)
- 새 애셋 이름: `/Game/_SourceArt/BunnyEx/Ex_Victory`, `/Game/_SourceArt/bunny_v3/Anims/Ex_Victory_V3` · `Ex_VictoryLoop_V3`, `/Game/_SourceArt/bunny_v3/Head_Color_Happy`
- 사용자 저장 파일은 테스트 앞뒤로 `save_guard.py`

## Review Focus
1. 만세 뒤 다른 애니 (Idle, 탈출 달리기) 로 바뀌면 얼굴이 기본으로 돌아오는가 → Task 5 타임라인 (`face_after` = 0)
2. 만세 뒤 라커룸에서 의상을 갈아입으면 머티리얼이 섞이지 않는가 (동적 머티리얼이 남는 문제) → Task 5 `skin_mats_match`
3. 의상을 입은 채 만세 → 의상 머리에서도 웃는가 → Task 5 skin 타임라인 (`face_skin` = 1)
4. 반복 이음새에서 깜빡이지 않는가 (전체 → 반복으로 넘어가는 순간 FaceBlend 가 0 으로 한 프레임 떨어지는지) → Task 5 타임라인 최소값
5. L_MainStage · L_Home 을 새로 열었을 때 인스턴스 값이 새 기본값을 따르는가 → Task 4 check

---

### Task 1: 파일 준비 (컨테이너 → PC)
**Files:** Create (PC, 커밋 안 함): `Saved/BunnyEx/Bunny_Exercises_v2_x37.fbx`, `Saved/BunnyEx/Head_Color_Happy.png`
- [ ] `python3 -I bunny_ex_prep.py Bunny_Exercises_Unreal.fbx Bunny_Exercises_v2_x37.fbx` → 옛 손질본과 바인드 자세 차이 0 (`cmp_rig.py`)
- [ ] 두 파일을 PC 에 쓰고 다시 가져와 md5 같음

### Task 2: 만세 애니 (`claude_tools/build_victory.py` STEPS 'import' · 'rig' · 'loop' · 'curve' · 'check')
**Interfaces:** Produces `Ex_Victory_V3` (124 프레임, 5.1667초), `Ex_VictoryLoop_V3` (96 프레임, 4.0초), 둘 다 곡선 `FaceBlend`; V3 뼈대 곡선 메타 `FaceBlend` Material = True
- [ ] 'import': 애니만 (`import_mesh` 끔, `skeleton` = `SK_BunnyEx_Skeleton`) → 임시 폴더 → `Bunny_Victory` 를 `Ex_Victory` 로, 나머지 · 임시 폴더 지움
- [ ] 'rig': `duplicate_and_retarget([Ex_Victory], SK_BunnyEx, SK_Bunny_V3, RTG_BunnyExV3, suffix _V3)` → `Fix_Knee_*` 곡선 지움
- [ ] 'loop': `Ex_Victory_V3` 복제 → `resize_in_frames(96, 0, 28)` → `Ex_VictoryLoop_V3`
- [ ] 'curve': `FaceBlend` 키 (전체: 0@0, 1@0.5 Constant / 반복: 1@0, 1@끝 Constant), 뼈대 메타 Material
- [ ] 'check' 기대값: 프레임 124 / 96, 서 있음 (Hips Z > 25), 반복 t ↔ 전체 t+28/24 뼈 위치 차 < 0.1 cm, 반복 처음 ↔ 끝 < 0.1 cm, FaceBlend 전체 0.45초 = 0 · 0.5초 = 1 · 5.1초 = 1, 반복 0 · 2 · 4초 = 1

### Task 3: 웃는 얼굴 그림 + 머티리얼 (`claude_tools/build_face_mats.py`)
**Interfaces:** Produces 머티리얼 스칼라 `FaceBlend` (기본 0) — `Head_Mat` · `Hair_Mat` · `M_Skin_Tex`(스위치 `UseFace`, 텍스처 `FaceDefault` = Head_Color · `FaceHappy` = Head_Color_Happy)
- [ ] `Head_Color_Happy` 가져오기 (sRGB, TC_DEFAULT, TEXTUREGROUP_WORLD = Head_Color 와 같게)
- [ ] `Head_Mat` · `Hair_Mat`: BaseColor ← Lerp(A 기존 그림 RGB, B Happy RGB, Alpha `FaceBlend`)
- [ ] `M_Skin_Tex`: BaseColor ← StaticSwitch `UseFace` (False = BaseTex, True = BaseTex + FaceBlend × (FaceHappy − FaceDefault)), Used with Skeletal Mesh 켬
- [ ] MI 10개 (`MI_{Cook,Explorer,Police,Sailor,Winter}_{Head,Hair}`) `UseFace` = True
- [ ] check: 세 머티리얼 scalar 이름에 `FaceBlend`, MI 10개 스위치 True, 다른 MI 는 False, 컴파일 오류 0, 바뀐 패키지 = 이 목록만

### Task 4: 블루프린트 (`claude_tools/build_victory_bp.py`, L_Art 열린 채 = L_MainStage · L_Home 닫힌 채)
**Interfaces:** Consumes Task 2 애셋. Produces `BP_BossArena.ClearLoopAnim` (AnimSequenceBase, 인스턴스 편집)
- [ ] CDO: BossArena `ClearAnim` · `VictoryAnim` = `Ex_Victory_V3`, `ClearLoop` = false, `ClearLoopAnim` = `Ex_VictoryLoop_V3` / HomeManager `ShowAnim` = `Ex_Victory_V3`, `DoneLoop` = `Ex_VictoryLoop_V3`
- [ ] `PlaceClearShot` 맨 끝: Retriggerable Delay (Duration ← Get Play Length (ClearAnim)) ▷ → Is Valid (ClearLoopAnim) ▷ → Play Animation (Target ← Get Skeletal Mesh (Bunny), New Anim ← ClearLoopAnim, Looping ✔)
- [ ] 컴파일 오류 0, `bp_flow_dump` 로 새 꼬리 확인
- [ ] L_MainStage · L_Home 을 새로 열어 인스턴스 값 = 새 기본값 (L_Home 이 다르면 고치고 L_Home 만 저장, L_MainStage 가 다르면 멈추고 사용자에게)

### Task 5: Play 테스트 (`claude_tools/pie_victory_test.py`)
- [ ] L_Home: ShowDone → 0.1초마다 (애니 이름, 머리 FaceBlend) 기록 7초 → StopTraining → 1초 → 의상 1 (EquipSkin) → 머티리얼 = 의상 메시 것 → ShowDone → 3초 기록, 사진 (기본 얼굴 0.3초 · 웃는 얼굴 1.5초)
  - 기대: 0.45초 전 0, 0.55초 뒤 1, 5.17초쯤 애니가 `Ex_VictoryLoop_V3` 로 바뀌어도 1 유지 (최소값 1), Idle 뒤 0, 의상 머티리얼 일치, 의상에서도 1
- [ ] L_MainStage: pie_stage_clear_test 'run' 순서 + 같은 기록 (DroneDefeated 만세 → 탈출 달리기 0 → 클리어 화면 만세 → 5.17초 뒤 반복, 1 유지)

### Task 6: 문서 + 커밋 안내
- [ ] HANDOFF 26장 · 맨 위 갱신 · 1장 커밋 표 (`d371e58` 줄 포함), CLAUDE.md (3-4 · 5장 · "커밋하지 않는 파일" 에 L_MainStage.umap), PROJECT_MAP, README 표
- [ ] `changed_since.py` 로 바뀐 파일 → `git add` 하나하나
