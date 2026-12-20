# TutorialFlow UI 원본

튜토리얼 시작 화면·완료 배너 텍스처의 원본 PNG와, 이 PNG를 만든 HTML.

| PNG | 언리얼 에셋 |
|---|---|
| T_UI_Start_Panel.png | /Game/_Jelly/UI/Textures/TutorialFlow/T_UI_Start_Panel |
| T_UI_Start_Title.png | /Game/_Jelly/UI/Textures/TutorialFlow/T_UI_Start_Title |
| T_UI_Start_Button_Normal.png / Hovered / Pressed | /Game/_Jelly/UI/Textures/TutorialFlow/T_UI_Start_Button_* |
| T_UI_Tutorial_Clear.png | /Game/_Jelly/UI/Textures/TutorialFlow/T_UI_Tutorial_Clear |

다시 만들 때: `ui_assets.html` 을 Chromium(Playwright)으로 열어 요소별로 투명 배경 스크린샷
(`#panel`, `#title`, `#btn_normal`, `#btn_hovered`, `#btn_pressed`, `#clear`) → 투명 여백을 잘라냄
(버튼 3종은 같은 영역으로 잘라야 위치가 안 흔들림). 글꼴: Noto Sans CJK KR Black / Bold.
2026-11-13 Claude 제작 (UI 팀 스타일: 남색 금속 패널 + 주황 리벳, 크림 글자 + 주황 테두리).
