# 훈련소 UI 원본 (`Docs/UI_Source/Training`)

> 2026-11-24 Claude가 만듦 (HANDOFF.md 18-5). 시안 `Docs/UI_Source/Home/mockups_v2/n04_setup.png` (운동 추가 닫힘) · `n05_setup_add.png` (열림).
> 언리얼 쪽: `/Game/_Jelly/Home/UI/WBP_TrainingSetup` (화면), 그림 4장은 홈 UI와 같은 `/Game/_Jelly/Home/UI/Textures/`, 운동 목록 · 오늘의 훈련은 `BP_HomeManager`.
> 🆕 5단계 (11/24 저녁, HANDOFF.md 18-6): 훈련 중 `n06_hud.png` · 일시정지 `n07_pause.png` → `/Game/_Jelly/Home/UI/WBP_TrainingHUD`, 체육관 배경 `/Game/_Jelly/Home/Training/` (`T_Gym_TrainBg` · `MI_Home_GymBackdrop`). 🆕 6단계 (11/24 밤, HANDOFF.md 18-7): 훈련 완료 `n08_complete.png` → `/Game/_Jelly/Home/UI/WBP_TrainComplete` + 배경 `/Game/_Jelly/Home/Training/` (`T_Gym_DoneBg` · `MI_Home_DoneBackdrop`), 훈련 기록 `n09_record.png` → `WBP_RecordPopup`, 훈련 보상 `n10_reward.png` → `WBP_RewardPopup`, 훈련소 설정 오른쪽 위 선물 · 달력 버튼.
> 🆕 **11/25 저녁 (HANDOFF.md 19장) 배경 그림 3장이 바뀜**: `textures/T_UI_Gym_SetupBg.png` · `T_Gym_TrainBg.png` · `T_Gym_DoneBg.png` 은 이제 디자이너가 보낸 새 밝은 체육관 그림 (`Docs/UI_Source/Backdrops/src/gym_plate.png`) 으로 `Docs/UI_Source/Backdrops/tools/make_backdrops.py` 가 만든 1920×1080 (설정 그림도). 아래 `make_gym_setup_bg.py` · `make_gym_train_bg.py` · `make_gym_done_bg.py` 와 그 순서는 11/24 시안 그림을 만들던 기록 — **다시 돌리지 마** (새 그림을 덮어씀)
> Play 화면과 시안을 나란히 둔 그림: `Docs/AI_Handoff/images/setup_compare.jpg` · 🆕 `train_compare_n06.jpg` · `train_compare_n07.jpg` · `train_states.jpg` (카메라 칸 가림) · 🆕 `done_compare_n08.jpg` · `record_compare_n09.jpg` · `reward_compare_n10.jpg` · `done_states.jpg`

## 폴더

