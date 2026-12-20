# 게임 안 UI 새 시안 적용 — 작업 계획 (2026-11-30)

> For agentic workers: superpowers:executing-plans 로 한 단계씩. 체크박스로 진행 표시.

**Goal:** 설계 `DESIGN.md` 의 7가지 (카메라 칸 · 운동 패널 · 행동 카드 + 카메라 패널 · 태엽 게이지 · 튜토리얼 시작 · 메인 챕터 시작 · 튜토리얼 완료) 를 지금 위젯 안에서 새 모양으로 바꾼다.

**Architecture:** 컨테이너 파이썬이 시안에서 그림을 잘라 `Docs/UI_Source/GameHUD/textures/` 에 둔다 → 에디터 파이썬 `claude_tools/build_game_hud.py` 가 단계별로 (tex · camview · expanel · card · campanel · gauge · tutstart · mainstart · tutclear · home) 위젯 트리를 고치고 (UMGToolSet `AddWidget` · `MoveWidget` · `WrapWidgets` · `RemoveWidget`) 그래프는 필요한 곳만 노드 단위로 (`bp_build_helpers.py`) 고친다. 다시 돌려도 두 번 안 끼움.

**Tech Stack:** UE 5.8.4 에디터 파이썬 + UMGToolSet + BlueprintTools, 컨테이너 Python (Pillow · numpy · OpenCV), Noto Sans KR (`/Game/_Jelly/Home/UI/Fonts/F_NotoSansKR`).

**Spec:** `Docs/UI_Source/GameHUD/DESIGN.md`

## Global Constraints
- 위젯 이름 · 변수 · 이벤트 · 함수 (블루프린트가 부르는 것) 는 바꾸지 않음: `CameraImage` · `StatusText` · `TrackingBadge` · `WaitingPanel` (C++ BindWidget), `Icon` · `DemoImage` · `HeaderText` · `TitleText` · `Instruction` · `CountText` · `MyPoseView`, `ActionCard` · `CardTitle` · `CardName` · `CardImage` · `TimeBarBox` · `TimeBar`, `Cell1~5` · `DamageBorder` · `MinusOne` · `DamageAnim`, `StartButton`, `Begin`
- 크기: 1920×1080 = 시안 px × 1.148, 글자 = 시안 px × 1.148 × 0.75
- 카메라 칸: 가로 ÷ 세로 ≤ 0.75, 화면은 덮기 (ScaleToFill) + 잘라 냄
- 에셋 경로에 `//` 금지, PC 로 보낸 스크립트는 md5 확인 뒤 실행, Play 중 수정 · 컴파일 금지, 최소화된 창 사진 금지
- 레벨 저장은 L_MainStage 를 건드릴 때만 Ctrl+S, `L_Art` 저장 금지, 머티리얼 4개 저장 금지
- 커밋은 마지막에 사용자가 (파일 하나하나)

## Review Focus
1. 보스전 카드 (바람 버티기 `SetHoldBar`, 펀치 시간 막대) — 새 카드에서도 막대가 보이고 줄어드는지
2. 튜토리얼 카드 (시간 막대 없음) — 막대 칸이 접혀도 카드 모양이 깨지지 않는지
3. 카메라가 없을 때 (`WaitingPanel` · "카메라 준비 중…") 와 캘리브레이션 글자가 새 칸 안에 보이는지
4. 오블리크 연습 패널 (그림 · 제목 · 개수 "n / 2" 를 다른 함수가 넣음) 이 새 패널에서도 맞게 나오는지
5. 튜토리얼 완료 뒤 마우스 · Enter · R 키 — 단추가 눌리고 레벨이 넘어가는지

---

