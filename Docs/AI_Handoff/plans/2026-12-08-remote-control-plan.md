# 전시용 리모컨 조작 + 다음 관람객 되돌리기 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 관람객이 PC 리모컨 (키보드로 잡힘) 의 십자키 · OK · 뒤로만으로 모든 화면을 지나가고, 운영자가 F10 하나로 다음 관람객을 전시용 처음 상태 + 오프닝부터 시작시킨다.

**Architecture:** 플러그인 `JellyGymBridge` 에 GameInstanceSubsystem `UJellyRemoteSubsystem` 하나. Slate 입력 전처리기로 키를 게임보다 먼저 받아, 뷰포트의 맨 위 위젯 (보이는 버튼이 있는 것 중 ZOrder 최고) 의 버튼 위치로 이동을 고르고 (엔진 없는 순수 함수 `JellyRemoteNavCore`), OK 는 버튼 델리게이트를 마우스와 같은 순서로 부른다. 테두리 · 키 확인 · 알림은 위젯 하나 `WBP_RemoteOverlay` (ZOrder 1000). F10 은 C++ `JellyExhibitReset` 가 리플렉션으로 `SG_Training` 예시 기록을 쓰고 `L_JellyRoom` 을 연다.

**Tech Stack:** UE 5.8.4 C++ (Slate `IInputProcessor`, UMG, `UGameViewportSubsystem`), g++ (Claude 작업 공간에서 순수 함수 단위 테스트), 에디터 파이썬 (UMGToolSet · `bp_build_helpers.py`), Play 자동 테스트 (에디터 파이썬 + 서브시스템의 BlueprintCallable 함수).

**Spec:** `Docs/AI_Handoff/specs/2026-12-08-remote-control-design.md` (사용자 승인 12/08 15:41 "설계 승인")

## 12/14 갱신 (리모컨이 온 뒤, 이 계획대로 만들기 시작)
- 기준 HEAD `916c196` (점프 빼기), 설계 12장 (12/14 바뀐 것) 이 이 계획보다 우선
- **Task 2 (오버레이 위젯 에셋) 없앰** → Task 3 의 C++ `SJellyRemoteOverlay` 가 테두리 · 키 확인 판 · 알림 · 검정 덮기를 그림 (Ruling: 에셋 · 파이썬 UMG 단계가 없어져 틀릴 곳이 줄어듦 — 모양이 다르면 ini 값으로 맞춤)
- Task 3 에 더한 것: 조합 키 먹기 (`bEatModifierCombos`), Tab 먹기 (`IgnoreKeys`), 빌드 게임 Alt+F4 막기 (`bBlockWindowClose`, `UGameViewportClient::OnWindowCloseRequested`) + Ctrl+Shift+Q 끄기, `BlockScreens=WBP_Opening`, 설정 줄 구분자 `|` (`WBP_Title|first=StartButton|skip=ExitButton`), 시험용 `GetCandidatesText()`
- 설정표 더함: `WBP_Title` · `WBP_WakeGo` · `WBP_StageClear2 = Btn_Train`
- 파일: `Plugins/JellyGymBridge/Source/JellyGymBridge/{Public/JellyRemoteSubsystem.h, Private/JellyRemoteSubsystem.cpp, Private/JellyRemoteNavCore.h/.cpp, Private/JellyExhibitReset.h/.cpp}`, `JellyGymBridge.Build.cs` (+InputCore, ApplicationCore), `Config/DefaultGame.ini`, `claude_tools/remote_navcore_test.cpp` (g++ ALL OK), `claude_tools/pie_remote_test.py` (장면 smoke · screens · title · tutclear · main · clear · reset)
- 한글 글자는 소스에 `\uXXXX` 로 (`claude_tools/remote_escape_src.py`)