| 폴더 · 파일 | 내용 | 언리얼 |
|---|---|---|
| `textures/` | `T_UI_Gym_SetupBg` (1672×941 체육관 배경, n04 · n05 의 같은 배경에서 판 자리를 채움) · `T_UI_SetupPanel9` (큰 판 9-slice, 위가 밝은 그라데이션 + 테두리) · `T_UI_PanelShadow` (판 그림자 9-slice) · `T_UI_Ex_JumpSquat` (점프 스쿼트 그림) + `_meta_training.json` | `/Game/_Jelly/Home/UI/Textures/` |
| `spec/spec_WBP_TrainingSetup.json` | 배치표 (시안 좌표 1672×941, 요소 123개) | `claude_tools/build_home_ui.py` 가 읽음 |
| `tools/measure45.py` · `m45.json` | n04 · n05 글자의 잉크 상자를 재서 Noto Sans KR 크기 · 자리를 찾음 (홈 `textmeasure.py` 를 씀) | — |
| `tools/ring_fit.py` · `make_gym_setup_bg.py` | 바닥 주황 고리를 타원으로 맞춤 → 배경 그림 채우기 (고리 지우기 → 줄마다 잇기 → 라플라스 보정 → 고리 다시 그림 → 이음매 흐림) | — |
| `tools/make_setup_tex.py` · `make_jumpsquat_icon.py` | 판 · 그림자 9-slice, 점프 스쿼트 그림 | — |
| `tools/spec_training2.py` | 배치표 + 미리 보기 (`closed` · `open` · `open6`) | — |
| `preview/` | 미리 보기 3장 (위 = 시안, 아래 = 배치표를 그린 것): 닫힘 · 열림 · 6개 (막대 + "최대 6개") | — |
| 🆕 `textures/T_Gym_TrainBg.png` | (5단계) 훈련 화면 체육관 1920×1080: n06 에서 UI 판 · 시안 버니를 지우고 채움 (벽판 이음매 · 리벳 격자 다시 그림, 바닥 줄 잇기 + 라플라스 보정, 고리 다시, 버니 발 그림자), 오른쪽 카메라 칸 자리는 n07 을 밝게 되돌림 | `/Game/_Jelly/Home/Training/T_Gym_TrainBg` (`claude_tools/train_backdrop.py`) |
| 🆕 `textures/` HUD 그림 11장 | (5단계) `T_UI_Icon_Camera_O` · `T_UI_Icon_Home_O` · `T_UI_Icon_ChevUp` · `T_UI_Icon_ChevDown` · `T_UI_Icon_CheckG` · `T_UI_Icon_Warn` · `T_UI_ExSq_Squat` · `JumpSquat` · `Lunge` · `Oblique` · `WideSquat` (운동 그림을 정사각 128×128 안에 줄 높이대로) + `_meta_training.json` 에 항목 | `/Game/_Jelly/Home/UI/Textures/` |
| 🆕 `spec/spec_WBP_TrainingHUD.json` | (5단계) 훈련 HUD 배치표 (요소 146개, 처음 상태 = 스쿼트 1 / 4, 카메라 펼침) | `build_home_ui.py` 가 읽음 |
| 🆕 `tools/make_gym_train_bg.py` · `check_gym_bg.py` | (5단계) 체육관 배경 만들기 · 검사 (UI 색이 남았는지, 채운 곳 이음매 밝기 차 < 12, 크기) | — |
| 🆕 `tools/measure67.py` · `m67.json` · `icons67.json` | (5단계) n06 · n07 글자 · 아이콘 잉크 상자 재기 | — |
| 🆕 `tools/make_hud_tex.py` | (5단계) HUD 그림 11장 (8배로 그려 줄임) | — |
| 🆕 `tools/spec_training_hud.py` | (5단계) 배치표 + 미리 보기 (`build` · `n06` · `n07` · `six`) + 시안 UI 칸 점수 | — |
| 🆕 `preview/` 4장 더 | (5단계) `prev_train_bg.jpg` (배경 + 시안 UI 자리 선) · `prev_hud_n06` · `prev_hud_n07` · `prev_hud_six.jpg` | — |
| 🆕 `textures/T_Gym_DoneBg.png` | (6단계) 훈련 완료 화면 체육관 1920×1080: n08 에서 제목 · 판 · 시안 버니 (+ 그림자) 를 지우고 채움 — 들보는 줄마다 잇기, 바닥은 라플라스 (줄 잇기로 만든 안내 위), 버니 뒤 벽은 벽 밝기 막 (판 · 이음매 따로) + 결, 고리는 시안에서 잰 띠로 다시, 창문은 그대로 두고 귀에 가린 창틀만 다시 | `/Game/_Jelly/Home/Training/T_Gym_DoneBg` (`claude_tools/done_backdrop.py`) |
| 🆕 `textures/` 완료 · 기록 · 보상 그림 17장 | (6단계) `T_UI_Done_Check` · `Flame` · `Clock` · `HomeDark` (n08 에서 잘라 냄) · `T_UI_Rec_Close` (X, 37×37) · `T_UI_Rwd_Stamp` (버니 도장 110×110, n10 1일 칸) · `T_UI_Rwd_GiftW` (흰 선물 119×115, 그래프가 주황 / 회청 위젯으로 씀) · `T_UI_RwdCard_<Cook · Explorer · Police · Sailor · Winter>` (384×384, 라커룸 의상 그림 `Docs/UI_Source/Locker/textures/T_UI_Skin_*.png` 의 파란 바탕을 지운 것) · `T_UI_RwdBlur_<5벌>` (같은 것을 흐리게 = 잠긴 보상) + `_meta_training.json` 에 항목 | `/Game/_Jelly/Home/UI/Textures/` |
| 🆕 `textures/` 사이드 런지 · 크로스 크런치 그림 4장 | (12/07, HANDOFF.md 40장) `T_UI_Ex_SideLunge` (105 × 106) · `T_UI_Ex_CrossCrunch` (60 × 114) (운동 추가 줄) · `T_UI_ExSq_SideLunge` · `T_UI_ExSq_CrossCrunch` (128 × 128, 훈련 중 운동 순서 줄). 팀 픽토그램으로 만듦 → 도구는 `Docs/UI_Source/GameHUD/tools/make_team_move_icons.py` (이 폴더 도구 아님) |
| 🆕 `spec/spec_WBP_TrainComplete.json` · `spec_WBP_RecordPopup.json` · `spec_WBP_RewardPopup.json` | (6단계) 배치표 (요소 56 · 306 · 73개). 처음 상태 = 시안 (완료: 추천 루틴 4줄 · 띠 숨김 / 기록: 2026년 11월 20일 / 보상: 2일). 🆕 `spec_WBP_TrainingSetup.json` 에 `TopRight` (선물 · 달력, HUD 와 같은 모양, "← 훈련소" 줄 높이) | `build_home_ui.py` 가 읽음 |
| 🆕 `tools/make_gym_done_bg.py` · `check_done_bg.py` | (6단계) 완료 배경 만들기 · 검사 (UI 색 0 px, 버니 색 < 40 px, 채운 곳 이음매 밝기 차 < 12 — 고리 띠 · 실제 물건 가장자리는 빼고, 크기) | — |
| 🆕 `tools/make_done_tex.py` · `make_record_tex.py` · `make_reward_tex.py` | (6단계) 완료 아이콘 4장 · X · 도장 · 선물 · 보상 카드 그림 (`make_reward_tex.py <라커룸 textures 폴더>`) | — |
| 🆕 `tools/measure08.py` · `measure09.py` · `measure10.py` + `m08.json` · `m09.json` · `m10.json` | (6단계) n08 · n09 · n10 글자 · 아이콘 잉크 상자 재기 | — |
| 🆕 `tools/spec_training_done.py` · `spec_training_record.py` · `spec_training_reward.py` | (6단계) 배치표 + 미리 보기 + 시안 UI 칸 점수 (`build` · 시안 이름 · `empty` = 실패해야 함 · `six` · `band` · `got`) | — |
| 🆕 `preview/` 4장 더 | (6단계) `prev_done_bg.jpg` (위 n08, 아래 채운 배경) · `prev_done_n08` · `prev_record_n09` · `prev_reward_n10.jpg` (위 시안, 아래 배치표를 그린 것) | — |

