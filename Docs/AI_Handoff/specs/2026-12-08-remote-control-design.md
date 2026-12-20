# 전시용 리모컨 조작 + 다음 관람객 되돌리기 — 설계

- 날짜: 2026-12-08 새벽 (상의 02:51 ~ 03:21)
- 요청 (사용자 12/08 02:51): 과제전은 빌드한 게임을 성능 좋은 노트북에 넣고 HDMI 로 TV 에 연결해 큰 화면으로 함. 카메라 (뎁스 또는 일반) 는 TV 위. 체험자가 떨어져 서서 훈련소 버튼이나 게임이 끝났을 때 나오는 버튼을 누를 방법 → TV 리모컨처럼 "상하좌우로 버튼 사이를 옮기고 확인 버튼으로 누르는" 방식이 되는지
- 상의로 정한 것은 6장

## 1. 왜 / 무엇이 좋아지나
- 전시장: 작은 방, TV, TV 앞 탁자 위 노트북 (운영자 한 명이 늘 앉아 있음), TV 앞 빈 공간에 관람객이 섬
- 지금 홈 · 훈련소 · 라커룸 · 설정 · 팝업은 **마우스 클릭만** 됨. 몇 미터 떨어진 관람객은 누를 수 없음
- 성공 기준
  1. 관람객이 PC 리모컨 (2.4 GHz USB 수신기, 키보드로 잡힘) 의 십자키 · OK · 뒤로만으로 관람객 순서 (4장) 의 모든 화면을 지나갈 수 있음
  2. 지금 어느 버튼이 골라져 있는지 TV 에서 멀리서도 바로 보임 (주황 테두리)
  3. 운영자가 노트북의 키 하나로 다음 관람객을 오프닝부터 시작시킬 수 있고, 그때 앞사람의 의상 · 훈련 기록이 남지 않음
  4. 운동 (달리기 · 보스전) 중에는 리모컨이 잘못 눌려도 게임이 깨지지 않음

## 2. 목표 · 안 할 것 · 실패로 치는 것
- 목표
  1. 리모컨 관리자 (C++, 플러그인 `JellyGymBridge`): 십자키 = 버튼 사이 이동, OK = 누르기, 뒤로 = 화면의 뒤로 버튼, 주황 테두리 표시, 슬라이더 · 체크박스 · 스크롤 목록
  2. 운영자 키: **F10** = 다음 관람객 (전시용 처음 상태 + 오프닝부터), 키 확인 화면 (리모컨 버튼이 무슨 키로 들어오는지)
  3. 전시용 처음 상태 (예시 훈련 기록)
  4. 마우스는 지금처럼 계속 됨 (운영자용)
- 안 할 것
  - 몸 동작으로 버튼 누르기 (사용자 결정: 안 함)
  - TV 리모컨 그대로 쓰기 (HDMI-CEC — 노트북 그래픽이 거의 지원 안 함, USB-CEC 어댑터가 따로 필요해서 안 함)
  - CommonUI 로 UI 다시 만들기 (방법 B, 안 고름)
  - 화면 배치 · 그림 바꾸기 (테두리 표시 하나 외에는 위젯을 다시 만들지 않음)
  - 리모컨 홈 · 볼륨 · 음성 버튼 막기 (윈도우가 먼저 가져갈 수 있는 키라 게임에서 못 막음 → 리모컨이 오면 확인하고 필요하면 테이프)
- 실패로 치는 것
  - 리모컨으로 갈 수 없는 버튼이 관람객 순서 안에 있음 (마우스가 있어야만 넘어가는 화면)
  - 팝업이 떠 있는데 뒤 화면의 버튼이 골라짐 (마우스로는 못 누르는 버튼)
  - OK 한 번에 버튼이 두 번 눌리거나, OK 와 게임 매니저의 Enter 가 같이 돌아 다른 일이 일어남 (예: 게임오버에서 "다시 하기" 가 두 번)
  - 달리는 중 · 보스전 중에 리모컨 키가 게임 동작을 바꿈
  - 오프닝 건너뛰기 (Enter · 클릭) 가 안 됨
  - F10 뒤에 앞사람 의상 · 기록이 남거나, 설정 (소리) 이 지워짐
  - 에디터 Play 중 에디터 창 (Output Log 등) 에서 친 방향키 · Enter 가 게임 버튼을 누름 (Claude 테스트 방식이 Output Log 에 글자를 침)

## 3. 지금 구조 (조사한 것, `claude_tools/remote_survey.py` 12/08)
- 위젯 블루프린트 28개 (`/Game/_Jelly`) 중 버튼이 있는 화면 14개. 버튼은 모두 보통 UMG `Button` (배치표 → `build_home_ui.py` 등으로 만듦), 소리는 버튼 스타일 (`pressed_slate_sound` · `hovered_slate_sound`, HANDOFF 22-4)

