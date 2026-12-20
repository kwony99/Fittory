# 보스전 4-4 · 4-5 · 4-6 그림 원본 (`Docs/UI_Source/Boss`)

> 2026-11-22 Claude가 만듦 (자세한 기록은 `Docs/AI_Handoff/HANDOFF.md` 14-21).
> 보스전 4-4 (상자 → 부품 → 줍기 → 던지기 → 기절)에 쓰는 그림 2장. 받은 시안이 없어서 Claude가 게임 안 부품(금빛 톱니바퀴)을 언리얼에서 찍어 만들고, 별은 그려서 만듦.
> 🆕 (11/22 새벽) 보스전 4-5 (버니 공격 + 드론 체력바, HANDOFF.md 14-23) 그림 3장: 체력바 막대 · 드론 아이콘 · 만화 "팍!" 그림. 드론 아이콘은 언리얼에서 드론을 찍어 잘라 냄.
> 🆕 (11/22 저녁) 보스전 4-6 (드론 쓰러짐 → 문 → 탈출 → 스테이지 클리어, HANDOFF.md 14-25) 그림 2장: 클리어 제목 · 문 밖 빛. 제목은 게임오버 제목 (11/16) 과 같은 방법 (크림 가운데 · 주황 테두리 · 진한 갈색 외곽선 · 위쪽 광택 · 그림자) + 별 · 반짝이.
> 🆕 (12/03 밤) 노션 「보스전 기획」 섀도우 (HANDOFF.md 29장) **임시** 그림 2장: 어둠 속 섀도우 눈 · 쓰러진 드론 X 눈. 아트가 진짜 이펙트를 보내면 바꿈 (HANDOFF.md 29-9). 환풍구 메시는 그림이 아니라 `claude_tools/build_shadow.py` 'mesh' (Geometry Script).
> 🆕 (12/04 새벽) 레이저가 닿은 바닥 효과 (HANDOFF.md 30-2) 그림 2장: 연기 덩어리 · 그을음. 드론 X 눈은 이제 그림이 아니라 드론 렌즈 머티리얼 (`M_Drone_EyeGlow`, 30-3) → `T_FX_DroneXEye` 는 안 씀
> 🆕 (12/06 새벽) 기획팀 보스방 **모델** GLB 4개 (벽 · 바닥 2 · 난간, HANDOFF.md 32장): 그림이 아니라 모델 손질 도구 `tools/boss_glb_prep.py` 만 여기에. 원본 GLB 는 사용자가 받은 것, 손질한 GLB 는 `Saved/BossAssets/glb_v1/` (git 아님)

## 폴더