### Task 1: 그림 만들기 + 가져오기
**Files:** Create `Docs/UI_Source/GameHUD/tools/make_gamehud_tex.py`, `Docs/UI_Source/GameHUD/textures/T_GH_*.png`, `Docs/AI_Handoff/claude_tools/build_game_hud.py` (단계 'tex')
**Produces:** `/Game/_Jelly/UI/Textures/GameHUD/` — `T_GH_Icon_Book` · `T_GH_Step_Warmup` · `T_GH_Step_Squat` · `T_GH_Step_Oblique` · `T_GH_Step_Lunge` · `T_GH_Step_Obstacle` · `T_GH_Chevron` · `T_GH_Icon_Flag` · `T_GH_Icon_Home` · `T_GH_Icon_Check` · `T_GH_Icon_Retry` · `T_GH_Card_Squat` · `T_GH_Card_JumpSquat` · `T_GH_Card_Oblique` · `T_GH_Card_HipCircle` · `T_GH_Card_Lunge` (흰색) · `T_GH_Demo_Squat` · `T_GH_Gauge_Key` · `T_GH_Gauge_CellOn` · `T_GH_Gauge_CellOff` · `T_GH_Gauge_Damage` · `T_GH_Play9` (주황 버튼 9조각) · `T_GH_CamMask9` (둥근 모서리 가리개 9조각, 흰색 = 색 입힘)
- [ ] 시안에서 잘라 냄 + 손질 (배경 지우기, ▶ 지우기, 흰색 만들기, 1.148배) → 미리 보기 한 장으로 확인
- [ ] PC 로 보내고 md5 확인 → 'tex' 실행 → 로그 `CLAUDE| GH tex 23` (개수) 확인

### Task 2: 카메라 칸 + 운동 패널
**Files:** `build_game_hud.py` 단계 'camview' · 'expanel' · 'subpanel'
**Consumes:** Task 1 텍스처. **Produces:** `WBP_CameraView` 루트 `Frame` (Overlay, 잘라 냄) > `Fit` (ScaleToFill) > `ViewSize` > `View` > `CameraImage`, `Frame` 바로 아래 `WaitingPanel` · `StatusText` · `TrackingBadge`. `WBP_ExercisePanel` 새 위젯 `DemoBox` · `CamBox` · `CamMask` · `Divider` · `CountNow` · `CountMax` (CountText 는 숨김, Tick 이 나눔)
- [ ] camview: WrapWidgets([Fit], Overlay) → `Frame` 이름, 세 위젯 MoveWidget, Fit = ScaleToFill, Frame clipping ClipToBounds, 모양 (대기 판 · 알약)
- [ ] expanel: 판 · 글자 · 칸 두 개 3:4 · 개수 막대를 시안 m07 대로, 그래프 Tick 에 CountText → CountNow / CountMax
- [ ] subpanel: `WBP_Subtitle` 의 `ShowPracticePanel` PanelT 0 → 1 · PanelAtCenter false, PanelEnd* 값 (스쿼트 · 오블리크 같은 값) 새 패널 크기로
- [ ] 확인: 컴파일 3개 OK → Play (L_JellyRoom, 가짜 카메라 화면 `camfeed_test_pattern.py`) 연습 패널 · 오블리크 패널 사진: 카메라가 칸을 꽉 채움, 네 귀퉁이 색이 다 보임 (위아래 안 잘림), "0 / 2" 두 색

### Task 3: 행동 카드 + 카메라 패널
**Files:** `build_game_hud.py` 단계 'card' · 'campanel' · 'cardlogic'
**Produces:** `WBP_Subtitle` 함수 `CardIconFor(Name: Text) -> Texture2D` (이름에 "점프" → JumpSquat, "스쿼트" → Squat, "오블리크"·"옆구리"·"줄" → Oblique, "허리" → HipCircle, "런지" → Lunge, 그 밖 → 없음), 카드 위젯 새 배치 (가로 카드: `CardImage` 아이콘 · `CardDivider` · `CardTitle` / `CardName`, 아래 `TimeBarBox`), `WBP_CameraPanel` 제목 숨김 · 카메라가 판을 채움
- [ ] card + cardlogic: `ShowActionCard` 의 SetBrushFromTexture Texture ← CardIconFor(ActionName), BP_Player 카드 제목 "3초 안에 동작!" → "3초 안에"
- [ ] campanel: 크기 · 자리 (카드 아래, 오른쪽 맞춤), 가리개 색 = 판 남색
- [ ] 확인: 컴파일 OK → Play (L_MainStage, `pie_mainstage_driver.py` 식 가짜 OSC) 카드 3종 (스쿼트 · 점프 스쿼트 · 오블리크) 아이콘 · 막대, 보스 바람 게이지 막대 사진

