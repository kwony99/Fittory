# 스테이지 클리어 화면 원본 (`Docs/UI_Source/StageClear`)

> 2026-11-27 Claude가 만듦 (HANDOFF.md 20장). 시안 = 사용자가 보낸 그림 `mockup/stage_clear_mockup.png` (1670×942).
> 언리얼 쪽: 위젯 `/Game/_Jelly/UI/WBP_StageClear2` (보스를 이기고 문으로 들어간 뒤 나오는 화면), 그림 4장은 홈 UI와 같은 `/Game/_Jelly/Home/UI/Textures/`.
> 예전 클리어 화면 `WBP_StageClear` (11/22, `WBP_GameOver` 자식) 은 지우지 않고 남겨 둠 (안 쓰임).
> 화면 뒤 그림은 그림이 아니라 **진짜 3D 장면**: 열린 출구 문 앞의 버니 + 왼쪽에 쓰러진 드론 + 별 (BP_BossArena `ShowStageClear`, HANDOFF.md 20장). 그래서 입은 의상도 그대로 보임.

## 폴더

| 폴더 · 파일 | 내용 | 언리얼 |
|---|---|---|
| `mockup/stage_clear_mockup.png` | 사용자 시안 원본 | — |
| `textures/T_UI_Clear_Title.png` | "STAGE CLEAR" 글자 (주황 입체 글자 + 빛) 824×156. 판 색 위에서 시안 색을 설명하는 가장 작은 알파로 떼어 냄 (`make_clear_tex.py` 맨 위 설명) → 판 위에 그리면 시안과 같은 그림, 빛 가장자리는 투명 | `T_UI_Clear_Title` |
| `textures/T_UI_Clear_Flame.png` | 칼로리 칸의 불꽃 78×70 (같은 방법) | `T_UI_Clear_Flame` |
| `textures/T_UI_Clear_BtnO.png` | 주황 "홈으로" 버튼 3조각 그림 67×99 (왼쪽 끝 · 가운데 6 px · 오른쪽 끝). 위젯은 Box 그리기, 여백 0.448 / 0 / 0.448 / 0 | `T_UI_Clear_BtnO` |
| `textures/T_UI_Clear_SubShade.png` | 아래 버니 대사 뒤 어두운 띠 512×64 (검정, 가운데 알파 0.62, 양 끝 부드럽게) — 그린 것 | `T_UI_Clear_SubShade` |
| `textures/_meta_clear.json` | 그림마다 시안에서 자른 상자 · 크기 | — |
| `spec/spec_WBP_StageClear2.json` | 배치표 (시안 좌표 1672×941, 요소 28개). 처음 상태 = 0회 · 0 kcal | `claude_tools/build_home_ui.py` 가 읽음 (`ui_dir` = `/Game/_Jelly/UI`) |
| `tools/make_clear_tex.py` | 위 그림 4장 만들기: `python3 make_clear_tex.py <시안 png> <출력 폴더>` | — |
| `tools/spec_clear.py` | 배치표 + 미리 보기 + 시안 UI 칸 점수: `python3 spec_clear.py build` (`empty` = 빈 화면이 FAIL 하는지, `mock` = 시안 글자 그대로) | — |
| `preview/prev_clear_build.jpg` | 위 = 시안, 가운데 = 배치표를 그린 것, 아래 = 차이 | — |

## 화면 (배치표 이름)
- `Panel` (판, 남색 0.97 + 테두리) 안: `Title` (그림) · `SubText` "무사히 통과했어요!" · `RecLineL` / `RecLabel` "운동 기록" / `RecLineR`
- 기록 3칸: `SquatName` 스쿼트 · `StretchName` 옆구리 스트레칭 · `JumpName` 점프 스쿼트 (시안의 "버피" 자리 — 이 스테이지에 버피가 없어서 점프 스쿼트), 숫자 `SquatText` · `StretchText` · `JumpText` ("12회" 꼴, 변수)
- 칼로리 칸 `KcalBar`: 불꽃 `KcalIcon` · `KcalLabel` "예상 소모 칼로리" · `KcalText` ("24 kcal", 변수)
- 버튼 `Btn_Home` (주황, 글자 `HomeText` 홈으로) · `Btn_Retry` (남색, `RetryText` 다시 플레이)
- 아래 대사 `BunnyLine` (묶음, 변수): `BunnyShade` · `BunnyName` "버니:" · `BunnyText` (변수) — 설정의 "버니 자막" 이 꺼져 있으면 숨김

## 점수 (시안 UI 칸 평균 차이, PASS < 16)
- 빈 화면 61.1 FAIL (점수가 실패할 수 있는지 확인) · 시안 글자 그대로 13.5 PASS · 처음 상태 (0회) 14.1 PASS

## 다시 만들 때 (Claude 작업 공간, 리눅스)
1. 한 폴더에 `Docs/UI_Source/Home/tools/uispec.py` · `textmeasure.py` 와 이 폴더 `tools/*.py` 를 넣음
2. 그 폴더 아래 `x/out/` 에 홈 그림 (`Docs/UI_Source/Home/textures/` 의 `T_UI_*.png` · `_meta.json`) + 이 폴더 `textures/` 그림, `x/clear_tex/_meta_clear.json`, `x/clear_mockup.png` = 시안
3. `python3 make_clear_tex.py x/clear_mockup.png x/clear_tex` → `python3 spec_clear.py build` → `x/spec_WBP_StageClear2.json` 을 `spec/` 에
4. 언리얼: 그림 `py P={'tex_dir':'../StageClear/textures','do_font':False}; exec(open(r'…\claude_tools\import_home_ui_assets.py',encoding='utf-8').read())` → 위젯 `py P={'only':['WBP_StageClear2'],'spec_dir':r'C:/UnrealProjects/Capstone1_Project/Docs/UI_Source/StageClear/spec/','ui_dir':'/Game/_Jelly/UI'}; exec(…build_home_ui.py…)` → 그래프 `claude_tools/build_stage_clear2.py` (HANDOFF.md 20장)