## 다시 만드는 순서
1. 작업 폴더 하나에: 홈 도구 `Docs/UI_Source/Home/tools/` 의 `uispec.py` · `textmeasure.py` · `add_tex_px.py`, 이 폴더 `tools/` 전부, 시안 `n04_setup.png` · `n05_setup_add.png`, `x/out/` 에 그림 (홈 `textures/` · `textures_v2/`, 라커룸 `textures_v2/T_UI_Icon_Lock2.png`, 이 폴더 `textures/`) + `x/out/_meta.json` (홈 `textures/_meta.json` 에 이 폴더 `_meta_training.json` 항목을 더한 것), `x/m45.json` (= `tools/m45.json`)
2. 글자 다시 재기 (필요할 때만): `python3 measure45.py` → `x/m45.json`
3. 그림: `python3 ring_fit.py` (→ `ring_ellipse.npy`) → `python3 make_gym_setup_bg.py` → `python3 make_setup_tex.py` → `python3 make_jumpsquat_icon.py` (모두 작업 폴더에 PNG) → `textures/` 와 `x/out/` 에 복사
4. 배치표: `python3 spec_training2.py closed` (→ `x/spec_WBP_TrainingSetup.json` + `x/prev_setup_closed.png`, `open` · `open6` 은 미리 보기만) → `python3 add_tex_px.py x/ spec/` (그림 크기 `tex_px` 넣기) → `spec/` 에 복사
5. 언리얼 (Play 아님, L_Home 열기):
   - `py P={'tex_dir':'../Training/textures','do_font':False}; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/import_home_ui_assets.py',encoding='utf-8').read())`
   - (처음 한 번) `claude_tools/setup2_prep.py` — `WBP_TrainingSetup` 의 그래프 · 위젯을 비움
   - `py P={'only':['WBP_TrainingSetup'],'fresh':False,'spec_dir':r'C:/UnrealProjects/Capstone1_Project/Docs/UI_Source/Training/spec/'}; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_home_ui.py',encoding='utf-8').read())`
   - `claude_tools/build_setup2_logic.py` (`P={}` = `mgr` · `setup` · `level`. 그래프 · 함수는 지우고 다시 만듦, L_Home 은 Save Current Level)
   - 확인: `claude_tools/pie_setup_test.py` (claude_tools README)