| 화면 | 버튼 (보이는 것만 해당) | 그 밖 |
|---|---|---|
| `WBP_TutorialStart` | `StartButton` | |
| `WBP_TutorialClear` | `HomeButton` · `RetryButton` | |
| `WBP_MainStageStart` | `StartButton` · `HomeButton` | |
| `WBP_GameOver` (자식 `WBP_StageClear`) | `RetryButton` · `HomeButton` | |
| `WBP_StageClear2` | `Btn_Home` · `Btn_Retry` | |
| `WBP_Home` | `Btn_TopPlay` · `Btn_Locker` · `Btn_Settings` · `Btn_TabStory` · `Btn_TabTraining` · `Btn_TabBattle` (잠김) · `Btn_Continue` · `Btn_ChapterSelect` · `Btn_TrainPlay` | |
| `WBP_ChapterSelect` | `Btn_Back` · `Btn_CardL` · `Btn_CardR` · `Btn_Prev` · `Btn_Next` · `Btn_Play` | |
| `WBP_Locker` | `Btn_Exit` · `Btn_CharBunny` · `Btn_CharShadow` · `Btn_Card0~5` · `Btn_Equip` | 스크롤 `SkinScroll` |
| `WBP_Settings` | `Btn_Back` | 슬라이더 `BgmSlider` · `SfxSlider`, 체크박스 `SubToggle` |
| `WBP_TrainingSetup` | `Btn_Back` · `Btn_Ex0~5` (운동 추가 목록) · `Btn_Row0~5Up` · `Btn_Row0~5Remove` · `Btn_AddExercise` · `Btn_StartTraining` · `Btn_Gift` · `Btn_Calendar` | 스크롤 `ExScroll` · `RoutineScroll` |
| `WBP_TrainingHUD` | `Btn_Pause` · `Btn_Gift` · `Btn_Calendar` · `Btn_CamClose` · `Btn_CamOpen` · `Btn_Resume` · `Btn_Home` | |
| `WBP_TrainComplete` | `Btn_Home` | 스크롤 `RowScroll` |
| `WBP_RecordPopup` | `Btn_X` · `Btn_Prev` · `Btn_Next` · `Day0~41` (달력 칸) | 스크롤 `SessScroll` |
| `WBP_RewardPopup` | `Btn_X` | |

- 버튼이 없는 화면: `WBP_Opening` (오프닝), `WBP_Subtitle` (달리기 · 보스 HUD, 안에 카메라 · 태엽 · 운동 패널), 보스 체력 · 아이템, 카메라 칸 등 → **"보이는 버튼이 없는 화면 = 운동 중"** 으로 쓸 수 있음
- 키를 직접 받는 곳: `BP_GameManager` (Auto Receive Input) — Enter = 오프닝 건너뛰기 / 튜토리얼 · 메인 시작 화면 닫기 / 게임오버면 다시 하기 / 클리어 화면이면 홈으로, 왼쪽 클릭 = 오프닝 건너뛰기, 개발용 U · I · O · P · J · C · R · E · S · B. `BP_HomeManager` 개발용 K · L · D. 방향키 · F10 은 안 씀
- 화면 위 아래: 팝업 (기록 · 보상) 은 Add to Viewport ZOrder 10, 오프닝 100. 홈 화면 사이 이동은 새 화면 Add to Viewport → 지금 화면 Remove from Parent
- 저장: `Locker.sav` (`SG_Locker`, 입은 의상 · 열린 의상), `Training.sav` (`SG_Training`: `Days` 훈련한 날 번호 + 기록 배열 `SessDay` · `SessStart` · `SessEnd` · `SessSec` · `SessKcal` · `SessText`), `Settings.sav` (`SG_Settings`, 소리 · 자막). 의상 보상 = 훈련한 날 수 3 · 7 · 14 · 21 · 28 일에 요리사 · 세일러 · 탐험가 · 경찰 · 겨울 (`BP_HomeManager.UpdateRewards`, `RewardDays` · `RewardOrder`), `bUnlockAll` 기본 false
- 게임 첫 맵 (`GameDefaultMap`) = `L_JellyRoom` (오프닝 → 튜토리얼). 홈 (`L_Home`) 에서 튜토리얼 맵으로 가는 길은 없음 (12/08 게임오버 홈도 `L_Home`, HANDOFF 41-9)
- 플러그인 `Plugins/JellyGymBridge` (Runtime 모듈, 의존 UMG · Slate · SlateCore …), 같은 꼴의 예: `UJellyCameraFeedSubsystem` (GameInstanceSubsystem + `FTSTicker`). C++ 빌드는 에디터를 끄고 `Build.bat` (HANDOFF 10장 · 12장)
- 12/03 "멈춘 에디터의 Live Coding 잠금 → PC 재시작 전까지 C++ 빌드 금지" 기록 → 사용자: 그 뒤 PC 를 껐다 켠 적이 있는 것 같음 (12/08)

