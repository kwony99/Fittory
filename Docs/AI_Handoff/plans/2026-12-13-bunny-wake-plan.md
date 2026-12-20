# 버니 깨우기 장면 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 오프닝 영상 다음에 팀원 클립으로 "버니 깨우기" 장면을 틀고 (전신 인식 → 허리 돌리기 5바퀴 → 같이 가자), 끝나면 태엽이 꽉 찬 채로 튜토리얼 달리기를 바로 시작.

**Architecture:** 영상 · 겹침 그림 · 상태 기계는 새 위젯 `WBP_BunnyWake` (ZOrder −1, HUD 아래) 하나에. 미리 연 Media Player 5개를 Tick 에서 바꿔 틀고, HUD `WBP_Subtitle` (그대로 위) 의 카드 · 태엽 칸 · 자막 함수를 부름. 버튼은 `WBP_BunnyWake` 가 만드는 `WBP_WakeGo` (ZOrder 20). `BP_GameManager` 는 오프닝 끝 → 장면 시작, OSC · 키를 장면으로 보내고, 같이 가자 뒤 `BeginTutorialAwake` → `BP_Player.StartAwakeRun`.

**Tech Stack:** UE 5.8 블루프린트 · UMG (에디터 파이썬 + `claude_tools/bp_build_helpers.py`), WmfMedia (File Media Source / Media Player / Media Texture / Media Sound Component), 컨테이너 파이썬 (ffmpeg · Pillow · cairo · numpy), Play 테스트 (에디터 파이썬 Slate 틱 + 가짜 OSC UDP 7000)

> 🆕 실행 결과 (12/13 밤): Task 1 ~ 5 끝, 기록 = HANDOFF.md 61장, 만들면서 바꾼 판단 = 설계 문서 끝 표 (①~⑩), 테스트 도구의 시간 검사 고침 = 61-11.

**Spec:** `Docs/AI_Handoff/specs/2026-12-13-bunny-wake-design.md` (팀원 HTML `Fittory_Bunny_Play_v11.html` 의 `draw()` 가 규칙의 원본)