## Global Constraints
- 브랜치 `ue58`, 지금 HEAD `8afe702` (push 완료). 커밋 · push 는 사용자가 Git Bash, 메시지 한국어, `git add .` 금지 (CLAUDE.md "커밋하지 않는 파일")
- 에셋을 고치기 전: `IsPIERunning` false · `dirty_check.py` 0. C++ 빌드는 에디터를 끄고 사용자가 `"/c/Program Files/Epic Games/UE_5.8/Engine/Build/BatchFiles/Build.bat" Capstone1_ProjectEditor Win64 Development -Project="C:/UnrealProjects/Capstone1_Project/Capstone1_Project.uproject" -WaitMutex` → `Result: Succeeded` → 바탕화면 바로가기로 에디터 → Claude 앱 다시 켜기 (MCP 다시 연결)
- 맵 저장: L_MainStage · L_JellyRoom · L_Art 저장 안 함. 이번 작업은 맵을 안 고침
- 사용자 저장 (`Locker.sav` · `Training.sav` · `Settings.sav`) 은 Play 테스트 전후 `save_guard.py` backup / restore
- `PressKey` · `read_graph_dsl` 금지, 화면 사진은 에디터 창이 떠 있을 때만, 보낼 때 웹캠 칸 가림
- 값 (설계 7장): 테두리 바깥 여백 **6 px**, 골라진 버튼 Render Scale **× 1.04**, 테두리 이동 **0.08 초**, 오버레이 ZOrder **1000**, 이동 점수 `방향 거리 + 2 × 옆 거리`, 방향 키 반복 **0.15 초에 한 번까지**, 화면이 바뀐 뒤 OK 무시 **0.2 초**, 슬라이더 한 칸 = `StepSize` (0 이면 **0.05**), F10 어두워짐 **0.3 초**
- 키 (설계 7-1): 위 · 아래 · 왼 · 오 = `Up` · `Down` · `Left` · `Right` · `Gamepad_DPad_Up/Down/Left/Right` / OK = `Enter` · `Gamepad_FaceButton_Bottom` / 뒤로 = `BackSpace` · `Gamepad_FaceButton_Right` + 빌드 게임에서만 `Escape` / 운영자 = `F10` (다음 관람객) · `F9` (키 확인)
- 뒤로 버튼 기본 이름 순서: `Btn_Back` · `Btn_X` · `Btn_Close` · `Btn_Exit` · `Btn_Resume` · `Btn_Pause`
- 처음 버튼 (설계 7-5 표 그대로): TutorialStart `StartButton` / TutorialClear `HomeButton` / MainStageStart `StartButton` / GameOver · StageClear `RetryButton` / StageClear2 `Btn_Home` / Home `Btn_Continue` / ChapterSelect `Btn_Play` / Locker 입은 의상 카드 `Btn_Card{EquippedSkin}` (없으면 `Btn_Card0`) / Settings `BgmSlider` / TrainingSetup `Btn_StartTraining` / TrainingHUD `Btn_Pause` / TrainComplete `Btn_Home` / RecordPopup · RewardPopup `Btn_X`
- 전시용 처음 상태 (설계 7-4): `Locker` 슬롯 지움, `Training` 슬롯 = 어제 · 그제 2일 (날 번호 = BP `DayNumOf` 와 같은 식 `(Y − 2000) × 365 + (Y − 2001) / 4 + 그해 몇째 날`), `Settings` 슬롯 그대로, 그 뒤 `Open Level (L_JellyRoom)` 옵션 없음

- **설계와 다르게 정한 것 (계획 때)**: 설계 7-4 는 예시 기록을 BP 함수 라이브러리 `BFL_Exhibit` 에서 만들라고 했지만, **C++ `JellyExhibitReset` (리플렉션)** 으로 만든다. 이유: 어차피 C++ 를 한 번 빌드하고, 날 번호 식을 g++ 로 미리 시험할 수 있고, BP 로는 날짜 계산 · 배열 6개 · 저장 · 맵 열기를 노드 40개쯤 파이썬으로 이어야 해서 틀릴 곳이 더 많음. 저장 구조 (필드 이름) 에 묶이는 건 BP 든 C++ 든 같음 → 필드가 없으면 아무것도 안 바꾸고 로그를 남겨서 조용히 깨지지 않게 함. 사용자에게 계획을 보낼 때 알림
- 훈련 목록 (`Routine`) 은 저장에 없음 (`BP_HomeManager` 변수, `EnsureRoutine` 이 기본값으로 채움) → 설계 7-4 대로 지금 기본값 그대로 (짧게 바꾸지 않음)