## 4. 관람객 순서 (사용자 결정 + Claude 가 채운 순서)
```
[운영자] 리모컨 시범 → 관람객에게 리모컨
오프닝 (건너뛰기 가능) → 튜토리얼 → 튜토리얼 완료 → 홈
홈 [이어하기] → 메인 스테이지 → 보스전 (꼭) → 클리어 (또는 게임오버) → 홈
홈 [훈련소] → 운동 고르기 · 추가 → 훈련 (짧게) → 훈련 완료 → 기록 · 보상 팝업
(라커룸 · 설정 구경) → [운영자] F10 → 다음 사람 (오프닝부터)
```
- 사용자: 이야기 한 판 코스 + 훈련소, "기능을 전부 보여 주는 느낌", 보스는 꼭, 훈련소는 기능을 설명할 정도
- Claude 가 정함: 이야기 다음에 훈련소 (보스전으로 분위기가 오른 뒤 운영자가 차분히 설명), 훈련은 짧게 → 이 순서의 화면이 3장 표의 거의 전부 = **모든 화면이 리모컨으로 돼야 함**

## 5. 고른 방법 (사용자 결정 03:21 "너의 추천 C로 가자")
| | A. 언리얼 기본 포커스 이동 | B. CommonUI 플러그인 | **C. 리모컨 관리자 하나 (C++)** ✅ |
|---|---|---|---|
| 하는 법 | 화면마다 블루프린트로 키보드 포커스를 주고, 버튼마다 포커스면 테두리 | 버튼을 전부 CommonButton 으로, 화면 흐름도 CommonUI 방식으로 | 키를 게임보다 먼저 받는 관리자가 맨 위 화면의 보이는 버튼 위치로 고르고 대신 누름 |
| 화면마다 할 일 | 많음 (14화면, 훈련소 설정만 버튼 23개) | 아주 많음 (UI 다시 만들기) | 거의 없음 (처음 고를 버튼 · 몇 곳의 이동 순서) |
| 위험 | 마우스로 빈 곳을 누르면 포커스가 빠져 리모컨이 멈춤, 게임 매니저 Enter 와 엉킴 (예전 클리어 화면 때 겪음) | 전시 전에 UI 를 다시 만드는 위험 | C++ 빌드 필요, 배치가 특이한 화면은 이동 순서를 따로 |
- C 를 고른 이유: 화면이 많고 전시까지 시간이 정해져 있음 → 한 군데만 만들고 모든 화면에 통하게. 키를 먼저 받으니 포커스가 빠질 일이 없고, 버튼의 On Clicked 를 C++ 에서 직접 불러 지금 블루프린트 연결을 안 고침. 앞으로 새 화면도 저절로 따라감

## 6. 사용자 결정 (12/08)
1. 02:51 게임오버 "홈" = `L_Home` (튜토리얼 맵은 한 번만) — ✅ 이미 함 (`8afe702`, HANDOFF 41-9)
2. 03:03 몸으로 누르기는 안 함. 화면 버튼은 **운영자가 리모컨으로 먼저 시범 → 관람객에게 리모컨을 주고 직접**
3. 03:03 방: 작은 방, TV, TV 앞에 노트북 놓을 탁자, TV 앞 빈 공간
4. 03:11 관람객 순서 = 이야기 한 판 + 훈련소 (4장)
5. 03:15 다음 관람객 = **노트북 키보드의 운영자 키** (운영자는 노트북 앞에 늘 앉아 있음)
6. 03:19 되돌린 처음 상태 = **전시용 예시 기록**, 골라진 표시 = **주황 테두리** (Claude 제안 승인)
7. 03:21 방법 **C**
- 리모컨: Claude 추천 = 2.4 GHz USB 수신기 에어마우스 리모컨 (흔한 모델 "G20S Pro"), 십자키 + OK + 뒤로, 마우스 (자이로) 끄는 버튼, 2개 (예비), 블루투스 겸용이면 수신기 (2.4G) 로 씀. 대안 = Xbox 무선 컨트롤러. **사용자가 아직 안 삼** → 오면 키 확인 화면으로 버튼별 키를 보고 설정 (7-6)

## 7. 설계 (정한 것)