## Global Constraints
- 클립 원본: `C:/Users/USER/Downloads/Fittory_Bunny_7Clips_v11-20261213T121038Z-1-001/Fittory_Bunny_7Clips_v11/0n_*.mp4`, HTML (그림 · 소리는 HTML 의 data URI 에서 꺼냄)
- 영상 파일: `Content/Movies/Wake01.mp4` · `Wake02.mp4` · `Wake06.mp4` (원본 그대로), `Wake03.mp4` · `Wake07.mp4` (원본 영상만 ×8 이어 붙임 25.6초, `-c copy -an`)
- 판 좌표 (1920×1080): 열쇠 그림 (558, 534) 160×144 · 24장 / 입 그림 (881, 785) 76×54 · 42장 / 누운 자세 섞기 영역 2개 (430, 416, 756, 454) · (855, 0, 620, 370), 가장자리 흐림 없음
- 섞기: 불투명도 = smoothstep(경과 / 0.33초), 그림 = 01 의 0번 장면 같은 자리. 시작은 03 프레임 ⌊(t mod 3.2) × 30⌋ 이 55 ~ 69 가 아닐 때만 (두 번 다)
- 감기: 1 · 2 · 3 · 5번째 = 딸깍 0.8초, 열쇠 프레임 ⌊t × 30⌋, 0.8초에 끝 (칸 +1) / 4번째 = 목소리 1.6초, 열쇠 프레임 ⌊(t − 0.10) × 30⌋ (0 ~ 23), 0.9초에 끝 (칸 +1), 입 프레임 ⌊t × 30⌋ (42 미만일 때만), 목소리가 끝나야 다음 감기 시작 / 열쇠 그림은 감는 동안만 / 5번째 시작 0.44초부터 섞기 → 섞기 끝 + 5바퀴 끝 + 목소리 끝 → 06
- 바퀴 받기: `ask` · `wait` 에서만, 5번까지. 전신 인식: `look` · `detect` 에서 (look 중이면 기억했다가 01 이 끝나면 섞기 없이 바로 02)
- 자막 (HUD `ShowLine(Line, Duration)`): 01 0.32 "온몸이 화면에 보이도록 서 줘." 60 · 02 0.08 "앗! 보인다...!" 1.62 · 02 1.70 "근데 나 태엽이 다 풀려서 몸이 하나도 안 움직여." 3.28 · 02 4.98 "등에 태엽 있지? 너가 감아줄래?" 2.58 · wait 시작 때 받은 바퀴가 0이면 "허리에 손을 올리고 골반을 크게 돌려 줘!" 60 (첫 감기 시작에 `HideLine`) · 4번째 +0.14 "조금만 더, 조금만..." 1.70 · 06 2.58 "고마워! 이제 움직일 수 있게 됐어." 2.70 · 06 5.28 "근데 나 혼자서는 태엽이 금방 풀리니까..." 2.18 · 06 7.46 "같이 가 줄 수 있어?" 60
- 카드 (HUD `ShowActionCard`): "카메라 설정" / "전신 인식" (막대 없음) → 02 의 4.98초에 "준비운동" / "골반 돌리기" + `SetHoldBar(n/5)` + `SetCardCount("n/5")` → 5바퀴 뒤 "준비운동" / "태엽 충전 완료" + 막대 1 + "5/5". 태엽 칸 = 끝난 바퀴 수
- 소리: GM Media Sound `WakeSound01` · `WakeSound02` · `WakeSound06` (`SC_Voice`, 1.2배) / `S_Wake_Tick` (`SC_SFX`, 볼륨 1.0, Play Sound 2D) / `VO_BUNNY_WAKE_OneMore` (`SC_Voice`, 에셋 볼륨 0.85, GM `VoiceBunny` 로) / 장면 동안 음악 없음 (`Snd_Begin` 환경음만)
- 시간: 장면 시작 검정 → 0.5초에 밝아짐 / 같이 가자 → 0.4초에 검정 / 그 뒤 `Start Camera Fade` 1 → 0 0.8초, 3.2초 뒤 출발
- ZOrder: `WBP_BunnyWake` −1, `WBP_WakeGo` 20 / 테스트 키: P = 한 바퀴 (있는 키), T = 전신 인식 (Task 4 에서 GM 이 안 쓰는지 확인, 쓰이면 K)
- 끄기 스위치: GM 변수 `SkipWake` (bool, 기본 false, 인스턴스 편집) — true 면 예전 흐름 (새 변수가 열린 레벨 인스턴스에서 0 이 돼도 장면이 켜진 쪽이 되게 거꾸로 이름)
- 하지 않음: 04 · 05 영상, `.uproject`, 레벨 저장 (L_JellyRoom · L_Art · L_MainStage), 메인 · 보스 · 홈. Play 중엔 BP 를 고치거나 컴파일하지 않음 (`IsPIERunning`). 커밋은 사용자 (Git Bash, 파일 하나하나)
- NoOpening (튜토리얼 "다시 하기") 은 지금 그대로 (시작 화면 + 3D 허리 돌리기)

## Review Focus
1. 감기를 빨리 · 많이: 02 대사 중 3번, 4번째 목소리 중 1번, 그 뒤 3번 더 → 모아서 순서대로, 목소리가 끝난 뒤 5번째, 6번째부터 무시 → Task 3 `queue`
2. 이미 서 있어서 인식이 01 중에 끝남 → 03 없이 01 끝 바로 02 → Task 3 `early`
3. 장면 중 `tracklost` → "어? 네가 잘 안 보여!" 자막 · 목소리가 안 나옴 → Task 4 `lost`
4. 클립을 바꿀 때 새 Media Texture 에 남은 옛 장면 (03 을 두 번째 틀 때 지난번 멈춘 장면) 이 비침 → 새 영상 그림은 새 플레이어 시간이 0.07초를 넘은 뒤에 보이고, 그때까지 이전 영상 그림을 둠 (06 → 07 은 서 있는 자세라 누운 그림으로 덮으면 안 됨) → Task 3 `hold`
5. 장면 도중 Play 를 끔 · 레벨을 다시 엶 → 플레이어 5개가 닫힘 (위젯 Destruct) → Task 3 `close`

