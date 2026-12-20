# 홈 화면 UI 원본 (`Docs/UI_Source/Home`)

> 2026-11-20 Claude가 만듦 (자세한 기록은 `Docs/AI_Handoff/HANDOFF.md` 15장).
> 사용자가 보낸 홈 화면 시안 6장에서 UI 그림을 직접 잘라 내고, 판·버튼·글자는 시안 위치 그대로 UMG로 다시 만들었어.
> 언리얼 쪽: `/Game/_Jelly/Home/UI/` (위젯 5개, 텍스처 47개, 글꼴), 맵 `/Game/_Jelly/Maps/L_Home`

## 폴더

| 폴더 | 내용 | 언리얼 |
|---|---|---|
| `mockups/` | 받은 시안 6장: `m1_home` 홈, `m2_training` 훈련소 설정, `m3_hud` 훈련 중, `m4_reward` 훈련 보상 팝업, `m5_record` 훈련 기록 팝업, `m6_bg` 배경만 (1672×941, m4·m5는 1671·1670 폭) | — |
| `textures/` | UI 그림 47장 `T_UI_*.png` (46장은 시안에서 잘라 냄, `T_UI_Orange9` 는 주황 버튼 9-slice 판을 만든 것) + `_meta.json` (그림마다 어느 시안의 어느 칸에서 잘랐는지) | `/Game/_Jelly/Home/UI/Textures/` |
| `spec/` | 화면 5개 배치표 `spec_WBP_*.json` (시안 좌표 1672×941. 요소마다 종류·위치·색·글자·그림·앵커) | `claude_tools/build_home_ui.py` 가 읽음 |
| `fonts/` | Noto Sans KR 서브셋 3굵기 (`Medium` · `Bold` · `Black`, 한글 음절·자모·라틴·몇몇 기호) + `OFL.txt` (SIL Open Font License 1.1) | `/Game/_Jelly/Home/UI/Fonts/` |
| `level/` | 맵 그림 `T_Home_FloorMark.png` (바닥 노란 두 줄 링 + 왕관), `T_Home_SkyScreen.png` (창밖 밤하늘·달, 화면 좌표 1920×1080) | `/Game/_Jelly/Home/Textures/` |
| `tools/` | 위 파일을 만든 파이썬 도구 (Claude 작업 환경에서 돌린 그대로 — 맨 위 경로를 바꿔야 돎, 아래 "도구 다시 돌리기") | — |

## 어떻게 만들었나
1. **시안 재기**: 판·버튼 테두리, 둥근 모서리 반지름, 색(가운데 픽셀 평균), 글자 크기를 시안 픽셀로 잼 (`tools/edges.py` · `boxcheck.py` 로 확대해서 확인)
2. **그림 자르기** `tools/uiextract.py` + `tools/extract_spec.json` (46개)
   - `flood` (기본): 그림 테두리에서 이어진 배경(배경을 평면으로 맞춘 색과 가까운 픽셀)을 지움. 가장자리는 반투명으로 남기고 배경색을 빼서 테두리 번짐을 없앰. `lo` / `hi` = 색 거리 문턱
   - `mono`: 흰 아이콘 → 흰색 + 알파만 (UMG에서 색을 입힐 수 있게)
   - `rect`: 사진처럼 네모 그대로 (챕터 그림, 의상 카드 — 둥근 모서리 `rr`)
   - 그림마다 규칙: 버니 초상화 `bgpred: 'navy'`, 고리 `'notgold'` (금색만 남김), 작은 조각 지우기 `min_comp`, 가장 큰 덩어리만 `keep_largest`, 이웃 칸 테두리가 잘려 들어오면 `clear` (출력 픽셀 네모를 투명하게 — `T_UI_Stamp_On` 오른쪽 4픽셀, 11/20)
   - 크기는 1920×1080 기준으로 키움 (× 1920/1672 = 1.148)