### 7-1. 리모컨 관리자 (`UJellyRemoteSubsystem`, GameInstanceSubsystem, 플러그인 `JellyGymBridge`)
- Play (빌드에서는 게임 실행) 마다 하나. `Initialize` 에서 Slate 입력 전처리기 (`IInputProcessor`, `FSlateApplication::RegisterInputPreProcessor`) 를 등록해 **게임 · UI 보다 먼저** 키를 봄, `Deinitialize` 에서 해제. 매 프레임 (`FTSTicker`) 테두리 위치를 맞춤
- **에디터 보호**: 에디터 Play 중에는 키보드 포커스가 게임 화면 (Game Viewport) 안에 있을 때만 리모컨 키를 처리. 에디터 창 (Output Log, 디테일 패널 …) 에서 친 키는 그대로 흘려보냄. 빌드 게임에서는 늘 처리
- **맨 위 화면 고르기**: 뷰포트에 직접 붙은 위젯 (Top Level User Widget) 가운데 **보이는 버튼이 하나 이상 있는 것** 중 ZOrder 가 가장 높은 것 (같으면 나중에 붙은 것). 보이는 버튼 = 자기와 부모가 모두 보임 (Visible / SelfHitTestInvisible / HitTestInvisible 아닌 Collapsed · Hidden 아님), 켜져 있음 (Is Enabled), 그려진 크기 > 0. 스크롤 목록 안에서 화면 밖에 있는 버튼도 후보 (고르면 스크롤)
  - 맨 위 화면이 없음 (보이는 버튼이 하나도 없음) = **운동 중 / 오프닝** → 리모컨 키를 **그대로 흘려보냄** (오프닝 Enter 건너뛰기 · 개발 키는 지금처럼). 테두리 숨김
- **처음 고르기**: 맨 위 화면이 바뀌면 (새 화면이 뜨거나 팝업이 닫힘) → ① 그 위젯을 전에 연 적이 있고 (팝업 닫힘) 그때 고른 버튼이 아직 보이면 그 버튼 ② 아니면 설정표 (7-5) 의 처음 버튼 ③ 없으면 화면 왼쪽 위에서 가장 가까운 보이는 버튼
- **십자키 이동**: 지금 버튼 가운데에서 그 방향 반쪽 평면에 있는 보이는 버튼 중 `방향 거리 + 2 × 옆 거리` 가 가장 작은 것 (흔한 TV UI 방식, 빌더가 화면마다 확인 후 숫자 조정 가능). 없으면 그대로 (끝에서 멈춤, 넘어가지 않음). 설정표의 "이동 고정" (7-5) 이 있으면 그것 먼저. 옮길 때 그 버튼 스타일의 마우스 올림 소리 (`hovered_slate_sound`)
- **OK**: 골라진 것이
  - 버튼 → 마우스로 누를 때와 같은 순서로 `OnPressed` → `OnReleased` → `OnClicked` 를 부르고, 버튼 스타일의 누름 소리 (`pressed_slate_sound`). 블루프린트는 안 고침
  - 체크박스 → 켜기 / 끄기 바꾸고 `OnCheckStateChanged` (스타일 소리)
  - 슬라이더 → 아무 일 없음 (← → 로 조절)
- **← → 가 슬라이더 위면**: 값 ± `StepSize` (0 이면 0.05), `OnValueChanged` 를 부르고, 효과음 슬라이더면 손 뗄 때와 같은 `UI_Click` 이 나게 `OnMouseCaptureEnd` 도 부름 (설정 화면이 그 이벤트로 저장 · 소리를 하는지 빌더가 확인). ↑ ↓ 는 다른 버튼으로 이동
- **뒤로**: 맨 위 화면에서 설정표의 "뒤로 버튼" 이름 목록 (기본 `Btn_Back` · `Btn_X` · `Btn_Close` · `Btn_Exit` · `Btn_Resume` · `Btn_Pause` 순서) 중 처음 보이는 것을 OK 처럼 누름. 없으면 아무 일 없음 (홈 · 게임오버 · 클리어 · 시작 화면)
  - 훈련 중 화면: 일시정지 메뉴가 보이면 `Btn_Resume` (이어하기), 아니면 `Btn_Pause` (일시정지) — 위 순서로 저절로
