# 라커룸 UI 원본 (`Docs/UI_Source/Locker`)

> 🆕 **2026-11-24 새 시안으로 다시 만듦 (지금 쓰는 것, HANDOFF.md 18-4)** — 시안 `Docs/UI_Source/Home/mockups_v2/n11_locker_locked.png` · `n12_locker_open.png`.
> 11/20 첫 라커룸 (시안 없이 홈 디자인으로 만든 것) 기록은 아래 "11/20 첫 라커룸" 에 그대로 둠. 그 그림 · 배치표 (`textures/` · `spec/`) 는 이제 안 씀.

## 새 라커룸 (11/24)

| 폴더 · 파일 | 내용 | 언리얼 |
|---|---|---|
| `textures_v2/` | 카드 얼굴 `T_UI_SkinHead_<Default·Cook·Explorer·Police·Sailor·Winter>` (475×384), 잠긴 카드 `T_UI_SkinGray_<5벌>`, 왼쪽 카드 `T_UI_CharHead_Bunny`, 실루엣 `T_UI_CharSil_Cat` · `Robot`, 카드 바탕 `T_UI_SkinCard_Navy`, 아이콘 `T_UI_Icon_Lock2` · `T_UI_Badge_Check` · `T_UI_Icon_Exit` · `T_UI_Icon_Toolbox` (+ `_meta_locker2.json`) | `/Game/_Jelly/Home/UI/Textures/` |
| `textures_v2/T_Locker_RoomBg.png` | 라커룸 방 그림 1920×1080. 🆕 (11/25) 디자이너가 보낸 깨끗한 라커룸 그림 + n12 바닥 표시 (어두운 원 · 밝은 테 · 금빛 고리 · 왕관) + 발 밑 그림자 — `Docs/UI_Source/Backdrops/tools/make_backdrops.py` 가 만듦 (HANDOFF.md 19장). 11/24 엔 n12 에서 UI · 시안 버니를 지우고 채운 그림 (버니 둘레가 흐릿했음) | `/Game/_Jelly/Home/Locker/T_Locker_RoomBg` (sRGB 끔) |
| `spec_v2/spec_WBP_Locker.json` | 배치표 (시안 좌표 1672×941, 요소 137개, 🆕 `scroll`) | `claude_tools/build_home_ui.py` 가 읽음 |
| `tools/make_locker2_tex.py` | 카드 그림 · 아이콘 만들기 | — |
| `tools/spec_locker2.py` | 배치표 + 미리 보기 (`open` · `locked` · `pick` · `try` · `scrolled`) | — |
| `tools/make_locker_bg.py` | 방 그림 만들기 (GrabCut → 흐림 채움, 바닥은 고리 안 · 밖 따로, 고리 띠 다시 그림, 발 밑 그림자). 🆕 11/25 부터 안 씀 — 다시 돌리지 마 (새 그림을 덮어씀) | — |

### 다시 만드는 순서
1. 카드 사진 (에디터, Play 아님, L_Home 열기): `claude_tools/skin_thumbs.py` 를 `P={'step':'begin'}` 한 번 → `P={'step':'shot','tag':'_card','w':1000,'h':920,'ss':1,'dist':760.0,'dir_yaw':138.0,'cz':232.0,'tz':240.0,'fov':28.0}` 여섯 번 → `Saved/ClaudeSurvey/skins/thumbs/thumb_<의상>_card_ldr/hdr.png`
2. `python3 tools/make_locker2_tex.py <thumbs 폴더> <출력 폴더>` (작업 폴더에 `n11_locker_locked.png` · `n12_locker_open.png` · 홈 `tools/uiextract.py`). 얼굴을 자르는 상자 `SKIN_BOX` · `CHAR_BOX` 는 위 카메라 값 기준 (바꾸면 같이 바꿀 것)
3. 🆕 (11/25 부터) 방 그림은 `Docs/UI_Source/Backdrops/tools/make_backdrops.py` (그 폴더 README). 예전: ~~`python3 tools/make_locker_bg.py n12_locker_open.png T_Locker_RoomBg.png`~~
4. `python3 tools/spec_locker2.py open` (+ 홈 `tools/uispec.py` · `x/m12.json` · `x/out/` 텍스처) → `add_tex_px.py` 로 그림 크기 넣어 `spec_v2/`
5. 언리얼 (Play 아님): `import_home_ui_assets.py` (`P={'tex_dir':'../Locker/textures_v2','do_font':False}`) → `claude_tools/locker2_backdrop.py` (`P={}`, 그림만 다시면 `P={'tex_only':True}` — 🆕 11/25 부터 그림만 다시는 `home_backdrops2.py` 의 `P={'steps':['tex','check'],'tex_only':['T_Locker_RoomBg']}`) → `claude_tools/locker2_prep.py` (처음 한 번: 위젯 · 그래프 비우기) → `build_home_ui.py` (`P={'only':['WBP_Locker'],'fresh':False,'spec_dir':r'C:/UnrealProjects/Capstone1_Project/Docs/UI_Source/Locker/spec_v2/'}`) → `claude_tools/build_locker2_logic.py` (`P={}`)