## Review Focus
1. 등장 애니가 있는 화면 (`WBP_MainStageStart` · `WBP_TutorialClear` 가 미끄러져 들어옴) → 테두리가 버튼을 따라 움직이고 다 들어온 뒤 버튼에 딱 붙음 (Task 4 `slide_in`)
2. OK 가 맵을 바꿈 (게임오버 다시 하기 · 이어하기 · F10) → 크래시 없이 새 맵에서 오버레이가 다시 생기고 OK 한 번 = Open Level 한 번 (Task 4 `retry_once` · Task 5 `reset`)
3. 숨겨진 버튼 (운동 추가 목록이 닫혀 있을 때의 `Btn_Ex0~5`, 비어 있는 운동 줄, 일시정지 메뉴 밖의 `Btn_Resume`) → 절대 안 골라짐 (Task 4 `hidden_never`)
4. 팝업이 뜬 동안 뒤 화면 버튼이 안 골라지고, 닫히면 전에 고른 버튼으로 (Task 4 `popup`)
5. Claude 가 Play 중 Output Log 에 명령을 치면 (Enter) 게임 버튼이 눌리지 않음 = 에디터 보호 (Task 4 `editor_guard`)

---

### Task 1: 이동 · 날 번호 순수 함수 (`JellyRemoteNavCore`)

**Files:**
- Create: `Plugins/JellyGymBridge/Source/JellyGymBridge/Private/JellyRemoteNavCore.h`, `.../Private/JellyRemoteNavCore.cpp`
- Test: `Docs/AI_Handoff/claude_tools/remote_navcore_test.cpp` (Claude 작업 공간에서 `g++ -std=c++17 -DJELLY_NAV_STANDALONE`)

**Interfaces:**
- Produces (엔진 헤더 없이도 컴파일: `JELLY_NAV_STANDALONE` 이면 `<cstdint>` + `typedef int32_t int32;`, 아니면 `CoreTypes.h`):
  - `struct FJellyNavRect { float X, Y, W, H; };` (왼쪽 위 + 크기, 같은 좌표계)
  - `enum class EJellyNavDir : uint8 { Up, Down, Left, Right };`
  - `int32 JellyPickInDirection(const FJellyNavRect* Rects, int32 Count, int32 From, EJellyNavDir Dir, float SideWeight = 2.f)` — From 의 가운데에서 그 방향으로 가운데가 1 px 넘게 떨어진 것 중 `방향 거리 + SideWeight × 옆 거리` 최소, 같으면 작은 번호. 없으면 −1. From 이 범위 밖이면 −1
  - `int32 JellyPickTopLeft(const FJellyNavRect* Rects, int32 Count)` — 왼쪽 위 (0, 0) 에서 가운데까지 거리 최소, 없으면 −1
  - `int32 JellyDayNumber(int32 Year, int32 DayOfYear)` — `(Year − 2000) × 365 + (Year − 2001) / 4 + DayOfYear` (정수 나눗셈, BP `DayNumOf` 와 같음)

- [ ] **Step 1: 테스트** `remote_navcore_test.cpp` (assert, 실패하면 줄 번호 출력 후 1 반환):
  - `row_two`: [(0,0,100,50), (200,0,100,50)] → Right(0) = 1, Left(1) = 0, Right(1) = −1, Up(0) = −1
  - `locker_grid`: 3 × 2 카드 (x 0 · 220 · 440, y 0 · 300, 200 × 280) + 아래 넓은 버튼 (0, 650, 640, 80) → Right(0) = 1, Down(0) = 3, Down(4) = 6, Up(6) = 3 아님 → **가장 가까운 가운데** 카드 (x 가운데 320 → 4)
  - `prefer_straight`: From (0,0,100,100), 후보 A (150, 300, 100, 100) · B (0, 400, 100, 100) → Down = B (옆 거리 가중)
  - `tie_lower_index`: 같은 점수 두 개 → 작은 번호
  - `bad_from`: From = −1 또는 Count → −1
  - `top_left`: [(500,10,..), (10,400,..), (20,20,..)] → 2
  - `day_numbers`: `JellyDayNumber(2026, 328)` = 9824 (2026-11-24, HANDOFF 기록 값) · 2026-12-31 (365) = 9861 · 2027-01-01 (1) = 9862 · 2028-02-29 (60) 다음날 2028-03-01 (61) 이 1 큼