- **키** (설정 가능, 리모컨이 오면 7-6 으로 맞춤): 위 · 아래 · 왼 · 오 = 방향키 + 게임패드 십자키 / OK = Enter · 숫자판 Enter · 게임패드 A (아래 버튼) / 뒤로 = Backspace · 게임패드 B (오른쪽 버튼) + **빌드 게임에서만** Esc (에디터에서 Esc 는 지금처럼 Play 끝내기). 맨 위 화면이 있을 때 이 키들은 **관리자가 먹음** (게임 매니저 Enter 가 같이 돌지 않음 — 그래서 시작 화면 · 게임오버 · 클리어의 처음 버튼은 지금 Enter 가 하던 일과 같게, 7-5)
- **누르고 있을 때 · 뗄 때**: 방향 키는 누르고 있으면 반복 (리모컨이 보내는 반복을 받되 0.15 초에 한 번까지). OK · 뒤로는 반복을 무시 (한 번 누름 = 한 번). 관리자가 먹은 키는 그 키의 뗌도 먹음 (게임 매니저의 Released 쪽이 따로 돌지 않게). 화면이 바뀐 직후 0.2 초는 OK 를 무시 (앞 화면에서 누른 OK 가 새 화면 버튼까지 누르지 않게)
- **마우스**: 그대로 됨. 리모컨 키를 누르면 마우스 커서를 숨기고 (관리자가 숨겼다고 기억), 마우스가 움직이면 관리자가 숨긴 경우에만 다시 보임 (게임이 일부러 숨긴 커서는 안 건드림). 테두리는 마우스와 상관없이 맨 위 화면이 있으면 늘 보임 (에어마우스 자이로가 켜져 있어도 깜빡이지 않게)
- **블루프린트에서 부를 것** (테스트 · 나중 쓰임): `RemoteMove(Dir)` · `RemoteAccept()` · `RemoteBack()` · `GetSelectedName()` · `GetTopScreenName()` · `ExhibitReset()` · `SetRemoteEnabled(bool)`. Claude 는 에디터 키 흉내 (`PressKey`) 를 못 쓰므로 Play 테스트는 이 함수들로 함 (8장)

### 7-2. 주황 테두리
- 테두리 위젯 하나 (`WBP_RemoteFocus`, `/Game/_Jelly/UI/`, 관리자가 만들어 뷰포트 ZOrder **1000** 에 붙임, 클릭을 안 받음 = Hit Test Invisible): 둥근 네모 **선만** (주황 = 라커룸 고른 카드 테두리 `BunnyCardFrame` · `ShadowCardFrame` 과 같은 색 · 굵기, 모서리는 버튼 크기에 맞게), 골라진 버튼 사각형 + 바깥 여백 6 px
- 골라진 버튼은 살짝 키움 (Render Transform Scale 1.04, 가운데 기준) → 다른 버튼으로 가면 원래대로. 버튼이 원래 Render Scale 을 쓰고 있으면 그 값에 곱하고 되돌릴 때 원래 값으로
- 옮길 때 0.08 초 정도 미끄러지듯, 가만히 있을 때 아주 약하게 밝기가 숨 쉬듯 (멀리서도 보이게, 정확한 값은 빌더)
- 버튼이 움직이면 (등장 애니, 스크롤) 매 프레임 따라감. 스크롤 목록 안 버튼을 고르면 그 목록을 그 버튼이 보이게 스크롤 (`ScrollWidgetIntoView`)

### 7-3. 운영자 키 (노트북 키보드)
- **F10 = 다음 관람객** (어느 화면 · 어느 맵에서나, 맨 위 화면 여부와 상관없이)
  1. 화면 가운데 작은 알림 "다음 관람객 준비 중…" + 검정으로 0.3 초 어두워짐
  2. 저장 되돌리기 (7-4) — 설정 (`Settings.sav`) 은 그대로
  3. `Open Level (L_JellyRoom)` (옵션 없음 = 오프닝부터). 웹캠 파이썬은 게임 인스턴스에 붙어 있어서 그대로 켜져 있음 (카메라 다시 켜기 없음)
- **F9 = 키 확인 화면 켜고 끄기**: 오른쪽 위 작은 판에 마지막으로 들어온 키 이름 5개 + 관리자가 한 일 ("위로 이동 → Btn_Continue", "흘려보냄 (운동 중)" …). 리모컨이 오면 버튼마다 눌러 보고 키를 맞추는 데 씀 (7-6). 기본은 꺼짐
- 두 키는 관람객 리모컨에서 안 나오는 키여야 함 → 7-6 에서 리모컨 키와 겹치지 않는지 확인

### 7-4. 전시용 처음 상태 (F10 이 만드는 저장)
- `Locker.sav` 지움 → 처음 상태 (기본 버니만 열림, 기본 입음)
- `Training.sav` 새로: **어제 · 그제 이틀** 훈련 기록 (날마다 1건, 그럴듯한 시각 · 시간 · kcal · "스쿼트 10회 · 사이드 런지 10회" 같은 글) → `Days` 2개
  - 그래서 관람객이 오늘 훈련을 끝내면 **3일째 = 요리사 의상 보상** 이 열리고 완료 화면에 "새 의상 획득!" 띠 → 라커룸에서 바로 입어 볼 수 있음 (보상 · 라커룸 기능을 관람객이 직접 봄)
  - 날 번호는 F10 을 누른 그 날 기준 (전시가 여러 날이어도 늘 어제 · 그제)