| 폴더 | 내용 | 언리얼 |
|---|---|---|
| `textures/` | `T_UI_Item_Gear.png` (256×256, 왼쪽 위 아이템 칸 아이콘 — 금빛 톱니바퀴, 어두운 외곽선 + 부드러운 그림자), `T_FX_DizzyStar.png` (256×256, 기절 별 — 노랑 + 주황 테두리 + 흰 반짝임, 투명 배경) | `/Game/_Jelly/UI/Textures/T_UI_Item_Gear` (UI 설정: EditorIcon 압축, UI 그룹, 밉맵 없음), `/Game/_Jelly/FX/T_FX_DizzyStar` (밉맵 있음, `M_FX_DizzyStar` 가 씀) |
| `textures/` 🆕 4-5 | `T_UI_BossHP_Fill.png` (512×64, 체력바 막대 — 위 주황빛 빨강 → 아래 진한 빨강 + 위쪽 밝은 띠 + 옅은 사선 줄무늬), `T_UI_Drone_Icon.png` (256×128, 드론 정면을 잘라 냄 + 어두운 외곽선 + 그림자), `T_FX_HitBurst.png` (512×512, 만화 "팍!" 그림 — 흰 가운데 · 연노랑 · 노랑 · 주황 들쭉날쭉 테두리, 투명 배경) | `/Game/_Jelly/UI/Textures/T_UI_BossHP_Fill` · `T_UI_Drone_Icon` (UI 설정), `/Game/_Jelly/FX/T_FX_HitBurst` (밉맵 있음, `M_FX_HitBurst` 가 씀) |
| `capture/` | `gold_tilt_ldr.png` · `gold_tilt_hdr.png` (512×512) — 언리얼에서 `M_Boss_Part` 를 입힌 톱니바퀴를 18° 기울여 찍은 사진. LDR = 검은 배경 위 색, HDR 알파 = 1 − 가림 (잘라 내기용). 🆕 `drone_front_ldr.png` · `drone_front_hdr.png` (512×512) — 언리얼에서 `BP_Drone` 을 정면 조금 위에서 찍은 사진 (`claude_tools/boss45_icon_cap.py`) | — |
| `textures/` 🆕 4-6 | `T_UI_StageClear_Title.png` (1861×341, "스테이지 클리어!" 제목 + 별 4 · 반짝이 4, 투명 배경), `T_FX_ExitGlow.png` (256×512, 문 밖 빛 — 가운데 흰색 · 가장자리 따뜻한 색 · 옅은 세로 빛줄기) | `/Game/_Jelly/UI/Textures/GameOver/T_UI_StageClear_Title` (UI 설정), `/Game/_Jelly/FX/T_FX_ExitGlow` (`M_FX_ExitGlow` 가 씀) |
| `textures/` 🆕 섀도우 | `T_FX_ShadowEye.png` (128×128, 둥근 눈 빛 — 반지름 17 흰 가운데 → 40 까지 따뜻한 노랑 → 62 까지 옅은 빛, 알파), `T_FX_DroneXEye.png` (128×128, 만화 X — 밝은 빨강 굵기 19 + 진한 빨강 테두리 30, 둥근 끝, 투명 배경) | `/Game/_Jelly/FX/T_FX_ShadowEye` (`M_FX_ShadowEye` Additive), `/Game/_Jelly/FX/T_FX_DroneXEye` (`M_FX_DroneXEye` Translucent) |
| `textures/` 🆕 레이저 바닥 | `T_FX_SmokePuff.png` (256×256, 흰색 + 알파 = 가장자리가 흐트러진 부드러운 연기 덩어리, 연기 스프라이트용), `T_FX_Scorch.png` (256×256, 탄 갈색 + 알파 = 고르지 않은 그을음 + 튄 자국, 바닥에 눕힘) | `/Game/_Jelly/FX/T_FX_SmokePuff` · `T_FX_Scorch` (`build_boss_fx.py` 'tex') |
| `tools/` | `make_boss44_tex.py` (4-4 그림 2장을 만듦), 🆕 `make_boss45_tex.py` (4-5 그림 3장을 만듦), 🆕 `make_boss46_tex.py` (4-6 그림 2장을 만듦), 🆕 `make_impact_tex.py` (레이저 바닥 그림 2장을 만듦, numpy 필요), 🆕 `make_shadow_tex.py` (섀도우 그림 2장을 만듦) | — |

## 다시 만드는 법
1. (톱니바퀴 사진이 바뀌어야 할 때만) 에디터 파이썬 `claude_tools/boss44_part_material.py` → `Saved/ClaudeSurvey/b44/icon/gold_<front·tilt>_<ldr·hdr>.png` (Play 중 아님. 열린 레벨에 톱니바퀴와 빛을 잠깐 놓고 찍은 뒤 지움). 쓸 사진을 `capture/` 에 복사
2. 컴퓨터 파이썬 (Pillow): `python tools/make_boss44_tex.py capture textures`
   - 아이콘: HDR 알파로 잘라 냄 → 가장자리만 검은 배경이 섞인 것을 알파로 나눠 되돌림 → 색 1.9배 · 대비 1.12배 (빛나는 사진보다 진한 금색) → 214px로 맞춰 256 가운데 + 외곽선 · 그림자
   - 별: 다섯 꼭지 별을 4배 크기로 그려 줄임 (노랑 채움, 주황 테두리, 흰 반짝임)