- [ ] **Step 2:** `g++ -std=c++17 -DJELLY_NAV_STANDALONE -I<Private> remote_navcore_test.cpp` → Expected: 컴파일 오류 (헤더 없음)
- [ ] **Step 3:** 헤더 · cpp 작성 (cpp 도 `JELLY_NAV_STANDALONE` 이면 엔진 include 없음. 테스트는 cpp 를 같이 컴파일)
- [ ] **Step 4:** 같은 명령으로 컴파일 + 실행 → Expected: `ALL OK` (7묶음)
- [ ] **Step 5:** 파일을 PC 에 올림 (아직 빌드 안 함 — Task 3 과 같이 한 번에)

### Task 2: 오버레이 위젯 `WBP_RemoteOverlay` (에디터 파이썬)

**Files:**
- Create: `Docs/AI_Handoff/claude_tools/build_remote_ui.py` (단계 `check` · `overlay`), 에셋 `/Game/_Jelly/UI/WBP_RemoteOverlay`

**Interfaces:**
- Produces (C++ 가 이름으로 찾음): 루트 Canvas Panel `Root` / `Frame` (Image, Canvas 슬롯 앵커 (0,0) · 정렬 (0,0), 처음 Collapsed, Hit Test Invisible) / `KeyLog` (Border, 앵커 오른쪽 위 (1,0), 위치 (−24, 24), 정렬 (1,0), 처음 Collapsed) 안에 `KeyLogText` (TextBlock) / `Toast` (TextBlock, 앵커 가운데, 처음 Collapsed, 글 "다음 관람객 준비 중…"). 위젯 전체 Hit Test Invisible
- `Frame` 브러시 = `WBP_Locker` 의 고른 카드 테두리 (`BunnyCardFrame`) 브러시 그대로 복사 (둥근 네모 선, 같은 주황 · 굵기 · 모서리). 그 위젯이 없거나 브러시가 둥근 선이 아니면 `check` 가 알리고 Rounded Box · 선 5 px · 모서리 18 · 색 = Locker 고른 띠 주황
- 글꼴 `F_NotoSansKR` (KeyLogText Medium 18 흰색, Toast Bold 40 흰색 + 그림자), KeyLog 판 검정 70 %

- [ ] **Step 1:** `check` 단계 먼저: 위젯 · 이름 6개 · 처음 보임 상태 · Frame 브러시 (Locker 와 같은지) 를 보고 표로 남김. 지금 돌리면 → Expected: `state old` (위젯 없음)
- [ ] **Step 2:** `overlay` 단계 작성 (`build_locker_shadow.py` · `build_opening.py` 의 UMG 만들기 방식: `UMG.call_method('GetWidgets')`, 슬롯 값은 `set_properties`), 저장
- [ ] **Step 3:** `overlay` → `check` → Expected: `state new`, 6개 다 있음, Frame 브러시 = Locker 테두리, `dirty_check` 0

### Task 3: C++ 리모컨 관리자 + 다음 관람객 (한 번 빌드)

**Files:**
- Create: `Plugins/JellyGymBridge/Source/JellyGymBridge/Public/JellyRemoteSubsystem.h`, `.../Private/JellyRemoteSubsystem.cpp` (입력 전처리기 `FJellyRemoteInput` 도 이 cpp 안에), `.../Private/JellyExhibitReset.h`, `.../Private/JellyExhibitReset.cpp`
- Modify: `Plugins/JellyGymBridge/Source/JellyGymBridge/JellyGymBridge.Build.cs` (Private 에 `InputCore` 추가), `Config/DefaultGame.ini` (새 칸)
- Test: `Docs/AI_Handoff/claude_tools/pie_remote_test.py` (단계 `smoke` 를 여기서, 나머지는 Task 4 · 5)