---

### Task 1: 영상 · 그림 · 소리 준비 (컨테이너) + 에셋 가져오기

**Files:**
- Create: `Docs/UI_Source/Wake/tools/wake_prep.py` · `wake_prep_check.py` (컨테이너), 결과 `Docs/UI_Source/Wake/{movies,textures,sounds,preview}/`, `Docs/UI_Source/Wake/README.md`
- Create: `Docs/AI_Handoff/claude_tools/import_wake_assets.py` (에디터, 단계 `check` · `movies` · `tex` · `snd` · `media`)
- Create (에셋): `Content/Movies/Wake0{1,2,3,6,7}.mp4`, `/Game/_Jelly/Wake/` 에 `MS_Wake0n` · `MP_Wake0n` · `MT_Wake0n` (n = 1 · 2 · 3 · 6 · 7), `T_Wake_Neutral`, `T_Wake_BlendA` · `T_Wake_BlendB` (섞기 영역 2개를 잘라 낸 것), `T_Wake_Key_00..23`, `T_Wake_Mouth_00..41`, `T_Wake_KeyArc`, `T_Wake_GoBtn` · `T_Wake_GoBtn_H`, `S_Wake_Tick`, `VO_BUNNY_WAKE_OneMore`, `/Game/_Jelly/UI/Textures/GameHUD/T_GH_Card_FullBody` · `T_GH_Card_Check`

**Interfaces:**
- Produces: 위 경로. `MP_Wake0n`: Play On Open ✘, Loop = (n ∈ {3, 7}). `MT_Wake0n`: Media Player = `MP_Wake0n`, Clear Color (0, 0, 0, 0). 텍스처: 그룹 UI, 밉 없음, 압축 UserInterface2D (Neutral · BlendA/B 는 Default). 사운드: 위 Global 값

- [ ] **Step 1:** `wake_prep_check.py` — 영상 5개 있음, 01 · 02 · 06 md5 = 원본, 03 · 07 = 768프레임 · 25.6초 · 소리 트랙 없음 · 96프레임마다 원본 0번 장면과 같음, Neutral = 01 0번 (디코드 차이 0), BlendA/B = Neutral 의 두 영역, Key 24장 160×144 · Mouth 42장 76×54 = HTML 판에서 자른 것과 픽셀 같음, 소리 2개 길이 0.80 · 1.60초 + 원본 클립 소리와 상관 > 0.95, 아이콘 · 버튼 PNG 는 RGBA
- [ ] **Step 2:** 실행 → Expected: 파일이 없어서 FAIL
- [ ] **Step 3:** `wake_prep.py` — ffmpeg concat + `-movflags +faststart`, HTML data URI → 판을 잘라 PNG, 떨림 선 · 버튼 · 사람 · 체크 그림은 시안 3장에서 재서 cairo 로 (기존 `T_GH_Card_HipCircle` 과 같은 선 굵기 · 색), 버튼 손 아이콘은 시안 3 에서 오려 냄
- [ ] **Step 4:** `wake_prep_check.py` → Expected: 전부 PASS + `preview/` (03 위에 열쇠 · 입 · 떨림 선을 겹친 장면 몇 장, 버튼 · 카드 그림)
- [ ] **Step 5:** PC 로 보내기, `import_wake_assets.py` `check` → Expected: 없음 (RED) → `movies` · `tex` · `snd` · `media` → `check` 모두 있음 · 속성 맞음 (GREEN)

### Task 2: HUD 카드에 "n/5" 와 새 그림 규칙

**Files:**
- Create: `Docs/AI_Handoff/claude_tools/build_wake_hud.py` (단계 `check` · `hud`), `Docs/AI_Handoff/claude_tools/pie_wake_test.py` (장면 `hud`)
- Modify: `/Game/_Jelly/UI/WBP_Subtitle`