### 화면 구성 (`spec_locker2.py`)
- 왼쪽 위 `TitleBar` (주황 가방 + "라커룸"), 오른쪽 위 `Btn_Exit` ("나가기" → 홈)
- `CharPanel` "캐릭터": 버니 카드 (갈색 + 주황 테 + ✓), 고양이 · 로봇 (회색 실루엣 + 자물쇠, 누를 수 없음), 오른쪽 세로 막대는 그림뿐
- 가운데: 3D 버니 (`Home_Bunny`, 라커룸 카메라 `HomeCamLocker`) + 방 그림 (카메라 후처리) + `NamePlate` "버니 / Lv. 01"
- `SkinPanel` "스킨 선택": 가로 스크롤 `SkinScroll` 안에 카드 276×223 × 6 (위 기본 · 요리사 · 세일러 / 아래 탐험가 · 경찰 · 겨울, 2열이 보임) → 구분선 → `SkinLabel` "<이름> 스킨" → 버튼 셋 중 하나: `Btn_Equip` "장착하기" / `EquipOn` "장착 중" / `EquipLocked` 회색 "자물쇠 N일차 훈련 보상"
- 카드 묶음 (그래프가 켜고 끔): `Card<i>SelBg` (고른 카드 갈색) · `Card<i>Head` (얼굴) · `Card<i>Lock` (회색 + 자물쇠) · `Card<i>SelFrame` (주황 테) · `Card<i>Check` (✓)
- 의상 번호 = 보상 날: 1 요리사 3일 · 4 세일러 7일 · 2 탐험가 14일 · 3 경찰 21일 · 5 겨울 28일 (`WBP_Locker.RewardDays`, `BP_HomeManager.RewardOrder`)

---

## 11/20 첫 라커룸 (지금은 안 씀, 기록)

> 2026-11-20 Claude가 만듦 (자세한 기록은 `Docs/AI_Handoff/HANDOFF.md` 16장).
> 홈 화면(`Docs/UI_Source/Home`)과 같은 방식: 배치표(spec) → `build_home_ui.py` 가 UMG로 만듦. 시안이 따로 없어서 홈 화면 시안의 판·버튼·글자 모양을 그대로 써서 Claude가 디자인함.
> 언리얼 쪽: `/Game/_Jelly/Home/UI/WBP_Locker` (화면), 텍스처 12장은 홈 UI와 같은 `/Game/_Jelly/Home/UI/Textures/`

## 폴더

| 폴더 | 내용 | 언리얼 |
|---|---|---|
| `textures/` | `T_UI_Skin_<Default·Cook·Explorer·Police·Sailor·Winter>` 의상 카드 그림 6장 (512×512, 버니를 언리얼에서 찍어 배경을 뺀 것 + 파란 빛 + 바닥 그림자), 아이콘 6장 `T_UI_Icon_Lock`(자물쇠) · `CheckW`(체크) · `TurnL`/`TurnR`(돌리기) · `Locker_O`(주황 가방, 판 머리) · `Locker_M`(가방 흰 모양, 위 막대 주황 버튼 위에서 진하게 칠함) | `/Game/_Jelly/Home/UI/Textures/` |
| `spec/` | `spec_WBP_Locker.json` 배치표 (시안 좌표 1672×941) | `claude_tools/build_home_ui.py` 가 읽음 |
| `tools/` | `make_locker_tex.py` (카드 그림·아이콘), `spec_locker.py` (배치표 + 미리 보기), `locker_cam_solve.py` (라커룸 카메라 자리 계산) | — |
| `preview/` | 배치표를 카메라 그림 위에 그린 미리 보기 3장 (기본 / 요리사 고름 / 잠김 모습) | — |

## 화면 구성 (`spec_locker.py`)
- **위 막대**: 홈과 같음. 지금 화면인 `라커룸` 이 주황 버튼, `플레이` 는 글자만 (`Btn_TopPlay` 누르면 홈으로)
- **← 라커룸**: `Btn_Back` (홈으로)
- **왼쪽 정보 카드** `InfoPanel`: `선택한 의상` + 이름 + 얻는 곳(주황 테두리 알약) + 설명 두 줄. 의상마다 `Detail0~5` 묶음이 있고 고른 것 하나만 보임
- **가운데**: 3D 버니 (L_Home 의 `Home_Bunny` 를 라커룸 카메라 `HomeCamLocker` 로 봄) + 발 옆 돌리기 버튼 `Btn_TurnL` / `Btn_TurnR` (45°씩, 카드를 고르거나 착용하면 다시 정면)
- **오른쪽 판** `LockerPanel` (홈의 플레이 판과 같은 자리·모양): `내 의상` + `보유 N / 6`, 카드 3×2 (`Btn_Card0~5`), 아래 `착용하기`
  - 카드 한 장 = 버튼(남색 판) + 그림 + 이름 + `Card<i>Sel` 노란 테두리(고른 카드) + `Card<i>Badge` 주황 `✓ 착용 중` + `Card<i>Lock` 어둡게 + 자물쇠 + `잠김`
  - 아래 칸은 셋 중 하나만 보임: `Btn_Equip` 주황 `✓ 착용하기` / `EquipOn` 남색 + 주황 테두리 `✓ 착용 중` / `EquipLocked` 회색 `자물쇠 아직 잠겨 있는 의상이에요`