- 훈련 목록 (훈련소 설정의 운동 줄) 이 저장에 있으면 **전시용 짧은 기본값** (운동 2개, 각 5회 정도 — Claude 가 정함, 빌더가 저장 구조를 보고 넣음). 저장에 없으면 지금 기본값 그대로
- 맵을 떠날 때 저장하는 곳이 있으면 되돌린 저장을 덮어씀 → 조사: `BP_HomeManager` End Play 는 OSC 서버만 멈춤 (저장 없음, HANDOFF 6단계). 빌더가 `BP_GameManager` · `BP_Player` · `BP_Bunny` 도 End Play 저장이 없는지 확인
- 만드는 곳: 저장 구조 (`SG_Training` 배열들) 를 아는 블루프린트 쪽 — 새 함수 라이브러리 `BFL_Exhibit.ResetForNextVisitor` (또는 빌더가 고른 BP) 가 ① Locker 지움 ② SG_Training 만들어 채우고 저장 ③ Open Level. C++ 관리자는 F10 을 받으면 이 함수 하나만 부름 (설정에 클래스 · 함수 이름)
- `BP_HomeManager` 의 테스트 키 L (훈련 기록 처음으로) · D (테스트 날 더하기) 와 겹치지 않게 같은 날 번호 식 (`DayNumOf`) 을 씀

### 7-5. 화면별 설정표 (`Config/DefaultGame.ini` 의 관리자 칸, 빌드에 같이 들어감)
| 화면 | 처음 버튼 | 메모 |
|---|---|---|
| `WBP_TutorialStart` | `StartButton` | 지금 Enter 와 같음 |
| `WBP_TutorialClear` | `HomeButton` | 지금 Enter = 홈으로 |
| `WBP_MainStageStart` | `StartButton` | |
| `WBP_GameOver` · `WBP_StageClear` | `RetryButton` | 지금 Enter = 다시 하기 |
| `WBP_StageClear2` | `Btn_Home` | 지금 Enter = 홈으로 |
| `WBP_Home` | `Btn_Continue` | 관람객 순서의 다음 = 이어하기 |
| `WBP_ChapterSelect` | `Btn_Play` | |
| `WBP_Locker` | 지금 입은 의상 카드 (없으면 `Btn_Card0`) | |
| `WBP_Settings` | `BgmSlider` | |
| `WBP_TrainingSetup` | `Btn_StartTraining` | 운동 줄 · 추가 목록은 이동 고정이 필요할 수 있음 (빌더가 Play 로 확인) |
| `WBP_TrainingHUD` | `Btn_Pause` | 잘못 눌려도 일시정지라 안전 |
| `WBP_TrainComplete` | `Btn_Home` | |
| `WBP_RecordPopup` · `WBP_RewardPopup` | `Btn_X` | |
- 이름은 위젯 클래스 이름 (`_C` 없이). 줄마다: 처음 버튼, 뒤로 버튼 목록 (없으면 기본), 이동 고정 (`버튼:방향=버튼`, 예 `Btn_StartTraining:Up=Btn_AddExercise`), 건너뛸 버튼 (테두리를 줄 필요가 없는 것)
- 새 화면이 생겨도 설정이 없으면 7-1 ③ 으로 그대로 됨

### 7-6. 리모컨이 온 뒤 (사용자 + Claude)
1. 수신기를 노트북 (지금은 데스크탑) USB 에 꽂고 리모컨 마우스 (자이로) 모드를 끔
2. Play → F9 → 리모컨 버튼을 하나씩 (위 · 아래 · 왼 · 오 · OK · 뒤로 · 홈 · 메뉴 · 볼륨 · 음성) 눌러 키 이름을 봄
3. OK · 뒤로가 7-1 기본 키와 다르면 설정 (`DefaultGame.ini`) 에 그 키를 더함. 윈도우가 먼저 가져가는 버튼 (브라우저가 켜짐 · 노트북 소리 바뀜) 은 테이프
4. F9 · F10 이 리모컨에서 안 나오는지 확인

## 8. 확인 방법
- 빌드: `Build.bat` `Result: Succeeded` (에디터 끈 상태, 사용자 Git Bash). 실패가 Live Coding 잠금이면 PC 재시작
- Play 자동 테스트 (새 `claude_tools/pie_remote_test.py`, 관리자의 블루프린트 함수로, 사용자 저장은 `save_guard` 로 백업 → 되돌림)
  1. 화면마다 (3장 표 14개): 맨 위 화면 이름 · 처음 버튼 · 테두리가 그 버튼 사각형을 덮는지 (위치 오차 2 px 안) · 네 방향 이동 결과 표 · 뒤로 결과
  2. 관람객 순서 끝까지 (4장): 오프닝 (리모컨 키를 흘려보냄 → `OpeningEnd` 는 Enter 로 확인) → 튜토리얼 시작 OK → (운동은 가짜 OSC) → 완료 OK = 홈 → 이어하기 OK → 메인 (가짜 OSC · 보스 순간이동) → 클리어 OK = 홈 → 훈련소 탭 → 훈련 시작 → 완료 → 기록 · 보상 팝업 열고 뒤로 → 라커룸 → 설정 (슬라이더 ← → 로 값이 0.05 씩)
  3. 팝업이 떠 있을 때 뒤 화면 버튼이 안 골라짐, 팝업 닫으면 전에 고른 버튼으로 돌아감
  4. 달리는 중 · 보스전 중 `RemoteAccept` · 이동이 아무것도 안 바꿈 (맨 위 화면 없음)
  5. 게임오버에서 OK 한 번 = `Retry` 한 번 (Open Level 한 번)
  6. `ExhibitReset` → `L_JellyRoom` 오프닝, `Locker.sav` 처음 상태, `Training.sav` = 어제 · 그제 2일, `Settings.sav` 그대로 → 훈련 한 번 끝내면 `NewSkin` = 요리사