**Interfaces:**
- Consumes: `T_GH_Card_FullBody` · `T_GH_Card_Check` (Task 1)
- Produces: `WBP_Subtitle.SetCardCount(Count: Text)` — 빈 글자면 `CardCount` Collapsed + `TimeBarBox` 원래 너비, 아니면 보임 + 막대 오른쪽 끝을 글자 앞까지 (시안 2 의 막대 · 글자 자리, 시안 px × 1.1483 = UE px). `CardIconFor` 맨 앞에 규칙 3개: '전신' → FullBody, '골반' → HipCircle, '완료' → Check

- [ ] **Step 1:** `hud` 장면 (L_JellyRoom?NoOpening, 시작 화면 위젯은 테스트가 지움): `ShowActionCard("카메라 설정","전신 인식")` → 그림 = FullBody · 글자 맞음 / "골반 돌리기" → HipCircle / "태엽 충전 완료" → Check / "점프 스쿼트" → JumpSquat (그대로) / `SetCardCount("3/5")` → `CardCount` 보임 "3/5" + 막대 폭 줄어듦 / `SetCardCount("")` → 숨김 + 원래 폭 / 사진 1장
- [ ] **Step 2:** 실행 → Expected: `SetCardCount` 없음 · 그림 = 다른 것 (FAIL)
- [ ] **Step 3:** `build_wake_hud.py` `hud` → 컴파일 · 노드 오류 0 · 저장
- [ ] **Step 4:** `hud` 장면 → Expected: 전부 PASS, 사진에서 "3/5" 가 막대 오른쪽 (시안 2 와 비교)

### Task 3: 장면 위젯 `WBP_BunnyWake` · `WBP_WakeGo`

**Files:**
- Create: `Docs/AI_Handoff/claude_tools/build_wake_widget.py` (단계 `check` · `layout` · `go` · `logic`)
- Modify: `pie_wake_test.py` (장면 `widget`)
- Create (에셋): `/Game/_Jelly/Wake/WBP_BunnyWake`, `/Game/_Jelly/Wake/WBP_WakeGo`

**Interfaces:**
- Consumes: Task 1 에셋, Task 2 `SetCardCount`, HUD (`Get Actor Of Class(BP_Player).SubtitleWidget`) `ShowActionCard` · `SetHoldBar(Percent)` · `ShowLine(Line, Duration)` · `HideLine` · `WindGauge.UpdateCells`, GM (`Get Actor Of Class(BP_GameManager)`) `VoiceBunny(Voice)`
- Produces (`WBP_BunnyWake`):
  - 읽기용 변수 (테스트 · 디버그): `Phase` (Name: `look` · `detect` · `toask` · `ask` · `wait` · `rise` · `end` · `done`), `Accepted` · `Finished` · `ActiveClip` · `ShownClip` (int), `FullBodyOK` (bool), `ClipTime` · `TurnTime` · `VoiceTime` · `BlendAlpha` (float, 없으면 −1)
  - `StartScene()` — 플레이어 5개 Open Source, `WBP_WakeGo` 만들어 Z 20 (`GoWidget`, 그 `WakeOwner` = self), 01 재생, 카드 "카메라 설정/전신 인식", 칸 0, 검정 0.5초에 밝아짐, `Phase = look`
  - `RegisterFullBody()` · `RegisterHipTurn()` · `PressEnter()` (`end` 일 때만 `GoTogether`) · `GoTogether()` (`end` 일 때만: 버튼 숨김 · 커서 끔 · `HideLine` · `GoWidget.FadeToBlack(0.4)` → `Phase = done` → GM `WakeDone`)
  - `end` 에 들어갈 때: `GoWidget.ShowButton()` (Game And UI, 커서 켬, 포커스 없음)
  - Destruct: 플레이어 5개 Close, `GoWidget` Remove
- Produces (`WBP_WakeGo`): 변수 `WakeOwner` (WBP_BunnyWake), `ShowButton()`, `FadeToBlack(Seconds: float)`, 버튼 `GoButton` On Clicked → `WakeOwner.GoTogether`

