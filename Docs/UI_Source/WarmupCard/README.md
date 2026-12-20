# 허리 돌리기 카드 그림 원본 (`Docs/UI_Source/WarmupCard`)

> 2026-11-23 Claude가 만듦 (자세한 기록은 `Docs/AI_Handoff/HANDOFF.md` 17장).
> UI 팀 카드(스쿼트 · 오블리크 · 팔 돌리기)와 같은 모습으로 만든 **허리 돌리기 워밍업** 카드 2장. 팀원 그림을 기다리던 자리(CLAUDE.md 5장 표 1번)를 이걸로 채움.
> 언리얼 쪽: `/Game/_Jelly/UI/Textures/Tutorial/T_UI_Warmup_Hip_Circle_Tile` (메인 시작 화면 `WBP_MainStageStart` 의 `Tile1`) · `T_UI_Warmup_Hip_Circle_Tile_Long` (워밍업 동안 오른쪽 위 행동 카드). 넣은 도구는 `claude_tools/build_warmup_card.py`

## 파일

| 파일 | 내용 |
|---|---|
| `T_UI_Warmup_Hip_Circle_Tile.png` | 1254×1254 정사각 카드 (UI 팀 `T_UI_*_Tile` 과 같은 크기 · 같은 틀 자리) |
| `T_UI_Warmup_Hip_Circle_Tile_Long.png` | 1201×1310 세로 카드 (UI 팀 `T_UI_*_Tile_Long` 과 같은 크기 · 같은 틀 자리) |
| `tools/make_hip_circle_card.sh` | 아래 4단계를 최종값으로 한 번에 돌림 (CPU 약 4분, 그중 렌더 약 3분) |
| `tools/mh_build.py` | 1) 몸: MakeHuman 기본 몸 + 체형 값 + 근육 · 어깨 모양 값 → 언리얼과 같은 뼈 이름의 리그 (`game_engine`) + 가중치 → `work/human.blend` |
| `tools/card_pose.py` | 2) 자세: 손을 허리에, 골반을 옆으로 밀고 기울임 (허리 돌리기의 한 순간). 다리 · 팔은 두 뼈 IK → `work/posed.blend` + 화살표 자리용 기준점 `work/landmarks.json` |
| `tools/card_render.py` | 3) 스튜디오 렌더 (Cycles CPU): 바닥 · 벽 · 빛 3개, 마네킹 짙은 회색 + 몸만 남긴 마스크 + 기준점의 화면 좌표 → `work/final_beauty.png` · `final_mask.png` · `final_proj.json` |
| `tools/card_compose.py` | 4) 카드 PNG: 배경 색을 UI 팀 카드 색에 맞춤 (몸은 그대로) → 자르기 · 크기 → 골반을 도는 주황 고리 화살표 (뒤쪽 반은 몸 뒤로 숨음) → 둥근 틀 + 얇은 어두운 테두리, 틀 밖은 투명 → `work/out/` |
| `tools/measure_bg.py` | 카드 PNG 의 벽 · 바닥 7곳 색 (중간값). UI 팀 카드 색을 잴 때 (`python3 measure_bg.py T_UI_Squat_Tile.png`) |

## UI 팀 카드에서 재서 맞춘 값 (`card_compose.py` · `card_render.py` 기본값)
- 정사각: 틀 (113, 126) ~ (1140, 1132), 모서리 반지름 80 / 세로: 틀 (48, 53) ~ (1155, 1257), 반지름 100
- 벽 (212, 222, 231), 바닥 먼 쪽 (195, 200, 208) · 가까운 쪽 (203, 208, 216), 테두리 (52, 54, 56) + 안쪽 밝은 선
- 화살표: 주황 세로 그라데이션 (253, 166, 20) → (250, 98, 2) + 흰 테두리 + 빛 (팔 돌리기 카드의 둥근 화살표와 같은 느낌)
- 마네킹 크기: 정사각은 틀 높이의 79 %, 세로는 73 % (UI 팀 스쿼트 · 팔 돌리기 카드와 비슷하게)

## 마네킹 출처 (라이선스)
- 몸은 MakeHuman 기본 몸 — MPFB2 저장소 (`github.com/makehumancommunity/mpfb2`) 의 `src/mpfb/data` 폴더. 이 데이터(에셋)는 **CC0 1.0** (`LICENSE.ASSETS.md`) 이라 그림을 게임에 써도 됨
- MPFB2 의 코드(블렌더 애드온, GPL)는 설치하지도 이 저장소에 넣지도 않음. 데이터 파일 (`3dobjs/base.obj`, `targets/`, `rigs/standard/`, `mesh_metadata/`) 만 우리 스크립트가 읽음
- 처음엔 언리얼 마네킹 `SKM_Manny_Simple` 을 FBX로 뽑아 찍어 봤는데 갑옷 같은 판 · 어깨 틈 · 바이저 머리라 UI 팀 카드의 매끈한 사람 모양과 달라서 안 씀

## 다시 만드는 법 (Claude 작업 공간 = 리눅스)
1. 블렌더 파이썬 모듈: Python **3.11** 가상 환경에 `bpy==5.0.1` (numpy 1.26.4 가 같이 깔림). 11/23 에 쓴 방법:
   ```
   uv venv --python 3.11 bpyenv
   uv pip install --python bpyenv/bin/python bpy==5.0.1
   ```
