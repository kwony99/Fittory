# Subtitle — 화면 아래 영화 자막 그림 원본

2026-11-18 Claude가 만듦. 버니·경비 드론·튜토리얼·워밍업·카메라 안내 대사를 모두 화면 아래 자막으로 바꿀 때
글자 뒤에 까는 "아래로 갈수록 진해지는 어둠"에 씀 (밝은 바닥·증기 위에서도 흰 글자가 읽히게).

| 파일 | 설명 |
|---|---|
| `T_UI_SubtitleShade.png` | 8×256 RGBA. 색은 전부 검정, 알파 = 0.70 × (y ÷ 255)^1.7 (위 0% → 아래 70%) |
| `make_shade.py` | 위 PNG를 만드는 파이썬 스크립트 (numpy, Pillow). 숫자(MAX_ALPHA, CURVE)를 바꿔 다시 만들 수 있음 |
| `import_shade.py` | 언리얼로 가져온 기록 (에디터 파이썬, 이미 있으면 멈춤) |

- 언리얼 텍스처: `/Game/_Jelly/UI/Textures/T_UI_SubtitleShade` (Compression UserInterface2D, Mip 없음, TEXTUREGROUP_UI, Never Stream)
- 쓰는 곳: `WBP_Subtitle` 의 `SubtitleShade` (Image, 캔버스 아래 가로 전체 × 높이 300, ZOrder 9). 자막과 같이 Render Opacity로 페이드
- 다시 만들었으면 언리얼에서 텍스처를 Reimport 하면 됨
- 자세한 설명: `Docs/AI_Handoff/HANDOFF.md` 14-12