**Interfaces:**
- Consumes: Task 1 함수 3개, Task 2 위젯 이름
- Produces — `UCLASS(config=Game) UJellyRemoteSubsystem : UGameInstanceSubsystem`:
  - 설정 (`[/Script/JellyGymBridge.JellyRemoteSubsystem]`): `OverlayClass` (FSoftClassPath = `/Game/_Jelly/UI/WBP_RemoteOverlay.WBP_RemoteOverlay_C`), `UpKeys` · `DownKeys` · `LeftKeys` · `RightKeys` · `AcceptKeys` · `BackKeys` · `BackKeysGameOnly` (TArray<FName>, Global Constraints 키), `ResetKey` (`F10`), `KeyLogKey` (`F9`), `BackNames` (TArray<FString>, 기본 순서), `ScreenRules` (TArray<FString>, 한 줄 = `위젯이름;first=A,B;back=C,D;skip=E;nav=Btn:Up=Btn2,Btn3:Left=Btn4`, `first` 의 `%LockerSkin%` = `Locker` 저장의 `EquippedSkin`), `ExhibitLevel` (`/Game/_Jelly/Maps/L_JellyRoom`), `TrainingSaveClass` (`/Game/_Jelly/Home/Blueprints/SG_Training.SG_Training_C`), `bEnabled` (true)
  - BlueprintCallable (테스트용, 에디터 보호 안 거침): `bool RemoteMove(int32 Dir)` (0 위 · 1 아래 · 2 왼 · 3 오, 움직였으면 true) · `bool RemoteAccept()` · `bool RemoteBack()` · `void ExhibitReset()` · `void SetRemoteEnabled(bool)` · `void ToggleKeyLog()`
  - BlueprintPure: `FString GetTopScreenName()` (클래스 이름 `_C` 뺌, 없으면 빈 글) · `FString GetSelectedName()` · `bool GetSelectedRect(FVector2D& Pos, FVector2D& Size)` · `bool GetFrameRect(FVector2D& Pos, FVector2D& Size)` (뷰포트 좌표) · `int32 GetAcceptCount()` (OK 로 누른 횟수) · `FString GetLastLog()`
  - 로그 카테고리 `LogJellyRemote` (모든 동작 한 줄: `JellyRemote: move Right -> Btn_Settings` 등)
- Produces — `JellyExhibitReset.h`: `namespace JellyExhibit { bool WriteDemoTraining(UClass* SaveClass, const FDateTime& Now, FString& OutError); bool ResetForNextVisitor(UWorld* World, UClass* SaveClass, const FString& Level, FString& OutError); }`