## 🆕 5단계 다시 만드는 순서 (훈련 중 n06 · n07)
1. 작업 폴더에: 위 1번 홈 도구 + 이 폴더 `tools/` 의 5단계 것, 시안 `n06_hud.png` · `n07_pause.png`, 빈 `x/`
2. 배경: `python3 make_gym_train_bg.py` (→ `T_Gym_TrainBg.png` · `x/gym_train_bg_1672.png` · `x/fill_mask.npy`) → `python3 check_gym_bg.py T_Gym_TrainBg.png x/fill_mask.npy` (CHECK PASS) → `textures/`
3. 그림 · 배치표: `python3 measure67.py` (필요할 때만) → `python3 make_hud_tex.py` → `textures/` · `x/out/` → `python3 spec_training_hud.py build` (→ `x/spec_WBP_TrainingHUD.json`, `n06` · `n07` · `six` 는 미리 보기 + 점수) → `python3 add_tex_px.py x/ spec/`
4. 언리얼 (Play 아님, L_Home): 그림 가져오기 (위 5번 첫 줄) → `claude_tools/train_backdrop.py` → (처음 한 번) `claude_tools/hud2_prep.py` → `build_home_ui.py` (`P={'only':['WBP_TrainingHUD'],'fresh':False,'spec_dir':…Training/spec/}`) → `claude_tools/build_train_logic.py` (`P={}` = `mgr` · `hud` · `level` · `check`, 마지막 줄 `CHECK PASS`)
5. 확인: `claude_tools/pie_train_test.py` (`full` · `pause` · `home` · `six` · `port`, claude_tools README)

## 🆕 6단계 다시 만드는 순서 (완료 n08 · 기록 n09 · 보상 n10)
1. 작업 폴더에: 위 1번 홈 도구 + 이 폴더 `tools/` 의 6단계 것, 시안 `n08_complete.png` · `n09_record.png` · `n10_reward.png`, `x/out/` 그림 + `_meta.json` (위 1번처럼, 라커룸 `T_UI_Icon_Lock2` 도), `x/m08.json` · `m09.json` · `m10.json`
2. 배경: `python3 make_gym_done_bg.py` (→ `T_Gym_DoneBg.png` · `x/gym_done_bg_1672.png` · `x/done_fill_mask.npy`) → `python3 check_done_bg.py T_Gym_DoneBg.png` (PASS, 시안 `n08_complete.png` 은 FAIL) → `textures/`
3. 그림: `python3 make_done_tex.py` · `python3 make_record_tex.py` · `python3 make_reward_tex.py <Docs/UI_Source/Locker/textures/>` → `textures/` · `x/out/`
4. 배치표: `python3 spec_training_done.py build` · `spec_training_record.py build` · `spec_training_reward.py build` (시안 이름 · `empty` 는 미리 보기 + 점수) → `python3 add_tex_px.py x/ spec/`. 설정 버튼은 `spec_training2.py closed` (위 순서 4)
5. 언리얼 (Play 아님, L_Home): 그림 가져오기 (`import_home_ui_assets.py`, `P={'tex_dir':'../Training/textures','only_tex':[…],'do_font':False}`) → `claude_tools/done_backdrop.py` → (처음 한 번) `claude_tools/popup_prep.py` (`POPUP='WBP_RecordPopup'`, `'WBP_RewardPopup'`) → `build_home_ui.py` (`P={'only':['WBP_TrainComplete','WBP_RecordPopup','WBP_RewardPopup','WBP_TrainingSetup'],'fresh':False,'spec_dir':…Training/spec/}`) → `claude_tools/build_train_record.py` (`P={}`, 마지막 줄 `CHECK PASS`). `build_train_logic.py` · `build_setup2_logic.py` 를 다시 돌렸으면 그 뒤에 `build_train_record.py` 를 꼭 다시
6. 확인: `claude_tools/pie_train_test.py` (`rec` · `twice` · `quit` · `recpop` · `reward` · `setupbtn` · `fresh` · `band` · `band_k` · `months` · `done6`, 앞뒤로 `save_guard.py`)

