# GameHUD — 게임 안 UI 새 시안 원본 (2026-11-30, HANDOFF.md 24장)

디자인 팀원 시안 (11/30) 으로 바꾼 게임 안 UI 의 원본 그림 · 배치표 · 도구.
언리얼 쪽은 `Docs/AI_Handoff/claude_tools/build_game_hud.py` 하나가 이 폴더를 읽어서 위젯을 고침.

## 폴더
| 폴더 · 파일 | 내용 |
|---|---|
| `DESIGN.md` | 설계 (사용자 승인 11/30). 설계와 다르게 한 곳은 HANDOFF.md 24-4 |
| `PLAN.md` | 작업 계획 (7단계) |
| `mockups/` | 받은 시안 `m05` 태엽 게이지 · `m06` 튜토리얼 시작 · `m07` 운동 패널 · `m08` 튜토리얼 완료 · `m09` 챕터 시작 · `m10` 달리는 중 HUD (1672×941, m05 만 912×124) + 대조용 지금 게임 캡처 `c01` ~ `c04` · `c11` |
| `source/T_UI_Oblique_Tile.png` | UI 팀 오블리크 카드 (게임 텍스처에서 내보낸 사본) — 오블리크 시범 그림의 원본 |
| `textures/` | 언리얼로 가져가는 그림 `T_GH_*.png` 37장 + `_meta.json` (어디서 잘랐는지 · 크기) + `_box9.json` (테두리 둥근 판 그림의 값) + `_sheet.png` (한눈에 보기) |
| `spec/spec_gamehud.json` | 화면 배치표 (`expanel` 운동 패널 · `card` 행동 카드 + 카메라 패널 · `tutstart` · `mainstart` · `tutclear`) |
| `preview/` | 배치표로 그린 미리 보기 (시안과 겹쳐 비교) |
| `tools/` | 아래 |
| 🆕 `source/team_icons/` | (12/07) 팀 운동 픽토그램 원본 5개 (`icon_cross_crunch` · `icon_oblique_left` · `icon_oblique_right` · `icon_side_lunge_left` · `icon_side_lunge_right`, 128 × 128) |
| 🆕 `fonts/` | (12/06 밤) 결과 표지판 글꼴 Do Hyeon + 라이선스 (SIL OFL 1.1) |