3. 에디터 파이썬 `claude_tools/boss44_import_tex.py` (두 그림을 다시 가져옴, `M_FX_DizzyStar` 는 있으면 그대로)

## 쓰는 곳
- `T_UI_Item_Gear`: `WBP_BossItem` 의 `Icon` (104×104). 부품을 주우면 `ShowGot` 으로 튀어나오고, 던지거나 놓치면 `UseItem` 으로 줄어 사라짐
- `T_FX_DizzyStar`: `M_FX_DizzyStar` (Unlit · Translucent · 양면, Emissive = 그림 × `StarGlow` 2, Opacity = 그림 알파) → BP_BossArena `Star0` ~ `Star2` (Plane, 크기 0.7). 드론이 기절하면 머리 위에서 돎

## 🆕 4-5 다시 만드는 법
1. (드론 사진이 바뀌어야 할 때만) 에디터 파이썬 `claude_tools/boss45_icon_cap.py` → `Saved/ClaudeSurvey/b45/icon/drone_<front·tilt>_<ldr·hdr>.png` (Play 중 아님. 먼 곳에 임시 드론과 빛을 놓고 찍은 뒤 지움). 쓸 사진을 `capture/` 에 복사
2. 컴퓨터 파이썬 (Pillow): `python tools/make_boss45_tex.py textures capture`
   - 팍!: 13꼭지 들쭉날쭉 별 3겹 (주황 → 노랑 → 연노랑) + 흰 가운데 원을 4배 크기로 그려 줄임
   - 체력바 막대: 세로 그라데이션 + 위쪽 밝은 띠 + 옅은 사선 줄무늬
   - 드론 아이콘: HDR 알파로 잘라 냄 → 256×128 가운데 + 외곽선 · 그림자
3. 에디터 파이썬 `claude_tools/build_boss45.py` 의 `tex` 단계 (`py P={'steps':['tex']}; exec(…)`) — 세 그림을 다시 가져옴, `M_FX_HitBurst` 는 있으면 그대로 (빛 세기만 바꿀 땐 `fxglow` 단계)

## 🆕 4-5 쓰는 곳
- `T_UI_BossHP_Fill`: `WBP_BossHP` 의 `MainBar` (ProgressBar 채움 그림, 420×30). 뒤의 연노랑 `LagBar` 는 그림 없이 둥근 색 상자
- `T_UI_Drone_Icon`: `WBP_BossHP` 의 `Icon` (100×50, 체력바 오른쪽 칸)
- `T_FX_HitBurst`: `M_FX_HitBurst` (Unlit · Translucent · 양면 · Disable Depth Test, Emissive = 그림 × `HitGlow` 1.5, Opacity = 그림 알파) → BP_BossArena `HitBurst` (Plane). 펀치가 맞을 때 드론 얼굴 앞에서 0.22초 동안 커짐

## 🆕 4-6 다시 만드는 법
1. 컴퓨터 파이썬 (Pillow): `python tools/make_boss46_tex.py textures` — 글꼴은 `Docs/UI_Source/Home/fonts/NotoSansKR-Black-Subset.otf` (없으면 두 번째 인자로 Noto Sans KR / CJK Black 경로)
   - 제목: 230pt 글자를 외곽선 30 (그림자, 흐림 10) → 26 (진한 갈색) → 15 (주황 그라데이션) → 0 (크림 그라데이션) 순서로 겹치고 위쪽 47 % 에 흰 광택, 둘레에 별 4개 · 반짝이 4개, 글자 픽셀에 맞춰 자름
   - 문 밖 빛: 가운데가 1, 가장자리가 0 인 타원 값으로 따뜻한 주황 (255, 196, 120) → 거의 흰색 (255, 252, 240), 옅은 세로 빛줄기 + 흐림 2