- [ ] **Step 1:** `widget` 장면 — L_JellyRoom?NoOpening, 시작 화면을 지우고 위젯을 Z −1 로 만들어 `StartScene`. 0.05초마다 기록 (변수 전부 · 플레이어 시간 · 카드 글자 · `CardCount` · 칸 · 자막). 판마다 입력을 다르게 3판:
  - 판 A (보통): 3.5초에 `RegisterFullBody`, 02 중 1번, wait 에서 1초 간격 4번
  - 판 B (`early` · `queue`): 0.5초에 `RegisterFullBody`, look 중 `RegisterHipTurn` 1번, 02 중 3번, 4번째 목소리 중 1번, 그 뒤 3번
  - 판 C (`close`): ask 중에 위젯 Remove
  - 검사 `order` (look → detect → toask → ask → wait → rise → end), `early` (판 B: detect · toask 없이 01 끝 2.4 ± 0.2초에 ask), `ignore` (look · toask · rise · end 중 바퀴 = 무시, 최대 5), `queue` (감기 시작 간격 ≥ 0.8초, 5번째는 목소리 1.6초 뒤), `turn` (칸 +1 = 감기 시작 0.8 ± 0.1초, 4번째 0.9 ± 0.1초, 열쇠는 감는 동안만, 입은 목소리 1.4초까지), `blend` (섞기 시작 때 03 프레임 55 ~ 69 아님, 5번째는 시작 ≥ 0.44초, 06 은 섞기 끝 뒤), `card` (02 의 4.98 ± 0.15초에 "골반 돌리기"·"0/5", 5바퀴 뒤 "태엽 충전 완료"·"5/5"), `lines` (자막이 Global 시간 ± 0.15초), `hold` (`ShownClip` 이 바뀌는 순간 새 플레이어 시간 ≥ 0.07초), `end` (06 9.7 ± 0.3초 뒤 end, 버튼 보임, 커서 켬, `PressEnter` → done), `close` (판 C: 플레이어 5개 닫힘, 버튼 위젯 없음)
  - 사진 (에디터 창이 떠 있을 때만): look · detect · ask (카드 바뀐 뒤) · 감기 중 · 4번째 · rise · end
- [ ] **Step 2:** 실행 → Expected: `WBP_BunnyWake` 없음 (FAIL)
- [ ] **Step 3:** `build_wake_widget.py` `layout` (빈 함수까지) → `go` → `logic`, 컴파일 · 노드 오류 0
- [ ] **Step 4:** `widget` 장면 → Expected: 전부 PASS, 사진에서 열쇠 · 입이 영상 자리에 맞고 HUD 가 시안과 같음

### Task 4: 게임 매니저 · 플레이어 연결

**Files:**
- Create: `Docs/AI_Handoff/claude_tools/build_wake_gm.py` (단계 `check` · `player` · `gm`)
- Modify: `pie_wake_test.py` (장면 `flow` · `lost` · `noopening`), `/Game/_Jelly/Blueprints/BP_GameManager`, `/Game/_Jelly/Blueprints/BP_Player`

