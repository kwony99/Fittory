# 스테이지 일시정지 설계 (2026-12-15 밤, HANDOFF 74)

사용자 (12/15 20:38): "스테이지 게임 중간에 게임 일시정지하는 버튼이 리모컨과 키보드에 없는것 같아. 에디터에서 esc는 게임을 끄는거여서
다른걸로 해줘도 좋아. 일시정지 시에 게임이 멈추고 계속 플레이하기랑 홈으로 돌아가기 기능도 넣자." → 20:44 설계 승인 "이대로 좋다. 이렇게 진행하자"

## 왜
전시에서 관람객이 힘들거나 설명이 필요할 때 운영자(또는 관람객)가 리모컨·키보드로 게임을 잠깐 세우고, 이어 하거나 홈으로 가기 위해.

## 목표 / 안 할 것
- 목표: 튜토리얼(L_JellyRoom) · 메인 달리기 · 보스전(L_MainStage)에서 BackSpace(= 리모컨 뒤로) 로 일시정지 창. 빌드 게임은 Esc 도.
- 목표: 멈추면 게임 전체 정지 (버니 · 장애물 · 드론 · 타이머 · 카드 시간 막대 · 게임 소리), 카메라 동작(OSC) · 건너뛰기 무시.
- 목표: 창 = 훈련소 일시정지(시안 n07) 모양, 버튼 "▶ 계속 플레이하기" (주황, 처음 골라짐) / "🏠 홈으로 돌아가기".
- 안 할 것: 훈련소(L_Home) 일시정지는 그대로. 에디터에서 Esc = Play 끄기도 그대로 (엔진 단축키).
- 실패로 보는 것: 멈춘 채 카드가 성공 처리 / 건너뛰기로 순간이동 / 오프닝 영상 · 타이틀에서 창이 열림 / 이어 한 뒤 입력 · 커서가 이상함.

## 방법 (고른 것)
| 방법 | 장단 | |
|---|---|---|
| A. 블루프린트만 (`BP_GameManager` 키 이벤트 + 새 위젯) | 에디터를 끄지 않음, 리모컨 관리자가 버튼 화면이 없을 때 BackSpace · (빌드) Esc 를 게임으로 넘기는 지금 동작을 그대로 씀 | **고름** |
| B. C++ 리모컨 관리자가 화면이 없을 때 `PauseKey` 를 부름 (`SkipKey` 처럼) | 같은 결과, 에디터를 끄고 `Build.bat` 다시 빌드 필요 | 안 고름 |

## 정한 것
- 키: `BP_GameManager` 키 이벤트 Backspace · Escape (둘 다 Execute when Paused) ▷ `PauseKey`
- `PauseKey`: 멈춰 있으면 `ResumeGame`. 아니면 GameOverShown 아님 + PlayerRef 있음 + (RunStarted 또는 BossActive 또는 PlayerRef.IsWarmingUp) 일 때만
  Set Game Paused (true) ▷ Create Widget `WBP_StagePause` ▷ `PauseWidget` ▷ Add to Viewport (ZOrder 100) ▷ 입력 Game and UI ▷ 커서 보임
- `ResumeGame`: 창 지우기 ▷ Set Game Paused (false) ▷ 입력 Game Only ▷ 커서 숨김
- `GoHomeFromPause`: Set Game Paused (false) ▷ Open Level `L_Home` (게임오버 "홈" 과 같은 곳)
- 멈춘 동안 무시: `OnOscMessageReceived_Event` · `SkipKey` 맨 앞에 Branch (Is Game Paused) — 개발 키 · F7 은 원래 Execute when Paused 가 꺼져 있어서 안 눌림
- 리모컨: `DefaultGame.ini` `+ScreenRules=WBP_StagePause|first=Btn_Resume|back=Btn_Resume` (뒤로 한 번 더 = 계속)
- 위젯: `/Game/_Jelly/UI/WBP_StagePause`, 사양 `Docs/UI_Source/StagePause/spec/spec_WBP_StagePause.json` (훈련소 `PausePopup` 원소를 그대로 + 글자 · 가운데 맞춤만 바꿈), `build_home_ui.py` 로 만듦

## 만드는 사람에게 맡긴 것
노드 배치, 테스트 순서, 로그 문구.