2. 에디터 파이썬 `claude_tools/build_boss46.py` 의 `tex` 단계 (`py P={'steps':['tex']}; exec(…)`) — 두 그림을 다시 가져오고 `M_FX_ExitGlow` (Unlit, Emissive = 그림 × `Glow` 6) 를 만듦

## 🆕 4-6 쓰는 곳
- `T_UI_StageClear_Title`: `WBP_StageClear` 함수 `ApplyClear` 가 부모 (`WBP_GameOver`) 의 `Title` 그림을 이것으로 바꾸고 크기 1200×220
- `T_FX_ExitGlow`: `M_FX_ExitGlow` → BP_BossArena `DoorGlow` (Plane 1660×910, 문 바로 뒤). 문이 열리면 문 너머 빛으로 보임

## 🆕 섀도우 다시 만드는 법 (12/03 밤)
1. 컴퓨터 파이썬 (Pillow): `python tools/make_shadow_tex.py .` (이 폴더에서) → `textures/T_FX_ShadowEye.png` · `T_FX_DroneXEye.png`
   - 눈: 픽셀마다 가운데에서의 거리로 가운데 (반지름 17, 흰색) + 빛 (40 까지) + 옅은 빛 (62 까지) 을 더해 알파, 색은 흰 → 따뜻한 노랑
   - X: 4배 크기에 진한 빨강 굵은 줄 2개 + 둥근 끝을 먼저 다 그리고 밝은 빨강 줄을 위에 (테두리가 끝을 덮지 않게), 줄여서 저장
2. 에디터 파이썬 `claude_tools/build_shadow.py` 의 'tex' 단계 (`py exec(open(r'…/build_shadow.py',encoding='utf-8').read(), {'P': {'steps': ['tex']}})`) — 두 그림을 다시 가져오고 머티리얼 2개를 다시 만듦

## 🆕 섀도우 쓰는 곳
- `T_FX_ShadowEye`: `M_FX_ShadowEye` (Unlit · Additive · 양면, Emissive = 그림 × 알파 × `EyeColor` (1, 0.85, 0.45) × `EyeGlow` 4) → BP_BossArena `ShadowEyeL` · `ShadowEyeR` (Plane, 환풍구 철망 뒤). 크기 · 깜빡임은 `VentUpdate` (가로 `EyeSize` × `EyeWide`, 세로는 깜빡일 때 0.12배)
- `T_FX_DroneXEye`: `M_FX_DroneXEye` (Unlit · Translucent · 양면, Emissive = 그림 × `XGlow` 1.6, Opacity = 그림 알파) → BP_BossArena `XEyeL` · `XEyeR` (Plane). 드론이 쓰러지면 `XEyeCut` 이 드론 `Body` 의 두 눈 렌즈 앞 (`EyeL` / `EyeR` + `XEyeOff`) 에 붙임

## 🆕 레이저 바닥 그림 다시 만드는 법 (12/04 새벽)
1. 컴퓨터 파이썬 (Pillow + numpy): `python tools/make_impact_tex.py .` (이 폴더에서) → `textures/T_FX_SmokePuff.png` · `T_FX_Scorch.png`
   - 연기: 값 노이즈 여러 겹 (도메인 왜곡) 으로 구름 모양 → 가운데가 진하고 가장자리가 흐트러진 알파
   - 그을음: 고르지 않은 둥근 탄 자국 + 바깥으로 튄 줄무늬, 탄 갈색 → 알파
2. 에디터 파이썬 `claude_tools/build_boss_fx.py` 의 'tex' 단계 (`py exec(open(r'…/build_boss_fx.py',encoding='utf-8').read(), {'P': {'steps': ['tex']}})`) — 두 그림을 다시 가져옴 (압축 Default · sRGB). 머티리얼은 'mats'

## 🆕 레이저 바닥 그림 쓰는 곳
- `T_FX_SmokePuff`: `M_FX_ImpactSmoke` (Translucent, Emissive = Particle Color × 그림, Opacity = Particle 알파 × 그림 알파 → Depth Fade 60) → `NS_LaserImpact` 의 Smoke · `NS_PartDust` 의 Smoke
- `T_FX_Scorch`: `M_FX_ImpactScorch` (Translucent) → `NS_LaserImpact` 의 Scorch (바닥에 눕힌 4.2초 그을음)