- [ ] **Step 1: 실패 테스트** `pie_remote_test.py` 단계 `smoke` (L_Home Play): `unreal.SubsystemBlueprintLibrary.get_game_instance_subsystem(world, unreal.JellyRemoteSubsystem)` 가 있고 2 초 뒤 `get_top_screen_name()` = `WBP_Home`, `get_selected_name()` = `Btn_Continue`. 지금 돌리면 → Expected: FAIL `AttributeError: JellyRemoteSubsystem` (클래스 없음)
- [ ] **Step 2: 서브시스템 작성** — 설계 7-1 그대로, 정해 둔 구현:
  - `Initialize`: 설정 읽기, `ScreenRules` 풀기, 전처리기 등록 (`FSlateApplication::IsInitialized()` 일 때 `RegisterInputPreProcessor`), `FTSTicker` 매 프레임. `Deinitialize`: 해제
  - 맨 위 화면: `UWidgetBlueprintLibrary::GetAllWidgetsOfClass(World, Out, UUserWidget, true)` 중 오버레이 빼고, `WidgetTree->GetAllWidgets()` 의 `UButton` · `USlider` · `UCheckBox` 중 보이는 것 (자기 + 부모 줄 모두 Collapsed · Hidden 아님, `GetIsEnabled`, 그려진 크기 > 0, `skip` 아님) 이 하나 이상인 것, `UGameViewportSubsystem::Get(World)->GetWidgetSlot(W).ZOrder` 최고 (같으면 목록 뒤쪽)
  - 사각형: `GetCachedGeometry().GetRenderBoundingRect()` 두 모서리를 `USlateBlueprintLibrary::AbsoluteToViewport` → 뷰포트 좌표 (Render Scale 1.04 가 반영된 크기)
  - 처음 고르기 · 이동 · OK · 뒤로 · 슬라이더 · 체크박스 · 스크롤 · 커서 · 반복 · 뗌 먹기 · 0.2 초 = 설계 7-1 · 7-2, 이동은 `JellyPickInDirection` (`nav` 고정이 있으면 먼저, 그 이름이 안 보이면 다음 후보), 처음 버튼 없으면 `JellyPickTopLeft`
  - OK 버튼 = `OnPressed` → `OnReleased` → `OnClicked` Broadcast (위젯은 Weak 포인터로 붙들고 Broadcast 사이마다 살아 있는지 봄 — 맵이 바뀔 수 있음) + `FSlateApplication::Get().PlaySound(GetStyle().PressedSlateSound)`, 이동 때 `HoveredSlateSound`. 체크박스 = 반대로 + `OnCheckStateChanged` + 스타일 소리. 슬라이더 ← → = 값 ± 한 칸 (Min · Max 안) + `OnValueChanged` + `OnMouseCaptureEnd`
  - 에디터 보호 (키 경로만): 게임 뷰포트 위젯 (`GameViewportClient->GetGameViewportWidget()`) 이 사용자 포커스이거나 그 자손이 포커스일 때만. `BackKeysGameOnly` 는 `!GIsEditor` 일 때만
  - 오버레이: 매 프레임 살아 있고 뷰포트에 붙어 있는지 보고 없으면 만들어 `AddToViewport(1000)` (맵이 바뀌면 다시). Frame = 골라진 사각형 + 6 px, 0.08 초 따라감, 알파 0.85 ~ 1 사인 1.2 Hz. 맨 위 화면이 없으면 Collapsed
  - F9 → KeyLog 켜고 끔, 줄 5개 (`키이름 → 한 일`). F10 → Toast 보임 + `StartCameraFade(0, 1, 0.3, 검정, false, true)` → 0.35 초 뒤 (`FTSTicker` 한 번) `JellyExhibit::ResetForNextVisitor`
- [ ] **Step 3: `JellyExhibitReset.cpp`** — `DeleteGameInSlot("Locker", 0)` → `CreateSaveGameObject(SaveClass)` → 리플렉션 (`FArrayProperty` + `FScriptArrayHelper`, 안쪽이 `FNumericProperty` 면 정수 · 실수 둘 다, `FStrProperty`) 로 `Days` = [그제, 어제] · `SessDay` · `SessStart` · `SessEnd` · `SessSec` · `SessKcal` · `SessText` 2줄 → `SaveGameToSlot(.., "Training", 0)` → `OpenLevel`. 날 = `Now − 2일 · 1일` 의 `(GetYear, GetDayOfYear)` → `JellyDayNumber`. 값 (Claude 가 정함): 그제 1110 ~ 1124 분 · 840 초 · 32 kcal · "스쿼트 10회 · 사이드 런지 10회", 어제 1145 ~ 1157 분 · 720 초 · 28 kcal · "점프 스쿼트 10회 · 크로스 크런치 10회" (한글은 소스에 `\uXXXX` 로). 필드가 하나라도 없으면 아무것도 안 지우고 `OutError` + 로그 (저장을 반만 바꾸지 않음)
- [ ] **Step 4: `DefaultGame.ini`** — 새 칸 (키 · 이름 · 설정표 14줄 = Global Constraints 처음 버튼, TrainingHUD `back=Btn_Resume,Btn_Pause`, 나머지 back 기본). 기존 칸 그대로
- [ ] **Step 5: 빌드 (사용자)** — 에디터 `dirty_check` 0 확인 → 사용자: 에디터 끄기 → Build.bat → Expected: `Result: Succeeded`. 실패하면 오류 줄을 받아 고치고 다시 (Live Coding 잠금이면 PC 재시작) → 바로가기로 에디터 → Claude 앱 다시 켜기
- [ ] **Step 6:** `smoke` 다시 → Expected: PASS (`WBP_Home` / `Btn_Continue`, `LogJellyRemote` 에 `ready` 한 줄)