## 🆕 완료 · 기록 · 보상 화면 구성
- `WBP_TrainComplete` (`spec_training_done.py`): 왼쪽 위 "훈련소" · 오른쪽 판 (769 ~ 1636 × 35 ~ 893 시안 px) = ✓ "훈련 완료!" · 🔥 "예상 소모 칼로리" `KcalText` (오른쪽 맞춤) kcal │ 🕒 "총 운동 시간" `TimeText` · 선 · "운동 기록" + 띠 `NewSkinBand` (`NewSkinText`) · `RowScroll` 안 `Row0` ~ `Row5` (4줄 보임, 5줄부터 막대) · 주황 "홈 화면으로" `Btn_Home`
- `WBP_RecordPopup` (`spec_training_record.py`): `Blur` + `Dim` (block) · 판 (150 ~ 1522 × 131 ~ 804) = 달력 머리 · `Btn_X`, 왼쪽 달력 상자 (‹ `Btn_Prev` · `MonthText` · › `Btn_Next`, 요일 줄, 칸 `Day0` ~ `Day41` = 버튼 + `Sel` (주황 원) · `Num` · `NumSel` · `Dot`, 주 선 `Line1` ~ `Line5`), 오른쪽 `DayTitle` · 합계 상자 (`SumTime` · `SumKcal`) · `CountText` · `EmptyText` · `SessScroll` 안 `Sess0` ~ `Sess7` (시각 · 분 · 글 (440 px 에서 두 줄) · kcal)
- `WBP_RewardPopup` (`spec_training_reward.py`): `Blur` + `Dim` (block) · 판 (기록과 같은 자리) = 선물 아이콘 + "훈련 보상" · `Btn_X`, 카드 `Card0` · `Card1` (바탕 · `Pic` · `Title` · `Lock` / `Got`), 7칸 줄 (x 272 + 188k, y 658): `Line<k>Off` (회색 4 px) / `Line<k>On` (주황 8 px) · `Small<k>` (작은 고리) · `Big<k>` (큰 고리) · `GiftO<k>` / `GiftG<k>` · `Stamp<k>` · `Label<k>`

## 화면 구성 (`spec_training2.py`)
- `Bg` 화면 전체 체육관 그림 · 왼쪽 위 `Btn_Back` "← 훈련소" (홈 훈련소 탭으로)
- `RoutinePanel` "오늘의 훈련 / 추천 루틴" (n04 가운데 자리): `RoutineScroll` (세로, 4줄 보임, 5줄부터 8 px 막대) 안 `Row0` ~ `Row5` = ≡ (`Btn_Row<k>Up`, 한 칸 위로) · 이름 · 횟수 · − (`Btn_Row<k>Remove`, 추천 4개는 흐리게 + 꺼짐), "+ 운동 추가" (`Btn_AddExercise`, 열기 · 닫기), 주황 "▶ 훈련 시작" (`Btn_StartTraining`)
- `AddPanel` "운동 추가" (n05 오른쪽 자리, `RoutinePanel` 아래 층): 캐릭터 탭 (버니 주황 · 곰 · 소녀 · 로봇 = 작은 자물쇠, 버튼 아님), "버니와 함께하는 운동 [하체]", `ExScroll` (3줄 보임) 안 `Btn_Ex0` ~ `Btn_Ex3` = 스쿼트 · 와이드 스쿼트 · 런지 · 점프 스쿼트 (줄 전체 버튼, 마우스를 올리면 갈색 + 주황 테, ⊕ 주황), `FullNote` "오늘의 훈련은 최대 6개까지 넣을 수 있어요"
- 운동 추가를 열면 `RoutinePanel` 이 376 시안 px 왼쪽으로 미끄러지고 (n05 자리) `AddPanel` 이 70 px 오른쪽에서 나타남 (`SlideT`, 0.25초쯤)
- 판 모양: 그림자 9-slice (판보다 20.4 px 크게, 5 px 아래) + 판 9-slice (`rad` 27.87 = 텍스처 모서리 32 px)

