# 홈 맵 배경 그림 원본 (`Docs/UI_Source/Backdrops`)

> 2026-11-25 저녁 Claude가 만듦 (HANDOFF.md 19장). 디자이너가 보낸 깨끗한 배경 그림 (버니 · UI 없음) 으로 홈 맵 `L_Home` 의 다섯 화면 (홈 · 훈련소 설정 · 훈련 중 · 훈련 완료 · 라커룸) 배경을 만든 것.
> 언리얼에서는 카메라 후처리가 3D 버니만 남기고 나머지를 이 그림으로 칠함 (훈련소 설정만 UMG 그림). 가져오기 · 카메라는 `Docs/AI_Handoff/claude_tools/home_backdrops2.py`, Play 확인은 `claude_tools/pie_backdrops_plan.py`.

## 폴더

| 폴더 · 파일 | 내용 |
|---|---|
| `src/gym_plate.png` | 받은 그림 1번: 새 밝은 아치 체육관 (1672×941 PNG) |
| `src/locker_plate.jpg` | 받은 그림 3번: 깨끗한 라커룸 (1672×941, 카톡 JPG) |
| `src/home_plate.jpg` | 받은 그림 5번: 밤 공장, 바닥 고리 + 왕관 그려짐 (1672×941, 카톡 JPG) |
| `src/mockup_train_hud.png` | 받은 그림 2번: 새 체육관의 훈련 중 시안 (고리 자리 · 크기, 버니 자리를 잼. 그림을 만들 땐 안 씀) |
| `tools/make_backdrops.py` | 그림 5장 만들기 (아래) |
| `tools/ringfit.py` | 시안 바닥 고리에 타원 맞추기 (주황 = R−B 가 가장 큰 줄을 세로줄마다 찾음): `python ringfit.py '{"path":…, "cols":[[a,b,step],[c,d,step]], "top":[y0,y1], "bot":[y0,y1], "thr":15}'` |
| `textures/T_Home_Bg.png` | 만든 홈 그림 (나머지 4장은 원래 자리, 아래 표) |

## 다시 만드는 순서
1. 보통 파이썬 (numpy · opencv-python · scipy): `python tools/make_backdrops.py src <출력 폴더> [미리 보기 폴더]` → 출력 폴더에 5장 (미리 보기 폴더를 주면 5장을 한 장에 모은 `prev_backdrops_v3.jpg`)
2. 5장을 제자리에 복사

| 그림 | 둘 곳 | 언리얼 | 화면 |
|---|---|---|---|
| `T_Home_Bg.png` | `Docs/UI_Source/Backdrops/textures/` | `/Game/_Jelly/Home/Backdrops/T_Home_Bg` (`MI_Home_HomeBackdrop` → `HomeCam`) | 홈 |
| `T_UI_Gym_SetupBg.png` | `Docs/UI_Source/Training/textures/` | `/Game/_Jelly/Home/UI/Textures/T_UI_Gym_SetupBg` (UMG) | 훈련소 설정 |
| `T_Gym_TrainBg.png` | `Docs/UI_Source/Training/textures/` | `/Game/_Jelly/Home/Training/T_Gym_TrainBg` (`MI_Home_GymBackdrop` → `HomeCamTrain`) | 훈련 중 |
| `T_Gym_DoneBg.png` | `Docs/UI_Source/Training/textures/` | `/Game/_Jelly/Home/Training/T_Gym_DoneBg` (`MI_Home_DoneBackdrop` → `HomeCamDone`) | 훈련 완료 |
| `T_Locker_RoomBg.png` | `Docs/UI_Source/Locker/textures_v2/` | `/Game/_Jelly/Home/Locker/T_Locker_RoomBg` (`M_Home_LockerBackdrop` → `HomeCamLocker`) | 라커룸 |

3. 언리얼 (L_Home 열고 Play 아님): `claude_tools/home_backdrops2.py` — 전부 `P={}`, 그림만 `P={'steps':['tex','check']}` (하나만이면 `'tex_only':['T_Gym_TrainBg']` 를 더함), 그 뒤 `pie_backdrops_plan.py` 로 Play 사진 9장 (사용법은 그 파일 맨 위)

## make_backdrops.py 가 하는 일
- 카톡 JPG 2장은 압축 자국을 살짝 지움 (`cv2.fastNlMeansDenoisingColored` 세기 2 — 4 는 리벳까지 지워짐). 원본 PNG 를 받으면 `src/` 를 바꾸는 게 더 깨끗함
- Lanczos 로 1920×1080 + 언샤프 0.35 (σ 1)
- 바닥 고리 (체육관 세 화면): 두 타원 사이 띠를 1920 크기에서 4×4 나눠 칠함, 색 (252, 165, 85) × 바닥 밝기 무늬. 자리는 시안 px (1672×941) `GYM_RING` (2번 시안) · `DONE_RING` (n08 자리) · `SETUP_RING` (n04 자리)
- 라커룸 바닥 표시 (n12 시안처럼, `LOCKER`): 어두운 원 · 밝은 테 · 금빛 고리 · 왕관 (홈 그림 바닥의 왕관을 잘라 씀)
- 발 밑 그림자 `SHADOWS` (시안 px): Play 사진에서 잰 3D 버니 발 자리. 카메라 · 버니 방향 · 애니를 바꾸면 다시 재서 고침 (HANDOFF.md 19-5). 값을 잠깐 바꿔 볼 땐 환경 변수 `BG_SHADOWS` (JSON)
- 훈련소 설정: 고리 → 흐림 σ 5 → × 0.5 + 남색 조금 (n04 처럼 어둡게)

## 예전 그림 (다시 돌리지 마)
- `Docs/UI_Source/Training/tools/make_gym_setup_bg.py` · `make_gym_train_bg.py` · `make_gym_done_bg.py`, `Docs/UI_Source/Locker/tools/make_locker_bg.py` 는 11/24 시안 그림에서 UI · 버니를 지우고 채우던 도구 — 돌리면 위 그림을 옛 그림으로 덮어씀