### Task 4: 화면별 Play 테스트 + 이동 고정 맞추기

**Files:**
- Modify: `Docs/AI_Handoff/claude_tools/pie_remote_test.py` (단계 더함), `Config/DefaultGame.ini` (`nav` 고정 · `skip` 만, 필요할 때)

**Interfaces:**
- Consumes: Task 3 BlueprintCallable 전부. 맵 바꾸기 · 저장 지키기는 `pie_locker_test.py` · `save_guard.py` 방식

- [ ] **Step 1: 테스트 단계 작성** (각 단계 `PASS` / `FAIL 이유` 를 `Saved/ClaudeSurvey/pie_remote.json` + 로그 `CLAUDE| RMT`):
  - `screens` (L_Home): 홈 → (리모컨 함수로) 라커룸 · 설정 · 챕터 선택 · 훈련소 설정 → 훈련 시작 → 일시정지 메뉴 → 완료 · 기록 팝업 · 보상 팝업. 화면마다 `top` = 기대 위젯, `selected` = 설정표 처음 버튼, 테두리 사각형이 선택 사각형 + 6 (±2 px), 네 방향 이동 결과 표를 남김
  - `hidden_never`: 화면마다 모든 방향으로 20번씩 이동하며 고른 이름이 늘 보이는 위젯 (`is_visible` 줄 확인) — 특히 운동 추가 목록이 닫힌 훈련소 설정에서 `Btn_Ex0~5` 안 나옴
  - `popup`: 훈련소 설정에서 `Btn_Calendar` OK → top `WBP_RecordPopup`, 이동 20번 동안 고른 이름이 모두 팝업 것 → `RemoteBack` → top `WBP_TrainingSetup`, selected `Btn_Calendar`
  - `slider`: 설정 `BgmSlider` 에서 오른쪽 → 값 + 0.05 (또는 StepSize), 왼쪽 → 되돌아옴, 저장된 설정은 save_guard 로 되돌림
  - `slide_in` (L_MainStage): 시작 화면이 뜨고 0.1 초 · 1.5 초에 테두리 사각형을 재서 1.5 초에는 `StartButton` + 6 (±2 px)
  - `run_ignored` (L_MainStage): 시작 OK → 달리는 중 `top` 빈 글, `RemoteAccept` · `RemoteMove` 가 false, 태엽 · 줄 그대로
  - `retry_once` (L_MainStage): `ShowGameOver` → selected `RetryButton` → `RemoteAccept` 한 번 → `GetAcceptCount` +1, 맵이 한 번만 다시 열림 (Play 시간이 한 번 0 으로), 새 맵에서 오버레이 다시 있음
  - `editor_guard`: 아무 화면에서 top · selected · accept count 를 적고 → Output Log 에 빈 py 명령 (`py pass`) 을 친 뒤 → 셋 다 그대로
  - `tutorial` (L_JellyRoom): 오프닝 중 top 빈 글 → `OpeningEnd` → `WBP_TutorialStart` / `StartButton` → `RemoteAccept` → 달리는 중 top 빈 글 → `BP_Player.TutorialEnd` → `WBP_TutorialClear` / `HomeButton` → `RemoteAccept` → 맵 `L_Home`
  - `clear` (L_MainStage): 시작 OK → `DebugJumpToBoss` → `DroneDefeated` 길 (`pie_boss_exit_test.py` 방식) → `WBP_StageClear2` / `Btn_Home` → `RemoteAccept` → 맵 `L_Home`