## 카드 그림 만드는 법
1. `claude_tools/skin_thumbs.py` (에디터, Play 아님): L_Home 의 `Home_Bunny` 에게 의상을 하나씩 입히고 (`Idle_V3` 0.5초 자세), 버니만 보이는 SceneCapture로 두 장씩 찍음 — `FinalColorLDR` (검은 배경 위 색) + `SceneColorHDR` (알파 = 1 - 가림) → `Saved/ClaudeSurvey/skins/thumbs/`. 끝나면 `SK_Bunny_V4` + 싸움 대기 자세로 되돌림
2. `tools/make_locker_tex.py <thumbs 폴더> <출력 폴더>`: 알파로 잘라 내고 (검은 배경 섞인 가장자리를 알파로 나눠 되돌림), 키 484px로 맞춰 512×512 가운데 아래에 놓고 파란 빛·그림자를 깔아 PNG
3. `claude_tools/import_home_ui_assets.py` 로 가져오기: `py P={'tex_dir':'../Locker/textures','do_font':False}; exec(...)` — 카드 그림 6장은 그 뒤 밉맵을 켬 (`TMGS_SIMPLE_AVERAGE`, 작게 그려도 매끄럽게)

## 고치는 법
- **글자·위치·색**: `tools/spec_locker.py` 고치고 `python spec_locker.py default` (→ `x/spec_WBP_Locker.json` + 미리 보기) → 그림 크기(`tex_px`)를 넣어 `spec/` 에 저장 → `build_home_ui.py` 를 `P={'only':['WBP_Locker'],'fresh':False,'spec_dir':r'C:/UnrealProjects/Capstone1_Project/Docs/UI_Source/Locker/spec/'}` 로 (fresh=True는 그래프까지 지움 — 그러면 `build_home_logic.py` 의 `locker` 단계를 다시 돌릴 것)
- **의상 이름·설명·얻는 곳**: `spec_locker.py` 맨 위 `SKINS` 표 (지금 얻는 곳은 임시: 요리사·경찰·겨울 = 훈련소 퀘스트, 탐험가·세일러 = 스테이지 클리어)
- **카드 그림 다시**: 1~3 순서. 버니 자세는 `skin_thumbs.py` 의 `anim` / `t`, 크기는 `make_locker_tex.py` 의 `body_h` / `feet_y`
- `spec_locker.py` · `make_locker_tex.py` 는 홈 도구 `Docs/UI_Source/Home/tools/uispec.py` · `spec_home.py` 와 홈 텍스처(`x/out/`)를 같이 씀 → 작업 폴더에 둘 다 복사해서 돌릴 것 (Home README "도구 다시 돌리기")

## 🆕 섀도우 (12/08, HANDOFF.md 41-5)
- 캐릭터 판 2번째 칸 (전 회색 고양이 `CatSil` · `CatLock`, 지금 숨김) = 섀도우: `ShadowCardHead` (`T_UI_CharHead_Shadow` 295×326) · 이름 띠 `ShadowCardStrip` + `ShadowCardName` "섀도우" · 작은 자물쇠 `ShadowCardLock` · 주황 테 `ShadowCardFrame` (변수) · 투명 버튼 `Btn_CharBunny` / `Btn_CharShadow`
- 스킨 판: `ShadowSkin` 묶음 (변수, 처음엔 숨김) = 남색 카드 + 갈색 고른 칸 + `T_UI_SkinHead_Shadow` (475×384) + "기본" 띠 + 주황 테, 첫 카드 자리
- `BunnyCardFrame` · `NameText` · `LevelText` 는 변수 (그래프가 "섀도우 / 곧 공개" 로 바꿈)
- 배치표에 더하기: `python3 tools/spec_locker_shadow.py spec_v2/spec_WBP_Locker.json` (다시 돌려도 됨) → `claude_tools/build_home_ui.py` (`only` WBP_Locker, `spec_dir` = `spec_v2/`) → `claude_tools/build_locker_shadow.py` 'locker'
- 그림: `claude_tools/build_locker_shadow.py` 'thumb' (L_Home `Home_Shadow` 를 스킨 카드와 같은 카메라로) → `python3 tools/make_shadow_tex.py <사진 폴더> <출력 폴더>` → `textures_v2/` → 'tex' 단계로 가져오기