- 사용자 확인 (진짜 키): 데스크탑 키보드 방향키 · Enter · Backspace · F9 · F10 으로 같은 순서, 리모컨이 오면 7-6, 전시 노트북에서 빌드 게임으로 한 번 (Esc = 뒤로 포함)

## 9. 빌더에게 맡기는 것 (Claude 가 정한 것 포함)
- 5.8 API 이름 확인: 맨 위 위젯 목록 (`UWidgetBlueprintLibrary::GetAllWidgetsOfClass` TopLevelOnly), ZOrder (`UGameViewportSubsystem::GetWidgetSlot`), 게임 화면 포커스 확인, 절대 좌표 → 뷰포트 좌표
- 이동 점수식 숫자, 테두리 미끄러짐 · 숨쉬기 값, 여백 6 px, 키움 1.04
- `WBP_RemoteFocus` 를 C++ 로 그릴지 위젯 블루프린트로 만들지 (Claude 생각: 라커룸 테두리와 똑같이 보이게 위젯 블루프린트)
- 슬라이더 저장 · 소리가 `OnMouseCaptureEnd` 에 달려 있는지 보고 부를 이벤트 고르기
- 예시 기록의 시각 · 글 · kcal 값, 전시용 훈련 목록 (저장 구조에 따라)
- `BFL_Exhibit` 이름 · 위치
- 훈련소 설정 · 달력 · 라커룸 카드처럼 배치가 특이한 곳의 이동 고정
- 홈의 잠긴 탭 (`Btn_TabBattle`) · 잠긴 캐릭터 칸 · 잠긴 챕터: 골라지고 OK 는 지금 마우스처럼 아무 일 없음 (사용자 승인한 표, 운영자가 "곧 열려요" 설명)

## 10. 작업 순서 (계획에서 자세히)
1. 시작 전 사용자 커밋 (지금 깨끗하면 생략)
2. C++ 관리자 + 키 확인 화면 → 에디터 끄고 빌드 (사용자) → 에디터 켜기
3. 테두리 위젯 + 설정표
4. 슬라이더 · 체크박스 · 스크롤 · 뒤로
5. F10 + `BFL_Exhibit` (전시용 처음 상태)
6. Play 자동 테스트 (8장) → 고칠 것
7. 사용자 확인 (키보드) → 문서 · 커밋
8. 리모컨이 오면 7-6

## 11. 이번 설계 밖 (따로 정할 것, 상의 중 나온 것)
- **보스를 꼭 보여 주기**: 지금은 달리는 중 태엽이 0 이 되면 게임오버 → 다시 하기 = 메인 처음부터 ("보스부터 다시" 는 아직, HANDOFF 14-13 · 14-25). 관람객이 보스 전에 끝나면 보스를 못 봄. 지금도 `BP_GameManager` 의 개발 키 **B** (달리는 중 보스 공터로 순간이동) 가 있음 — 빌드 게임에서도 되는지, 전시에서 운영자 키로 쓸지, 게임오버를 "보스부터 다시" 로 할지는 따로 정함
- **방 배치** (03:03 상의에서 Claude 가 짚은 것): 탁자를 카메라와 관람객 사이에 두지 않기 (다리 · 발목이 가려지면 스쿼트 · 런지 판정이 나빠짐), 관람객 서는 자리 (전신이 보이는 거리 + 사이드 런지 폭, 바닥 발 스티커), 리모컨 내려놓을 자리, TV 위 카메라에서 노트북까지 USB 선 길이. 거리는 전시용 카메라가 정해지면 그 카메라로 잼
- **뎁스 카메라**: 지금 인식은 컬러 영상 (MediaPipe) 만 씀. 뎁스 카메라도 보통 웹캠으로 잡히면 그대로 되지만 깊이는 안 씀