- [ ] **Step 2:** 돌림 → 처음엔 몇 화면이 FAIL 일 것 (특이한 배치 · 숨겨진 버튼). 이동 결과 표를 보고 `nav` 고정 · `skip` 을 ini 에 더함 (C++ 를 고쳐야 하면 Task 3 Step 5 빌드를 다시)
- [ ] **Step 3:** 전부 → Expected: 모든 단계 PASS, Play 끝난 뒤 `dirty_check` 0, 저장 되돌림 확인. 화면 사진 몇 장 (홈 · 훈련소 설정 · 기록 팝업 · 게임오버) 을 사용자에게

### Task 5: 다음 관람객 (F10) Play 테스트

**Files:**
- Modify: `Docs/AI_Handoff/claude_tools/pie_remote_test.py` (단계 `reset` · `reward`)

**Interfaces:**
- Consumes: `ExhibitReset`, `BP_HomeManager` 의 훈련 끝 길 (`pie_train_test.py` 의 완료 단계와 같은 방법)

- [ ] **Step 1: 테스트** `reset` (save_guard backup 뒤): L_Home 에서 라커룸 의상을 바꿔 저장 → `ExhibitReset` → 1 초 안에 Toast 보임 → 맵 = `L_JellyRoom` (오프닝) → `Locker.sav` 없음, `Training.sav` 를 열어 `Days` = [오늘 − 2, 오늘 − 1] (C++ 와 같은 식으로 파이썬이 따로 계산), 기록 2줄, `Settings.sav` 바이트가 전과 같음
- [ ] **Step 2:** `reward`: 이어서 L_Home 에서 훈련 하나를 끝냄 → `NewSkin` = 1 (요리사), 완료 화면 새 의상 띠 보임, 라커룸 `Btn_Card1` 잠금 풀림
- [ ] **Step 3:** 돌림 → Expected: 둘 다 PASS → save_guard restore → 사용자 저장 원래대로 (바이트 비교)

### Task 6: 사용자 확인 + 문서 + 커밋

**Files:**
- Modify: `CLAUDE.md` (절대 규칙에 F9 · F10, 3장 UI · 4장 빌드, 5장), `Docs/AI_Handoff/HANDOFF.md` (새 42장 + 맨 위 갱신 줄 + 커밋 표), `Docs/AI_Handoff/PROJECT_MAP.md`, `Docs/AI_Handoff/claude_tools/README.md` (`remote_survey.py` · `build_remote_ui.py` · `pie_remote_test.py` · `remote_navcore_test.cpp`)

- [ ] **Step 1: 사용자 확인 순서 보내기** (데스크탑 키보드로): ① L_Home Play → 방향키로 홈 버튼 돌기 · Enter · Backspace ② 훈련소 설정 → 달력 → Backspace ③ L_MainStage Play → Enter 로 시작 → 달리는 중 방향키가 아무것도 안 함 ④ F9 로 키 확인 판 ⑤ F10 → 오프닝부터 (그 뒤 사용자 저장은 save_guard 로 되돌림) ⑥ Play 중 Output Log 를 눌러 방향키 · Enter 를 쳐도 게임이 안 움직임
- [ ] **Step 2:** 문서 (설계 · 계획 · 테스트 결과 · 리모컨이 오면 할 일 = 설계 7-6)
- [ ] **Step 3: 커밋 안내** — 파일 하나하나 (`git status` 에 보여야 하는 것 · 안 되는 것), 메시지 예: `전시용 리모컨 조작 (방향키·확인·뒤로) 과 F10 다음 관람객 되돌리기` + `-` 목록 + Co-Authored-By · Claude-Session 줄

### Task 7: 리모컨이 온 뒤 (사용자 필요, 설계 7-6 — 이번 작업 끝 뒤 따로)
- [ ] 동글 꽂기 · 자이로 끄기 · 윈도우 전원 단추 "아무 것도 안 함" → Play → F9 → 버튼마다 키 이름 → OK · 뒤로가 기본 키와 다르면 `AcceptKeys` · `BackKeys` 에 더함 (ini 만, 빌드 없음) → 윈도우가 가져가는 버튼은 테이프 → 문서 · 커밋