**Interfaces:**
- Consumes: Task 3 `StartScene` · `RegisterFullBody` · `RegisterHipTurn` · `PressEnter`, `WakeDone` 을 GM 에 만듦
- Produces (GM): 변수 `WakeOn` · `SkipWake` · `WakeWidget`, 컴포넌트 `WakeSound01` · `WakeSound02` · `WakeSound06`, 이벤트 `StartWake` · `WakeDone` · `BeginTutorialAwake` / (Player) 이벤트 `StartAwakeRun`
  - `OpeningEnd`: `Start Camera Fade` 뒤 Branch(`SkipWake`) False ▷ `Snd_Begin` ▷ `StartWake` / True ▷ 원래 (`Snd_Begin` ▷ `Snd_BgmBegin` ▷ `ShowStartScreen`)
  - `StartWake` ▷ `WakeOn` true ▷ Game Only · 커서 끔 ▷ `WakeSound0n.SetMediaPlayer(MP_Wake0n)` · 1.2 ▷ `RequestRecalibrate` ▷ `WBP_BunnyWake` 만들고 Z −1 (`WakeWidget`) ▷ `StartScene`
  - OSC 달리기 전: `hipcircle` · `twist` → `WakeOn` 이면 `RegisterHipTurn` / `trackok` → `WakeOn` 이면 `RegisterFullBody` / `tracklost` → `WakeOn` 이면 무시. 아니면 원래대로
  - 키: Enter (OpeningOn 검사 다음) `WakeOn` → `PressEnter` / P → `WakeOn` 이면 `RegisterHipTurn` 아니면 `AddWarmup` / T → `WakeOn` 이면 `RegisterFullBody`
  - `WakeDone` ▷ `WakeOn` false ▷ `Start Camera Fade` (1 → 1, 유지) ▷ `WakeWidget` Remove ▷ `BeginTutorialAwake`
  - `BeginTutorialAwake` ▷ Game Only · 커서 끔 ▷ `Start Camera Fade` (1 → 0, 0.8) ▷ 자막 "정말?! ...좋아, 해 보자!" 3.69 ▷ `VoiceBunny(VO_BUNNY_S4_06)` ▷ 플레이어 카메라로 1.5초 (EaseOut, 2) ▷ Delay 3.2 ▷ `PlayerRef.StartAwakeRun`
  - `StartAwakeRun` ▷ `WindGauge = WindMax` ▷ `UpdateCells` ▷ `IsWarmingUp` false ▷ `HideActionCard` ▷ `ManagerRef.StartRun` ▷ `BunnyRef.PlayRun` ▷ `PlayRun`

- [ ] **Step 1:** 장면 `flow` (L_JellyRoom 그냥 → `TitleStart` → 2초에 `OpeningEnd` → 가짜 OSC `trackok` · `hipcircle` ×5 → end 에서 `PressEnter`): 시작 화면이 안 뜸 (`StartWidget` 없음, `WaitingStart` false), 위젯 Z −1 + HUD 보임 + 카메라 패널 보임, 장면 중 음악 꺼짐 · 환경음 켜짐, `WakeSound02` 가 02 동안 재생, 같이 가자 뒤 4.5초 안에 `RunStarted` true · `WindGauge` 5 · `IsWarmingUp` false · 카드 숨김 · 위젯 없음 · 플레이어 5개 닫힘 · 자막 "정말?! ...좋아, 해 보자!", 출발 뒤 음악 켜짐, 10초 뒤에도 버니 · 플레이어가 앞으로 감
  - `lost`: wait 중 `tracklost` → 자막이 "잘 안 보여" 가 아님, Vo_Lost 안 나옴. 키 T · P 로도 장면이 끝까지 감
  - `noopening`: L_JellyRoom?NoOpening → 시작 화면 → `BeginTutorial` → P ×5 → `RunStarted` (원래 길)
- [ ] **Step 2:** 실행 → Expected: `flow` 가 시작 화면으로 감 (FAIL), `noopening` PASS
- [ ] **Step 3:** T 키 · `Snd_BgmRun` (앞 음악 없이 트는지) 확인, `build_wake_gm.py` `player` → `gm` (컴파일 · 노드 오류 0, 저장)
- [ ] **Step 4:** `flow` · `lost` · `noopening` → Expected: 전부 PASS

### Task 5: 문서 · 커밋 안내
- [ ] **Step 1:** `HANDOFF.md` 62장 (🆕 실제 61장 — HANDOFF.md 가 60장에서 끝나 있어서) + 맨 위 갱신 줄, `CLAUDE.md` (흐름 요약 · 3장 · 5장), `claude_tools/README.md` (새 도구 6개), 설계 문서에 바뀐 판단 반영
- [ ] **Step 2:** 사용자에게: 실제 웹캠으로 할 확인 (전신 인식 · 허리 돌리기 · Enter · 클릭 · 소리 크기), 커밋 명령 (파일 하나하나, 에셋 · 영상 · 문서 · 도구)