## 도구 (컨테이너 / PC 파이썬 3, Pillow · numpy · scipy · OpenCV)
| 도구 | 하는 일 |
|---|---|
| `tools/make_gamehud_tex.py` | `mockups/` 에서 아이콘 · 칸 · 열쇠 · 시범 그림을 잘라 내고, 장애물 아이콘 · 모서리 가리개 · 판 · 오블리크 시범 · 테두리 둥근 판 14장 (`BOX9` 표) 을 만듦 → `textures/`. `python3 tools/make_gamehud_tex.py` (이 폴더에서) |
| `tools/uiextract.py` | 시안에서 그림을 배경 없이 뽑는 함수 (홈 `Docs/UI_Source/Home/tools/uiextract.py` 사본) |
| `tools/spec_gamehud.py` | 시안에서 잰 자리 · 색 · 글자로 `spec/spec_gamehud.json` 을 만듦 |
| `tools/preview_gamehud.py` | 배치표를 그림으로 그려 `preview/` 에 (시안과 비교) |
| 🆕 `tools/make_hipcircle_icon.py` | (12/06, HANDOFF.md 36장) 허리 돌리기 그림을 Claude 가 그림: 손은 허리에 + 골반 둘레 주황 고리 화살표 → `textures/` `T_GH_Card_HipCircle` (카드) · `T_GH_Step_Warmup` (튜토리얼 시작 "준비운동", 52 × 48 그대로) + `_meta.json`. 그다음 `tools/make_warmup_panel_tex.py` 를 돌리면 노란 `T_GH_Icon_HipCircle` 도 새 그림으로. 가져오기 `P={'steps':['tex'],'only_tex':['T_GH_Card_HipCircle','T_GH_Step_Warmup','T_GH_Icon_HipCircle']}` |
| 🆕 `tools/make_oblique_sides.py` | ⚠️ (12/07) **다시 돌리지 말 것** — 오블리크 카드 · 시범의 쪽이 `make_team_move_icons.py` 로 바뀜 (HANDOFF.md 40-5). (12/06, HANDOFF.md 35장) 오블리크 카드 · 시범 그림의 왼쪽 / 오른쪽 판: `T_GH_Card_Oblique` · `T_GH_Demo_Oblique` 그대로 = `_R` (인형이 우리를 보고 화면 왼쪽 무릎 = 인형의 오른쪽 무릎), 좌우로 뒤집은 것 = `_L` (12/06 15:47 고침, HANDOFF.md 35-7) → `textures/` 4장. 가져오기 `P={'steps':['tex'],'only_tex':['T_GH_Card_Oblique_L','T_GH_Card_Oblique_R','T_GH_Demo_Oblique_L','T_GH_Demo_Oblique_R']}` |
| 🆕 `tools/make_team_move_icons.py` | (12/07, HANDOFF.md 40장) 팀 운동 픽토그램 (128 × 128 흰 그림, 원본 그대로 `source/team_icons/` 5개) 으로 만듦: 카드 `T_GH_Card_SideLunge` (← `icon_side_lunge_right`) · `T_GH_Card_CrossCrunch` (← `icon_cross_crunch`) · **`T_GH_Card_Oblique_L` · `_R` 다시** (← `icon_oblique_left` · `_right`, 쪽 = 파일 이름 = 그림의 든 무릎 쪽 = 거울 카메라의 내 모습, 사용자 12/07 결정) — 높이 102, 늘이지 않음; 튜토리얼 시범 `T_GH_Demo_Oblique_L` (= UI 팀 그림 그대로) · `_R` (거울); 훈련소 `Docs/UI_Source/Training/textures/` `T_UI_Ex_SideLunge` · `T_UI_Ex_CrossCrunch` · `T_UI_ExSq_SideLunge` · `T_UI_ExSq_CrossCrunch`; 미리 보기 `preview/team_move_icons.png`. `python tools/make_team_move_icons.py <프로젝트 폴더> [<팀 아이콘 폴더>]`. 가져오기 `claude_tools/build_boss_moves.py` `{'P': {'steps': ['tex']}}` |
| 🆕 `tools/make_result_signs.py` | (12/06 밤, HANDOFF.md 38장) 챌린지 결과 표지판을 Claude 가 그림 (사용자 예시 그림대로): 남색 판 + 이중 스텐실 테두리 + 스텐실 글씨 (글꼴 `fonts/DoHyeon-Regular.ttf`, SIL OFL `fonts/OFL_DoHyeon.txt`) + 칠 벗겨짐 + 8° 기울임 + 빛 · 그림자 → `textures/T_GH_Result_Success.png` · `T_GH_Result_Fail.png` (1300 × 900) + `preview/result_signs.png`. 가져오기 · 연결은 `claude_tools/build_result_ui.py` `P={'steps':['tex','wire','check']}` |

## 다시 만드는 순서
1. 그림을 바꿨으면 `python3 tools/make_gamehud_tex.py` (배치를 바꿨으면 `spec_gamehud.py` → `preview_gamehud.py` 로 확인)
2. 에디터 (Play 아닐 때) Output Log 에서
   `py P={'steps':['tex']}; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_game_hud.py',encoding='utf-8').read())`
   — 그림 몇 장만이면 `P={'steps':['tex'],'only_tex':['T_GH_Demo_Squat']}`
3. 바뀐 화면의 단계만 다시: `camview` · `expanel` · `subpanel` · `card` · `cardlogic` · `campanel` · `bosshud` · `gauge` · `tutstart` · `mainstart` · `tutclear` · `tutend` · `home` (다시 돌려도 두 번 안 생김)
4. 확인: Play 를 켜고 `py GHT='hud'; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_gamehud_test.py',encoding='utf-8').read())` (L_MainStage) / `GHT='clear'` (L_JellyRoom)

## 알아 둘 것
- 크기: 1920×1080 = 시안 px × 1.148 (1920 / 1672), 글자 = 시안 px × 1.148 × 0.75, 글꼴 `F_NotoSansKR` (홈과 같음)
- UE 5.8 은 둥근 판 (ROUNDED_BOX) 의 **테두리** 를 불투명도 0 에서도 그림 → 테두리가 있는 둥근 판은 모두 `T_GH_Box9_*` 그림 (BOX). 새 모양을 쓰려면 `make_gamehud_tex.py` 의 `BOX9` 표에 한 줄 (이름, 채움 색, 테두리 색, 두께, 반지름, 배율) 넣고 1 → 2 (`build_game_hud.py` 의 `rounded()` 가 같은 값이면 그림으로 바꿔 줌)
- 기기 사이로 옮기면 PNG 바이트가 달라질 수 있음 (다시 인코딩) → 그림은 픽셀로 비교