## 🆕 보스방 모델 손질 (12/06 새벽, HANDOFF.md 32-3)
1. 컴퓨터 파이썬 (numpy · Pillow): `python3 -I tools/boss_glb_prep.py <BossBattle_*.glb 가 있는 폴더> <나갈 폴더>` (나갈 폴더 = 보통 `Saved/BossAssets/glb_v1`)
   - 받는 파일: `BossBattle_Wall.glb` · `BossBattle_StageDeck_1.glb` · `BossBattle_StageDeck_2.glb` · `BossBattle_Guardrail.glb`
   - 나오는 파일: `BossWall` (문짝 · 환풍구 덮개를 뺀 벽, 문 자리는 뚫린 구멍 + 문틀 옆면) · `BossWall_Leaf` (문짝, 기준점 = 경첩) · `BossWall_Louver` (환풍구 덮개, 기준점 = 윗변 경첩) · `BossDeck_1` · `BossDeck_2` · `BossGuardrail` + 숫자 `boss_glb_prep.json`
   - 축: 언리얼 glTF 가져오기 뒤 앞 = −X · 너비 = Y · 위 = Z 가 되게 바꿔 씀. 그림 크기: 벽 4096 / 2048 / 2048, 바닥 2048 / 1024 / 1024, 난간 1024
   - 문짝 · 덮개 상자는 파일 안 숫자 (문짝 `LX0 · LX1 · LY0`, 덮개 `VX0 · VX1 · VY0 · VY1` = 벽 너비 · 높이에 대한 비율) — 모델이 바뀌면 다시 재야 함
2. 에디터 파이썬 `claude_tools/import_boss_glb.py` (Play 중 아님) → `/Game/_Jelly/Props/BossBattle/<이름>/`
3. 에디터 파이썬 `claude_tools/build_bosswall.py` (L_Home 에서) → `BP_BossArena` 컴포넌트로 보스방에 놓기 (HANDOFF.md 32-4 ~ 32-6)

## 🆕 바람 공격 그림 다시 만드는 법 (12/06 새벽, HANDOFF.md 34-3)
1. 컴퓨터 파이썬 (Pillow + numpy): `python tools/make_wind_tex.py .` (이 폴더에서) → `textures/T_FX_WindStreak.png` · `T_FX_RotorBlur.png`
   - 바람 줄기 (128 × 512, 세로): 가운데가 부드러운 흰 몸통 + 가는 실 3개, 위는 짧게 · 아래는 길게 흐려짐. 세로인 까닭 = Niagara 에서 속도 방향으로 늘이는 스프라이트는 그림의 위아래를 속도 방향에 맞춤
   - 회전 원판 (512 × 512): 가운데 구멍 (허브가 보이게), 아주 옅은 고리 + 날개 두 개가 지나간 자국 + 가는 줄, 날개 끝 고리, 끝 바깥은 투명
2. 에디터 파이썬 `claude_tools/build_boss_wind.py` 의 'tex' 단계 (`{'P': {'steps': ['tex']}}`) — 두 그림을 다시 가져옴 (Default · sRGB · Clamp). 머티리얼은 'mats'

## 🆕 바람 공격 그림 쓰는 곳
- `T_FX_WindStreak`: `M_FX_WindStreak` (Translucent, 색 = 그림 × Particle Color × `Glow`) → `NS_BossWind_Rotor` 의 Streaks · `NS_BossWind_Dust` 의 Gusts
- `T_FX_RotorBlur`: `M_FX_RotorBlur` (Translucent, 투명 = 그림 알파 × `Blur` × `MaxAlpha`) → `BP_Drone` 의 `RotorBlur_FL/FR/BL/BR` (프로펠러 위 Plane, 바람 때만 `Blur` 1)