## 🆕 훈련 중 화면 구성 (`spec_training_hud.py`)
- 왼쪽 위 "훈련소" · 가운데 위 "오늘의 훈련 │ i / N" + 칸 `Seg0` ~ `Seg5` (그래프가 N 칸을 868 ~ 1093 시안 px 안에 늘어놓음, 끝낸 것 · 지금 = 주황) · 오른쪽 위 `Btn_Pause` · `Btn_Gift` · `Btn_Calendar`
- 운동 배너: 운동마다 묶음 `BannerEx0` ~ `4` (그림 · 이름 · 부위 알약) + `BannerCount` · `BannerTarget`, 그 아래 `SidePill` (오블리크 왼 · 오 / 런지 N 키)
- 왼쪽 "운동 순서": `Row0` ~ `Row5` (지금 = 갈색 + 주황 테, 끝냄 = 연두 체크 + 60 %), `OrderPanelBg` 높이 = 줄 수
- 오른쪽 "내 자세 보기": 펼침 `CamOpen` (`CamView` = `WBP_CameraView` 3:4) / 접힘 `CamClosed` (알약), 두 상태 모두 n07 폭
- 아래: 알림 `ToastGood` (연두) · `ToastWarn` (주황), 자막 "버니 │ …"
- `PausePopup`: 어두운 막 + "‖ 일시정지" · 계속하기 · 홈 화면으로

## 고치는 법
- 운동 목록 (이름 · 횟수 · 그림 · 부위): `BP_HomeManager` 의 `ExNames` · `ExCounts` · `ExReps` · `ExTags` · `ExIcons` (번호 = 운동 번호, L_Home 인스턴스 값도 같이) — 도구로는 `build_setup2_logic.py` 맨 위 `EX_*` + `spec_training2.py` 의 `CAT`
- 운동 추가 목록: `WBP_TrainingSetup.AddIds` (기본 [0, 4, 2, 1]) + `spec_training2.py` 의 `ADD_IDS` (줄 그림 · 글자는 배치표에 박혀 있음)
- 추천 루틴 · 최대 개수: `BP_HomeManager.BaseRoutine` · `MaxRoutine`. 줄 칸이 6개라 7개 이상이면 `spec_training2.py` 의 `range(6)` · `build_setup2_logic.py` 의 `LIST_HEIGHTS` · `Refresh` 의 Last Index 5 를 같이 늘릴 것
- 미끄러지는 빠르기: `build_setup2_logic.py` 의 `FInterp To` Interp Speed 12, 거리 `SLIDE_X`
- 🆕 훈련 중 세는 법 · 시범 애니 · 대사: `BP_HomeManager` 의 `ExKinds` · `ExAnims` · `ExCues` (L_Home 인스턴스 값도) — 도구로는 `build_train_logic.py` 맨 위 `EX_*`. 알림 · 대사 문구 · 2초 / 3초 / 8초는 같은 파일 위쪽 상수
- 🆕 HUD 칸 · 줄 자리: `spec_training_hud.py` 의 `SEG_*` · `ROW_*` · `ORDER_*` 를 바꾸면 `build_train_logic.py` 의 `Refresh` 계산 (344 · 225 · 8 · 17 · 21 · 162 · 78.67 · 389.5) 도 같이
- 🆕 운동별 kcal · 보상 날 · 의상 이름 · 완료 버니 방향 · 만세 뒤 애니: `BP_HomeManager` 의 `ExKcal` · `RewardDays` · `SkinNames` · `DoneYaw` · `DoneLoop` (L_Home 인스턴스 값도) — 도구로는 `build_train_record.py` 맨 위 `EX_KCAL` · `REWARD_DAYS` · `SKIN_NAMES` · `DONE_YAW` · `DONE_LOOP` 를 바꾸고 `level` 단계. 보상 날을 바꾸면 라커룸 잠긴 카드 글 ("N일차 훈련 보상") 도 같이
- 🆕 기록 달력 줄 간격 · 칸 자리: `spec_training_record.py` 의 `GX0` · `GY0` · `CW` · `P5` · `P6` 와 `build_train_record.py` 의 같은 이름 상수를 같이. 보상 7칸 자리: `spec_training_reward.py` 의 `CX0` · `CPITCH` · `CY`
