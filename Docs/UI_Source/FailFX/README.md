# FailFX — 챌린지 실패 연출 그림 원본

2026-11-13 Claude가 만듦. 오블리크(stretch_right / stretch_left) 3·2·1 챌린지에 실패했을 때
화면 가장자리가 빨갛게 깜빡이는 효과에 씀.

| 파일 | 설명 |
|---|---|
| `T_UI_Damage_Vignette.png` | 1280×720 RGBA. 가운데 투명, 가장자리 빨강 (최대 불투명도 0.8) |
| `make_vignette.py` | 위 PNG를 만드는 파이썬 스크립트 (numpy, Pillow). 숫자(START, MAX_ALPHA, P)를 바꿔 다시 만들 수 있음 |

- 언리얼 텍스처: `/Game/_Jelly/UI/Textures/FailFX/T_UI_Damage_Vignette` (UI 설정: Compression UserInterface2D, Mip 없음, TEXTUREGROUP_UI)
- 쓰는 곳: `WBP_DamageFlash` (화면 전체 Image) ← BP_Player `ChallengeTimeout` 실패 쪽 레인 이동 뒤
- 다시 만들었으면 언리얼에서 텍스처를 Reimport 하면 됨