## 12. 12/14 바뀐 것 (리모컨이 온 뒤 — 사용자 결정 + 빌더 판단)
- 리모컨 키 기록 (12/14 02:10, 키 확인 페이지 "리모컨 키 확인"): 십자키 = 방향키, OK = Enter, 뒤로 후보 = Backspace · Escape, Tab, 마우스 클릭 · 휠 (자이로), 볼륨 · 음소거 · 미디어 키, 단축키 버튼 = `Ctrl+Alt+a~d` · `1~4` · `F1~F4` 를 한꺼번에, `Ctrl+Shift+B` · `Ctrl+Shift+F`, 메일 · 브라우저 홈 (윈도우가 앱을 띄움), **Alt+F4**, 빨간 전원 버튼 = PC 가 바로 꺼짐 (02:19, 잃은 것 없음 확인)
- 사용자 결정
  1. 02:35 윈도우 전원 단추 = "아무 것도 안 함" (사용자가 설정함)
  2. 02:35 관람객은 리모컨 **버튼만** 씀 (자이로 마우스 안 씀)
  3. 02:40 타이틀 "나가기" (`WBP_Title.ExitButton`) 는 리모컨으로 안 골라짐 (운영자는 마우스로)
  4. 02:40 빌드 게임에서 Alt+F4 (창 닫기) 막기, 운영자가 끌 때 = 노트북 **Ctrl+Shift+Q** (리모컨이 안 보내는 키)
- 더한 것 (Claude)
  - Ctrl / Alt + 글자 · 숫자 · F1~F8 은 화면과 상관없이 늘 먹음 → 단축키 버튼이 개발 키 (A · B · C · D · F, 홈 D) 를 누르지 않음. `Ctrl+Space` 스킵은 그대로 감
  - Tab 은 버튼 화면이 있을 때 먹음 (UMG 키보드 포커스가 옮겨지면 Enter 가 버튼을 따로 누를 수 있음)
  - 새 화면 (12/08 뒤에 생김): `WBP_Title` (처음 `StartButton`), `WBP_WakeGo` (`GoButton` = 같이 가자), `WBP_StageClear2` 는 버튼 3개라 처음 = `Btn_Train` (지금 Enter = 훈련소로, `GoTraining`)
  - 오프닝 `WBP_Opening` 이 떠 있으면 그 아래 화면이 있어도 리모컨은 흘려보냄 (`BlockScreens`)
  - 마우스로 못 누르는 버튼은 안 고름: 버튼이 Visible 이 아님, 부모 · 화면이 HitTestInvisible · Collapsed · Hidden · 꺼짐, 투명도 합이 5 % 미만
- 빌더 판단 (7-2 · 9장에서 맡긴 것)
  - 테두리 · 키 확인 판 · "다음 관람객 준비 중…" 을 위젯 블루프린트 대신 **C++ Slate 위젯 하나** (`SJellyRemoteOverlay`, 뷰포트 ZOrder 1000, 클릭 안 받음) 로 그림 → 에셋 없음, 파이썬으로 UMG 를 만드는 단계가 빠짐. 색 · 굵기 · 모서리는 라커룸 `BunnyCardFrame` 값 그대로 (주황 0.930 · 0.352 · 0.013, 선 4 px, 모서리 14), ini 로 바꿀 수 있음
  - F10 의 어두워짐도 같은 위젯이 검정으로 덮음 (카메라 페이드는 UI 위를 못 덮음)
  - 화면의 ZOrder 는 `UGameViewportSubsystem::GetWidgetSlot` 을 리플렉션으로 부름, 화면 목록은 `TObjectIterator<UUserWidget>` + `IsInViewport` (다른 모듈 함수 링크 문제를 피함)
- 그 뒤 바뀐 것 (12/14 03:50 ~ 04:13, 사용자 확인 뒤)
  - 03:50 골라진 버튼 위에 흰색이 깜빡임 → 테두리만 (Slate `MakeBox` 에 넘긴 색이 채우기 색이었음, HANDOFF.md 64-4)
  - 03:50 리모컨 스킵 = 단축키 버튼 하나: **Ctrl+Alt+A** (A 버튼은 Ctrl+Alt+1 · F1 도 같이 보내지만 A 만 스킵) → 레벨 매니저의 `SkipKey` (= Ctrl+Space)
  - 04:13 뒤로 버튼 = BackSpace (사용자 확인), 타이틀 "종료하기" 다시 고를 수 있게 (위 3번을 바꿈), 타이틀 테두리는 버튼 그림의 투명한 가장자리만큼 줄임 (`inset`)
  - 그 밖에 시험으로 찾아 고친 것: 좌우는 같은 줄만, 슬라이더 한 칸 0.05, 일시정지 메뉴가 뜨면 그 버튼만 (`modal`), 기억한 버튼은 같은 맵 안에서만, F10 검은 화면은 새 맵이 뜨면 끝