2. MakeHuman 데이터만 받기 (약 71 MB, 그림 미리 보기 폴더는 뺌). 11/23 에 쓴 MPFB2 커밋은 `650c5c5` (2026-11-22). 나중에 데이터가 바뀌어 결과가 달라지면 그 커밋으로
   ```
   git clone --depth 1 --filter=blob:none --sparse https://github.com/makehumancommunity/mpfb2.git
   cd mpfb2
   git sparse-checkout set --no-cone '/src/mpfb/' '!/src/mpfb/data/targets/_images/' '/LICENSE*'
   ```
3. 카드 만들기 (`PY3` = numpy · Pillow · scipy 가 있는 파이썬, 기본 `python3`):
   ```
   BPY=$PWD/bpyenv/bin/python MPFB_DATA=$PWD/mpfb2/src/mpfb/data CARD_WORK=$PWD/work bash tools/make_hip_circle_card.sh
   ```
   → `work/out/T_UI_Warmup_Hip_Circle_Tile.png` · `T_UI_Warmup_Hip_Circle_Tile_Long.png`
   - 11/23 확인: 이 도구로 처음부터 다시 만들면 이 폴더의 PNG 와 픽셀까지 같음 (약 4분)
   - PC 에서 가져온 `make_hip_circle_card.sh` 의 줄 끝이 CRLF 면 bash 가 못 읽음 → 먼저 `sed -i 's/\r$//' tools/make_hip_circle_card.sh` (`.py` 는 그대로 돌아감)
4. 새 PNG 를 이 폴더에 덮어쓰고 언리얼에 다시 가져오기 (에디터, Play 중 아닐 때, Output Log 입력 칸에 한 줄씩):
   ```
   py P={'steps':['tex']}; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_warmup_card.py',encoding='utf-8').read())
   py unreal.EditorAssetLibrary.save_asset('/Game/_Jelly/UI/Textures/Tutorial/T_UI_Warmup_Hip_Circle_Tile'); unreal.EditorAssetLibrary.save_asset('/Game/_Jelly/UI/Textures/Tutorial/T_UI_Warmup_Hip_Circle_Tile_Long')
   ```
   (노트북은 `C:/` 대신 `D:/`. `Tile1` 과 BP_Player 는 같은 텍스처를 가리키니 다시 안 고쳐도 됨)

## 고치는 법
- 값은 모두 JSON 한 덩어리로 넘김 (`make_hip_circle_card.sh` 안에 최종값). 단계마다 따로 돌려도 됨 (같은 `CARD_WORK` 를 읽고 씀). 빠르게 보려면 렌더 JSON 의 `"samples": 40, "rx": 1400, "ry": 1380` 을 `"samples": 12, "rx": 700, "ry": 690` 로 (약 30초, 같은 `work/final_*` 에 덮어씀 → 카드는 흐리게 나옴) 보고, 마지막에 최종값으로 다시
- **몸 모양** (`mh_build.py`): `muscle` · `weight` · `height` · `proportions` (MakeHuman 체형 값 0~1), `extra_targets` = `{"targets 아래 경로": 세기}`. 이름 앞 `l-` / `r-` 는 **마네킹 기준** 왼쪽 · 오른쪽 → 정면 그림에서 `l-` 는 그림의 오른쪽
  - 11/23 사용자 의견 "캐릭터의 오른쪽 어깨와 광배근이 너무 커 보여" (그림 오른쪽 = 마네킹 왼쪽) → `arms/l-upperarm-shoulder-muscle-incr` 0.4 를 `-decr` 0.15 로, `torso/torso-vshape-incr` 0.6 → 0.45, `torso/torso-muscle-dorsi-incr` 0.4 → 0.1, 자세에서 왼팔 팔꿈치 방향 `pole_l` 을 뒤로 → 겨드랑이 높이 몸 바깥선이 97 → 56 px
- **자세** (`card_pose.py`): `shift` (골반 옆으로, m) · `roll` (골반 기울기, °) · `spine` (등뼈 3개 되돌림, °) · `hand_x` / `hand_y` / `hand_z` (허리 위 손 자리, 손마다 `hand_x_l` 처럼) · `pole_l` / `pole_r` (팔꿈치 방향) · `finger_down` · `finger_fwd` · `curl` (손가락)
- **빛 · 색** (`card_render.py`): `exposure`, `body_rgb`, `key_loc` · `key_w` (왼쪽 위 주 빛), `fill_*`, `top_*`, `world_str`
- **화살표 · 자르기** (`card_compose.py`): `ring_a_m` (고리 반지름, m) · `ring_ratio` (납작한 정도) · `ring_up_m` (골반 위 높이) · `ring_tilt` · `core_r` (두께) · `outline` (흰 테두리) · `phi0` / `phi1` (고리가 시작 · 끝나는 각도) · `head_len` / `head_w` (화살촉) · `frac_tile` / `frac_long` (틀 높이 중 마네킹 비율) · `top_tile` / `top_long` (위 여백)

## 다른 운동 카드를 만들 때 (예: 점프 스쿼트, CLAUDE.md 5장 표 8번)
- 몸 · 렌더 · 틀은 그대로 쓰고, 자세 부분만 새로: `card_pose.py` 를 복사해 골반 · 다리 · 팔 목표를 바꿈 (다리 · 팔은 `two_bone(위 뼈, 아래 뼈, 끝 뼈, 목표, 팔꿈치 · 무릎 방향)`)
- 화살표가 다르면 `card_compose.py` 의 고리 그리기 대신 화살표 모양을 새로 그림 (스쿼트 카드는 아래쪽 곧은 화살표). 배경 · 자르기 · 틀은 그대로
- 파일 이름 `T_UI_Warmup_Hip_Circle_%s.png` 와 `claude_tools/build_warmup_card.py` 의 이름도 새 카드에 맞게 바꿀 것
