# SuccessFX — 성공 효과 · 속도선 그림 원본 (12/06, HANDOFF.md 37장)

Claude 가 Pillow 로 그린 그림 2장. 언리얼 에셋은 `/Game/_Jelly/FX/` 의 같은 이름.

| 파일 | 크기 | 무엇 | 쓰는 곳 |
|---|---|---|---|
| `textures/T_FX_AirRing.png` | 256 × 256 | 가운데가 빈 흰 고리, 바깥으로 갈수록 흐림 (알파) | `M_FX_AirRing` → `NS_Bunny_JumpBurst` 의 `Ring` (성공 도약 "슉!") |
| `textures/T_FX_SpeedLines.png` | 512 × 512 | 가는 줄 무늬. 가로 = 화면 가운데 기준 각도, 세로 = 거리. 위아래가 이어져서 (Wrap) 흘려도 끊김 없음 | `M_UI_SpeedLines` → `WBP_SpeedLines` (메인 달리기 속도선) |

## 다시 만들기
1. 이 폴더에서 `python3 tools/make_success_tex.py` (Pillow · numpy 필요, 난수 씨앗 1206 이라 늘 같은 그림) → `textures/` 의 PNG 2장을 덮어씀
2. 에디터 (Play 아님): `py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_success_fx.py',encoding='utf-8').read(), {'P': {'steps': ['tex']}})` — UI · 이펙트 텍스처 설정, 밉 없음, `T_FX_SpeedLines` 는 Wrap
3. 머티리얼까지 다시 만들려면 `'mats'` 도 (37-2)

## 손볼 때
- 고리 반지름 · 줄 수 (`speed_lines(count=150)`) 는 `tools/make_success_tex.py` 의 함수 값, 화면에서 흐르는 빠르기 · 색 · 반복은 `M_UI_SpeedLines` 파라미터 `Speed` · `Tint` · `Repeat` (HANDOFF.md 37-5)
