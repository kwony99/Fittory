# Docs/UI_Source/Wake — 버니 깨우기 장면 원본 (2026-12-13, HANDOFF.md 61장)

오프닝 영상 다음 "버니 깨우기" 장면 (전신 인식 → 허리 돌리기 5바퀴 → 같이 가자) 에 쓰는 그림 · 소리 · 시안 · 만든 도구.

## 원본 (Git 에 없음)
- 팀원 (혜원, 12/13) 클립 폴더 `Fittory_Bunny_7Clips_v11` (`01_*.mp4` ~ `07_*.mp4`, 1920×1080 · 30 fps), 사용자 PC 에선 `C:/Users/USER/Downloads/Fittory_Bunny_7Clips_v11-20261213T121038Z-1-001/Fittory_Bunny_7Clips_v11/`
- 작동 시험 HTML `Fittory_Bunny_Play_v11.html` — 열쇠 · 입 그림판과 짧은 소리 2개가 이 안에 data URI 로 들어 있음. 장면 규칙 (`draw()`) 의 원본
- 노션 「버니 깨우기 영상 순서」 · 「오프닝」

## 폴더
| 폴더 | 내용 |
|---|---|
| `mockups/` | 사용자 시안 3장 (1672×941, 12/13 21:47): `wake_m1_fullbody.png` (전신 인식) · `wake_m2_hipturn.png` (골반 돌리기 3/5) · `wake_m3_together.png` (같이 가자). 화면 좌표 = 시안 좌표 × 1920 / 1672 |
| `textures/` | 언리얼로 가져가는 PNG + 자리표 `_meta.json` (1920×1080 판 안 위치 · 크기 · 칸 수) |
| `sounds/` | `S_Wake_Tick.wav` (클립 04 의 소리 0.8초 = 감는 딸깍) · `VO_BUNNY_WAKE_OneMore.wav` (클립 05 의 소리 1.6초 = "조금만 더, 조금만…") |
| `preview/` | 겹침 그림 확인용 (`wake_overlays.jpg` · `wake_parts.jpg`) |
| `tools/` | `wake_prep.py` (만들기) · `wake_prep_check.py` (확인) — 컨테이너 파이썬 |

## 그림 (`textures/` → `/Game/_Jelly/Wake/Textures/`, 카드 2장만 `/Game/_Jelly/UI/Textures/GameHUD/`)
| 그림 | 크기 (px) | 화면 자리 (1920×1080) | 무엇 |
|---|---|---|---|
| `T_Wake_Neutral` | 1920×1080 | 전체 | 01 의 0번 장면 (누운 자세), 영상이 뜨기 전 바닥 그림 |
| `T_Wake_KeySheet` | 960×576 | (558, 534) 160×144 | 열쇠 24장 (6×4 칸), HTML 그림 그대로 |
| `T_Wake_MouthSheet` | 912×216 | (881, 785) 76×54 | 입 42장 (12×4 칸), HTML 그림 그대로 |
| `T_Wake_KeyArc` | 235×168 | (506, 515) | 열쇠 옆 노란 떨림 선 2개 (시안 2, cairo) |
| `T_Wake_GoBtn` · `_H` | 1226×230 (2배) | (653.5, 855.5) 613×115 | "같이 가자" 버튼 보통 · 올림 (아이콘은 시안 3 에서 잘라 냄, 글자 Noto Sans CJK KR Black) |
| `T_GH_Card_FullBody` | 36×102 | 카드 아이콘 | "전신 인식" 카드 (사람) |
| `T_GH_Card_Check` | 67×102 | 카드 아이콘 | "태엽 충전 완료" 카드 (체크) |

## 영상 (`Content/Movies/`, Git LFS)
- `Wake01.mp4` · `Wake02.mp4` · `Wake06.mp4` = 클립 그대로 (바이트 복사)
- `Wake03.mp4` · `Wake07.mp4` = 3.2초 클립을 영상만 8번 이어 붙인 25.6초 (`-c copy -an`, WmfMedia 가 파일 끝에서 돌아갈 때 멈칫하는 것을 줄임 — 타이틀 51-2 와 같은 처리)
- 04 · 05 는 영상으로 안 씀 (HTML 처럼 열쇠 · 입 그림을 03 위에 겹침)

## 다시 만들기
1. 컨테이너 (ffmpeg, Python 3 + numpy · Pillow · scipy · cairocffi, Noto Sans CJK Black 글꼴):
   `python3 wake_prep.py <클립 폴더> <Fittory_Bunny_Play_v11.html> <mockups 폴더> <출력 폴더> <영상 출력 폴더>`
   → `python3 wake_prep_check.py <클립 폴더> <html> <출력 폴더> <영상 출력 폴더>` (전부 PASS 여야 함, 12/13: 38 / 38)
2. 출력 폴더의 `textures/` · `sounds/` · `preview/` 를 이 폴더로, 영상을 `Content/Movies/` 로
3. 에디터 (Play 아닐 때): `claude_tools/import_wake_assets.py` 단계 `tex` · `snd` · `media` → `check` (12/13: 25 PASS)
4. 위젯 · BP 는 `claude_tools/build_wake_hud.py` · `build_wake_widget.py` · `build_wake_gm.py` (HANDOFF.md 61-7)
