# 스테이지 일시정지 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 튜토리얼 · 메인 달리기 · 보스전에서 BackSpace (= 리모컨 뒤로, 빌드는 Esc 도) 로 게임을 멈추고 "계속 플레이하기" / "홈으로 돌아가기" 창을 띄운다.

**Architecture:** 블루프린트만. 새 위젯 `WBP_StagePause` (훈련소 `PausePopup` 사양 복사, `build_home_ui.py`) + `BP_GameManager` 이벤트 `PauseKey` · `ResumeGame` · `GoHomeFromPause` 와 키 2개, OSC · SkipKey 앞 일시정지 막기. 리모컨은 `DefaultGame.ini` 화면 규칙 한 줄.

**Tech Stack:** UE 5.8.4 에디터 파이썬 (`bp_build_helpers.py`, `UMGToolSet`), Play 자동 테스트 (slate post tick + 가짜 OSC UDP 7000).

**Spec:** `Docs/AI_Handoff/specs/2026-12-15-stage-pause-design.md`

## Global Constraints
- 블루프린트는 L_Home 을 연 채로, Play 중이 아닐 때만 고치고 컴파일 (`IsPIERunning` false)
- 노드 위치로 지우지 않기 (`node_xy` = (0, 0)), 반만 만든 상태면 `reload_from_disk.py`
- 글자: "일시정지" · "계속 플레이하기" · "홈으로 돌아가기"
- 홈 = Open Level (by Name) `L_Home`, 창 ZOrder 100
- 커밋은 사용자 (Git Bash), 파일을 하나하나 적기

## Review Focus
1. 멈춘 동안 들어온 카메라 동작 (`/jelly/squatup` 등) → 아무 것도 세지 않음, 이어 한 뒤에는 다시 셈 → Task 3 `osc_ignored` · `osc_after`
2. 멈춘 동안 건너뛰기 (`SkipKey`) → 순간이동 없음 → Task 3 `skip_ignored`
3. 타이틀 · 오프닝 · 게임오버 화면에서 `PauseKey` → 안 멈춤 → Task 3 `title_block` · `opening_block` · `gameover_block`
4. 이어 한 뒤 입력 Game Only · 커서 숨김 → Task 3 `resume_input`
5. 보스전 중 멈춤 → 드론 · 공격 진행이 멈추고, 이어 하면 다시 움직임 → Task 3 `boss_frozen` · `boss_moves`

---

### Task 1: 위젯 `WBP_StagePause`
**Files:** Create `Docs/UI_Source/StagePause/spec/spec_WBP_StagePause.json`, `Content/_Jelly/UI/WBP_StagePause.uasset` (by `build_home_ui.py` P = only [WBP_StagePause], spec_dir 그 폴더, ui_dir `/Game/_Jelly/UI`, fresh)
**Produces:** 위젯 클래스 `/Game/_Jelly/UI/WBP_StagePause.WBP_StagePause_C`, 버튼 변수 `Btn_Resume` · `Btn_Home`
- [ ] 사양 JSON (훈련소 `PausePopup` 원소 + 글자 바꿈 · 아이콘+글자 가운데)
- [ ] `build_stage_pause.py` step `ui` → 로그 `HUI WBP_StagePause widgets 13 vars 2`

### Task 2: `BP_GameManager` 일시정지 + 위젯 버튼 그래프
**Files:** Create `Docs/AI_Handoff/claude_tools/build_stage_pause.py` (steps check / ui / gm / widget / save), Modify `BP_GameManager.uasset`, `WBP_StagePause.uasset`, `Config/DefaultGame.ini`
**Produces:** GM 이벤트 `PauseKey()` · `ResumeGame()` · `GoHomeFromPause()`, 변수 `PauseWidget` (WBP_StagePause), 키 Backspace · Escape (Execute when Paused) ▷ PauseKey; 위젯 `Btn_Resume` OnClicked ▷ GM.ResumeGame, `Btn_Home` OnClicked ▷ GM.GoHomeFromPause
- [ ] Task 3 테스트를 먼저 돌려 RED 확인 (PauseKey 없음)
- [ ] step `gm`: 설계 "정한 것" 그대로, `OnOscMessageReceived_Event` · `SkipKey` 맨 앞에 Branch (Is Game Paused) False ▷ 원래 첫 노드
- [ ] step `widget`, step `save` (컴파일 오류 0 → 저장), ini 규칙 줄
- [ ] Task 3 테스트 GREEN

### Task 3: Play 자동 테스트 `pie_pause_test.py`
**Files:** Create `Docs/AI_Handoff/claude_tools/pie_pause_test.py` (결과 `Saved/ClaudeSurvey/pause/pause_<RUN>.json`, 로그 `CLAUDE| PZT`)
**Consumes:** Task 2 이벤트 이름, 리모컨 `RemoteAccept` / `RemoteBack` / `RemoteMove` / `GetTopScreenName` / `GetSelectedName`
- RUN `main` (L_MainStage): `pause_on` (Is Game Paused, 창이 뷰포트에, 맨 위 화면 WBP_StagePause, 커서 보임) · `frozen` (1.5초 동안 플레이어 · 버니 X 그대로) · `osc_ignored` (멈춘 동안 squatdown/up 3번 → RepSquat 그대로) · `skip_ignored` (멈춘 동안 SkipKey → X 그대로, 이어 한 뒤 X < 40000) · `resume_ok` (RemoteAccept = 계속 플레이하기 → 안 멈춤, 창 없음) · `resume_input` (커서 숨김) · `moves_again` (1초 뒤 X 늘어남) · `osc_after` (이어 한 뒤 squatup → RepSquat +1) · `back_resume` (다시 PauseKey → RemoteBack → 안 멈춤) · `gameover_block` (ShowGameOver 뒤 PauseKey → 안 멈춤)
- RUN `home`: PauseKey → RemoteMove(아래) → 선택 Btn_Home → RemoteAccept → 8초 안에 맵 L_Home, 안 멈춤
- RUN `boss`: 보스전 (SkipKey → BossActive) 4초 뒤 PauseKey → `boss_frozen` (2초 동안 드론 위치 · 버니 위치 그대로) → ResumeGame → `boss_moves` (2초 안에 드론이 움직임)
- RUN `tut` (L_JellyRoom): `title_block` (타이틀에서 PauseKey → 안 멈춤) → TitleStart → `opening_block` → OpeningEnd → BeginTutorial → 워밍업 → `warm_pause` (멈춤) → RemoteBack → `warm_resume`
- [ ] RED: Task 2 전에 `main` → `pause_on` FAIL
- [ ] GREEN: 4 RUN 모두 PASS, 저장 파일 백업 · 복원 (`pie_sound_test.py` SNT pre/post)

### Task 4: 빌드 + 문서
- [ ] `package_build.py` start → post → smoke (EXITCODE=0, 쿡 오류 0)
- [ ] HANDOFF 74장 · CLAUDE.md · README 표 3줄 · 준비물 문서 운영자 키 칸에 BackSpace / Esc
- [ ] 커밋 명령 (파일 목록)