3. **글자 재기** `tools/textmeasure.py` → `tools/text_sizes.json`: 시안 글자의 잉크 상자를 재서 Noto Sans KR 크기(px)와 자리를 찾음
4. **배치표** `tools/spec_home.py` · `spec_training.py` · `spec_hud.py` · `spec_popups.py` (공통 모양 `uispec.py`) → `x/spec_WBP_*.json` → `tools/add_tex_px.py` 로 그림 크기를 넣어 `spec/`
   - 🆕 (11/24) `uispec.py` 요소: `nine()` (버튼 아닌 주황 9조각, 18-3), `scroll()` (ScrollBox: 막대 트랙 · 손잡이 색 · 둥글기 · 여백, 아이들은 스크롤 안 한 자리의 시안 좌표, 미리 보기에서 `offset` 만큼 밀어 보기 — 새 라커룸 `Docs/UI_Source/Locker/tools/spec_locker2.py`, HANDOFF.md 18-4)
   - 🆕 (11/24 4단계) `scroll()` 에 `always` (False = 내용이 넘칠 때만 막대, 미리 보기도 그렇게) · `size_var` (SizeBox `<이름>_Size` 를 변수로 — 그래프가 목록 높이를 바꿀 때), `btn()` 의 'box' 버튼에 `hfill` · `houtline` · `how` · `pfill` (마우스 올림 · 누름 모습, 미리 보기는 `preview_hover` 를 켠 버튼을 올린 모습으로) — 훈련소 설정 `Docs/UI_Source/Training/tools/spec_training2.py`, HANDOFF.md 18-5
   - 판·버튼 = 둥근 네모 브러시 (RoundedBox: 채움색 + 테두리색·두께 + 모서리 반지름), 주황 버튼 = `T_UI_Orange9` 9-slice (Box, 여백 0.25), 글자 = TextBlock. 그림으로 굽지 않아서 해상도가 바뀌어도 선명하고 글자를 나중에 바꿀 수 있음
   - 글자 크기: UMG 글꼴 크기 = 시안 px × 1.148 × 0.75 (UMG 글꼴 크기는 포인트 단위)
   - 색: 시안 sRGB → LinearColor로 바꿔 넣음
   - 앵커: 화면 비율이 달라도 시안처럼 붙게 — 위 막대 = 가로로 늘어남, 오른쪽 판 = 오른쪽 가운데, 왼쪽 판 = 왼쪽 가운데, 아래 안내 = 오른쪽 아래, 팝업 = 가운데, 팝업 뒤 `Dim` = 화면 전체 (BackgroundBlur 6 + 어둠 0.35)
5. **미리 보기**: `uispec.py` 의 `render` · `compare` 로 배치표를 그림으로 그려 시안과 겹쳐 보고 맞을 때까지 고침 → 언리얼에 넣은 뒤 Play 사진으로 다시 비교 (`Docs/AI_Handoff/images/home_screens_compare.jpg`)
6. **글꼴** `tools/make_fonts.py`: Noto Sans CJK KR (Medium · Bold · Black)에서 한글 음절(가~힣)·자모·라틴·몇몇 기호만 남긴 OTF (굵기마다 약 1.4 MB)
7. **맵 그림**: `tools/make_home_tex.py` (바닥 링·왕관), `tools/make_sky_screen.py` (화면 좌표 밤하늘, 달은 시안 자리 (225, 245))

## 언리얼에 넣는 순서 (에디터 파이썬, Play 중 아닐 때 — 치는 법은 `Docs/AI_Handoff/claude_tools/README.md`)
1. `claude_tools/import_home_ui_assets.py` — `textures/` → UI 텍스처 47개 (UserInterface2D · NoMipmaps · UI 그룹), `fonts/` → `FF_NotoSansKR_*` + 합성 글꼴 `F_NotoSansKR`
2. `claude_tools/build_home_ui.py` — `spec/` → 위젯 5개. `P={'only':['WBP_Home'], 'fresh':False}` (fresh=True는 위젯 BP를 지우고 새로 만들어서 **버튼 그래프도 사라짐** — 처음 만들 때만)
3. `claude_tools/build_home_logic.py` — GM_Home · BP_HomeManager · 버튼 OnClicked 그래프
4. `claude_tools/build_home_level.py` — L_Home 맵 (`level/` 그림은 에셋이 없을 때만 가져옴)

