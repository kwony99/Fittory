# 설정 화면 원본 (`Docs/UI_Source/Settings`)

> 2026-11-27 Claude가 만듦 (HANDOFF.md 20장). 시안 = 사용자가 보낸 그림 `mockup/settings_mockup.png` (1671×941).
> 언리얼 쪽: 위젯 `/Game/_Jelly/Home/UI/WBP_Settings` — 홈 (`WBP_Home`) · 훈련소 설정 (`WBP_TrainingSetup`) 위쪽 막대의 ⚙ `Btn_Settings` 를 누르면 그 화면 **위에** 뜸 (ZOrder 20), `<` 를 누르면 닫힘 = 밑의 화면이 그대로 (홈 탭 · 오늘의 훈련 목록이 안 바뀜).
> 값은 저장 칸 `Settings` (`/Game/_Jelly/Home/Blueprints/SG_Settings`: `BgmVolume` 0.6 · `SfxVolume` 0.8 · `BunnySubtitle` true) 에 바로 저장. 소리는 아직 없음 → 소리를 넣을 때 `BFL_Settings.LoadSettings` 로 읽어 쓰면 됨. "버니 자막" 은 지금도 동작: 끄면 게임 자막 (WBP_Subtitle `ShowLineAs` 의 이름 "버니"), 훈련 중 버니 대사, 클리어 화면 대사가 안 나옴.

## 폴더

| 폴더 · 파일 | 내용 | 언리얼 |
|---|---|---|
| `mockup/settings_mockup.png` | 사용자 시안 원본 | — |
| `textures/T_UI_Set_Bg.png` | 배경 1920×1080 = 시안의 흐린 공장 배경에서 UI 자리 (머리 · 제목 2개 · 줄 3개) 를 채운 것 (가우스 정규화 채우기 + 이음매 흐림, 배경이 원래 흐려서 티가 안 남) | `T_UI_Set_Bg` (화면 전체, 클릭을 막음) |
| `textures/T_UI_Set_Back.png` | `<` 35×48 (그린 것, 굵기 5.2 px) | `T_UI_Set_Back` |
| `textures/T_UI_Set_Speaker.png` · `T_UI_Set_Chat.png` | 🔊 73×61 · 💬 72×61 — 채운 배경 위에서 떼어 냄 | 같은 이름 |
| `textures/T_UI_Set_Knob.png` | 슬라이더 손잡이 60×60 (흰 원 42 px + 주황 테두리 + 그림자 여백 6 px) | `T_UI_Set_Knob` |
| `textures/T_UI_Set_Fill.png` | 채운 막대 64×24 (주황 그라데이션 알약). 위젯은 Box 그리기, 여백 0.45 / 0 / 0.45 / 0 | `T_UI_Set_Fill` |
| `textures/T_UI_Set_ToggleOn.png` · `T_UI_Set_ToggleOff.png` | 스위치 켜짐 (주황) · 꺼짐 (회청색) 129×69 = 102×50 시안 px + 여백 6 px | 같은 이름 |
| `textures/_meta_settings.json` | 그림마다 자른 상자 · 크기 · 여백 | — |
| `spec/spec_WBP_Settings.json` | 배치표 (요소 21개). 처음 상태 = 시안 (60 % · 80 % · 켜짐) | `claude_tools/build_home_ui.py` |
| `tools/make_settings_tex.py` | 위 그림 8장: `python3 make_settings_tex.py <시안 png> <출력 폴더>` (`make_clear_tex.py` 의 `unblend` · `scaled` 를 씀) | — |
| `tools/spec_settings.py` | 배치표 + 미리 보기 + 점수: `build` · `off` (자막 꺼짐) · `empty` | — |
| `preview/` | `prev_settings_build.jpg` (켜짐) · `prev_settings_off.jpg` (꺼짐). 위 = 시안, 가운데 = 배치표, 아래 = 차이 | — |

## 화면 (배치표 이름)
- `Bg` (그림, 전체) · `Btn_Back` (안에 `BackIcon` · `BackDiv` · `TitleText` 설정)
- 사운드: `SoundIcon` · `SoundTitle`, 줄 `BgmRow` · `SfxRow`, 글자 `BgmLabel` 배경음 · `SfxLabel` 효과음, 슬라이더 `BgmSlider` · `SfxSlider` (+ 밑의 막대 `BgmSlider_Bar` · `SfxSlider_Bar`), 값 `BgmText` · `SfxText` ("60%")
- 자막: `SubIcon` · `SubTitle`, 줄 `SubRow`, `SubLabel` 버니 자막, `SubOnText` 켜짐 / 꺼짐, 스위치 `SubToggle` (CheckBox)
- 슬라이더 = ProgressBar (둥근 회청색 바탕 + 주황 그림) 위에 Slider (손잡이 그림만). Slider 는 막대보다 손잡이 폭 반씩 넓어서 손잡이 가운데 = 막대 시작 + 값 × 막대 길이 = 주황 끝 (시안과 같음). 손잡이 위치는 Slate `SSlider` 가 정함 (IndentHandle 끔)

## 점수 (PASS < 16)
- 빈 화면 28.5 FAIL · 켜짐 13.4 PASS · 꺼짐 14.9 PASS

## 다시 만들 때
- 작업 공간 준비는 `Docs/UI_Source/StageClear/README.md` 와 같음 (`x/set_tex/`, `x/settings_mockup.png`)
- 언리얼: 그림 `py P={'tex_dir':'../Settings/textures','do_font':False}; exec(…import_home_ui_assets.py…)` → 위젯 `py P={'only':['WBP_Settings'],'spec_dir':r'C:/UnrealProjects/Capstone1_Project/Docs/UI_Source/Settings/spec/'}; exec(…build_home_ui.py…)` → 그래프 `claude_tools/build_settings_logic.py` (HANDOFF.md 20장)