### Task 4: 태엽 게이지
**Files:** `build_game_hud.py` 단계 'gauge'
- [ ] 판 · 열쇠 · 칸 5개 시안 m05 대로, `UpdateCells` 의 그림 두 개를 `T_GH_Gauge_CellOn` / `Off` 로, `PlayDamage` 의 칸 간격 109 → 새 간격, `DamageBorder` · `MinusOne` 새 자리
- [ ] HUD `WindGauge` 크기 · 자리 (막대 가운데가 드론 체력바와 같은 줄)
- [ ] 확인: Play 에서 태엽 5 → 실패 1번 → 4 (오른쪽 칸 회색 + 빨간 테두리가 그 칸 위) 사진

### Task 5: 튜토리얼 시작 + 메인 챕터 시작 + 홈 챕터 이름
**Files:** `build_game_hud.py` 단계 'tutstart' · 'mainstart' · 'home'; `Docs/UI_Source/Home/spec_v2/spec_WBP_Home.json` · `spec_WBP_ChapterSelect.json` 글자
**Produces:** `WBP_TutorialStart` 변수 `ShowLunge` (bool, 기본 false), `WBP_MainStageStart` 새 `HomeButton` (→ Open Level `L_Home`)
- [ ] tutstart: 흐림 + 판 (m06), 4번째 칸은 Construct 에서 ShowLunge 로 그림 · 글자 고름, 옛 `Panel` · `Title` · `Steps` · `Hint` 지움
- [ ] mainstart: 흐림 + 판 (m09), 옛 위젯 (Title · Subtitle · Card · Item1~4 · RuleRow · Hint · Vignette) 지움, Tick 을 새 들어오는 애니로 (Dim · Panel), `Begin` 그대로
- [ ] home: `WBP_Home.ChapterDesc` · `WBP_ChapterSelect.CardCName` = "폐기 레일"
- [ ] 확인: Play 두 맵에서 시작 화면 사진 → 단추 누름 → 워밍업 시작 (`WaitingStart` false)

### Task 6: 튜토리얼 완료
**Files:** `build_game_hud.py` 단계 'tutclear'
**Produces:** `WBP_TutorialClear` 단추 `HomeButton` · `RetryButton`, 이벤트 `GoHome` · `Retry` (페이드 0.4초 → Open Level)
- [ ] 위젯 (흐림 + 판 m08) + 그래프
- [ ] BP_Player `TutorialEnd`: AddToViewport 뒤 Game And UI + 마우스 커서, 2.5초 뒤 검은 페이드 줄 지움
- [ ] BP_GameManager Enter 키: 완료 화면이 떠 있으면 `GoHome`
- [ ] 확인: Play (튜토리얼 끝으로 순간이동) → 완료 화면 사진 → GoHome → L_Home 로그 / Retry → L_JellyRoom

### Task 7: 비교 그림 + 문서 + 커밋 안내
- [ ] 시안 · Play 사진 나란히 (`Docs/AI_Handoff/images/gamehud_compare_*.jpg`)
- [ ] HANDOFF 24장 · CLAUDE.md · README · PROJECT_MAP, `Docs/UI_Source/GameHUD/README.md`
- [ ] 사용자 커밋 명령 (파일 하나하나)