## 하나만 고칠 때
- **글자·위치·색**: `tools/spec_*.py` 고치기 → 배치표 다시 만들기 (아래) → `build_home_ui.py` (`fresh` False = 버튼 그래프는 그대로, 위젯 속성만 다시 넣음. 위젯 이름은 바꾸지 말 것)
  - UMG 디자이너에서 손으로 고쳐도 되지만, 다음에 `build_home_ui.py` 를 돌리면 배치표 값으로 돌아감 → 둘 다 고칠 것
- **그림 하나**: `textures/` 의 PNG를 바꾸고 `py P={'only_tex':['T_UI_Stamp_On'],'do_font':False}; exec(open(r'…/claude_tools/import_home_ui_assets.py',encoding='utf-8').read())`
- **글자가 네모로 나옴**: 서브셋에 없는 글자. `tools/make_fonts.py` 의 `cps` 에 넣고 OTF를 다시 만든 뒤 `import_home_ui_assets.py` (`do_tex` False)

## 도구 다시 돌리기 (선택)
- 필요한 것: Python 3 + Pillow, numpy, scipy, fontTools. 글자 재기·미리 보기는 Noto Sans CJK `.ttc` 를 씀 (`uispec.py` · `textmeasure.py` · `boxcheck.py` 맨 위 경로). `make_*.py` 의 `OUT` 경로도 바꿀 것
- 작업 폴더 하나에 `tools/*.py` 와 `mockups/*.png` 를 복사, `x/` 를 만들고 `tools/extract_spec.json` · `tools/text_sizes.json` 을 `x/` 로
- `python uiextract.py x/extract_spec.json` (→ `x/out/` 그림 46장 + `_meta.json`) → `python make_proc_tex.py` (→ `x/out/T_UI_Orange9.png`) → `python spec_home.py` · `spec_training.py` · `spec_hud.py` · `spec_popups.py` (→ `x/spec_WBP_*.json`) → `python add_tex_px.py x/ spec/`
- 11/20 확인: `uiextract.py` 를 다시 돌린 그림 46장과 `add_tex_px.py` 로 만든 배치표 5개가 이 폴더의 `textures/` · `spec/` 과 같음

## 한계 (HANDOFF.md 15-8)
- 값(코인, 운동 목록, 횟수, 달력 …)은 시안 글자 그대로. 글자 위젯은 변수라 나중에 데이터와 이으면 됨
- 배틀 · 라커룸 · 설정 · 챕터 선택 · 운동 추가·빼기 · 캐릭터 고르기 · 달 넘기기 버튼은 모양만
- 마우스로만 누름 (아래 안내의 십자키 · OK · 뒤로 키는 안 만듦)

## 🆕 새 시안 (11/24 ~, HANDOFF.md 18장)
- 시안 12장 `mockups_v2/` (`n01` ~ `n12`, 1672×941). 예전 시안 `mockups/` 와 배치표 `spec/` 은 그대로 둠 (아직 새 시안으로 안 바꾼 화면: 훈련소 설정 · 훈련 중 · 보상 · 기록)
- `textures_v2/` 새 그림 + `_meta2.json` (어디서 잘랐는지), `spec_v2/` 새 배치표 (`WBP_Home` · `WBP_ChapterSelect`)
- 다시 만들기: 작업 폴더에 `tools/*.py` · `mockups_v2/*.png` (이름 그대로) · 지금 텍스처 (`textures/*.png` + Locker `textures/T_UI_Icon_Lock.png` 를 `x/out/` 으로, `_meta.json` 도) · `tools/text_sizes.json` · `m0103.json` · `m02.json` 을 `x/` 로 → `python3 make_home2_tex.py` (→ `x/out2/`, 그림을 `x/out/` 에도 복사) → `python3 spec_home2.py` → `python3 add_tex_px.py x/ spec_v2/`
- 언리얼: `import_home_ui_assets.py` (`P={'tex_dir':'textures_v2','do_font':False}`) → `build_home_ui.py` (`P={'only':['WBP_ChapterSelect','WBP_Home'],'fresh':False,'spec_dir':r'C:/UnrealProjects/Capstone1_Project/Docs/UI_Source/Home/spec_v2/'}`) → `build_home2_logic.py`
