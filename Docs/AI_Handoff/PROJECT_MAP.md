# 프로젝트 지도 (PROJECT_MAP)

> 2026-11-06 기준으로 프로젝트 폴더(데스크탑 `C:\UnrealProjects\Capstone1_Project` / 노트북 `D:\UnrealProjects\Capstone1_Project`, 내용은 같음) 안에 실제로 들어 있는 것들의 목록.
> 🆕 2026-11-12: Docs 목록, BP 목록(BP_ObliquePracticeZone), `Tools/vision`(트위스트·requirements)만 갱신함. 3-4장 에셋 이름 목록은 11/6 기준 그대로야 (11/8 병합으로 늘어난 `_Jelly/Props` 새 소품은 아직 안 들어 있음).
> 🆕 2026-11-13: BP 목록(BP_TutorialEndZone), 위젯 목록(WBP_TutorialStart / WBP_TutorialClear), `_Jelly/UI/Textures/TutorialFlow`, `Docs/UI_Source/TutorialFlow` 추가. 실패 연출(WBP_DamageFlash, CS_ChallengeFail, `FailFX` 폴더 2곳)도 추가.
> 🆕 **2026-11-17 (새 계정 이전 준비)**: 2장 맵, 3장 폴더·BP·위젯 표, **3-4 에셋 이름 전체를 에디터 에셋 레지스트리로 다시 뽑음**(`claude_tools/list_assets.py`), 4장 플러그인(카메라 C++ 추가, 옛 코드 표시), 5장 `Tools/vision`(camfeed, 허리 돌리기·점프 스쿼트 상수), 7장 다시 확인하는 법 갱신.
> 🆕 2026-11-17 밤: 보스전 1~3단계 — `WBP_SpeechBubble`, 🆕 `BP_BossArena` · `WBP_DroneTalk` · `M_Drone_EyeGlow` 추가, L_MainStage 보스 공터·등장 연출, `Docs/AI_Handoff/images/` 그림
> 🆕 2026-11-18 새벽: 말풍선 → 영화 자막 — `T_UI_SubtitleShade`, `Docs/UI_Source/Subtitle/` 추가, `WBP_SpeechBubble` · `WBP_DroneTalk` 은 안 쓰임
> 🆕 2026-11-18 오후: HideLine 버그 수정 (WBP_Subtitle) — `claude_tools/pie_trackok_test.py`, `images/hideline_check.jpg` 추가
> 🆕 2026-11-18 오후: 4단계-1 보스전 입력 — BP_GameManager(`BossActive`, `BossArena`, `DebugJumpToBoss`, B 키) · BP_BossArena(`BossStretch`, `BossSquatDown/Up`, `BossJumpSquat`), `claude_tools/pie_boss_input_test.py`, `images/boss_input_check.jpg` 추가
> 🆕 2026-11-18 오후: 4-1 다듬기 — Cam_Boss 위치, BP_BossArena(`StartDodge`, `Dodging`), BP_Bunny(`LaneConstSpeed`, `PlayScared`), `claude_tools/pie_boss_polish_test.py` · `pie_cam_candidates.py` · `move_cam_boss.py`, `images/boss_polish_check.jpg` · `boss_cam_candidates.jpg` 추가
> 🆕 2026-11-18 저녁: 4-2 드론 바람 공격 — BP_BossArena(`StartWind` · `WindUpdate` · `WindSuccess` · `WindFail` · `NextAttack` · `PlayBlown` · `PlayStand`), BP_Player(`BossDamage`), WBP_Subtitle(`SetHoldBar`), `claude_tools/pie_boss_wind_test.py` · `pie_boss_gameover_test.py`, `images/boss_wind_check.jpg` 추가
> 🆕 2026-11-18 밤: 바람에 밀리기 + 믹사모 새 버니 변환 — BP_BossArena(`BunnyPush`, `ReturnHome`), `/Game/_SourceArt/BunnyMix/` (`SK_BunnyMix`, `Boss_WindBack`), `/Game/_Jelly/Anims/IK_BunnyMix` · `RTG_BunnyMixV3`, `bunny_v3/Anims/Boss_WindBack_V3`, `claude_tools/pie_boss_push_test.py` · `mixamo_import_boss.py` · `fbx_inplace.py` · `pie_mix_preview.py`, `images/boss_push_check.jpg` · `mixamo_windback_preview.jpg` 추가. 🆕 믹사모 1번 손질: `claude_tools/mixamo_prepare.py` · `fbx_fix_twist.py` · `flip_probe.py` · `knee_probe.py` · `pie_mix_frames.py`, `images/mixamo_leg_flip_fix.jpg` 추가, 받은 FBX 손질본은 `Saved/ClaudeSurvey/s4/mixready/`
> 🆕 2026-11-18 밤 (2): 믹사모 2~14번 + 보스전에 끼우기 — BP_BossArena(`PlayKnockDown`, `Braced`, 스쿼트·실패·돌아오기·대기 애니 바꿈), `/Game/_SourceArt/BunnyMix/` 원본 13개(`Boss_WindLean` ~ `Boss_Victory`), `bunny_v3/Anims/Boss_*_V3` 13개 추가, `RTG_BunnyMixV3` 다시 저장, `claude_tools/anim_check.py` · `pie_anim_sheet.py`, `images/mixamo_anim_sheet.jpg` · `boss_anim_check.jpg` 추가
> 🆕 2026-11-19 새벽: BP_BossArena 스쿼트 Brace 되돌림 (변수 `Braced` 지움) — HANDOFF.md 14-19
> 🆕 2026-11-20 낮: 4-3 드론 레이저 — `_Jelly/FX/M_Boss_LaserBeam` · `M_Boss_LaserWarn` 추가, BP_BossArena 컴포넌트 `LaserBeam` · `LaserWarn` + 레이저 이벤트 · `NextAttack` 번갈아, `claude_tools/make_laser_materials.py` · `add_laser_comps.py` · `pie_boss_laser_test.py`, `images/boss_laser_test.jpg` 추가 — HANDOFF.md 14-20
> 🆕 2026-11-20 오후: 홈 화면 — 맵 `L_Home`, `/Game/_Jelly/Home/` (GLB 메시 5개 · `M_Home_*` 머티리얼 · `GM_Home` · `BP_HomeManager` · 위젯 5개 · UI 텍스처 47개 · Noto Sans KR 글꼴), `Docs/UI_Source/Home/`, `claude_tools/` 홈 도구 8개, `images/home_*.jpg` 3장 추가 — HANDOFF.md 15장
> 🆕 2026-11-20 저녁: 라커룸 + 의상 5벌 — `/Game/_Jelly/Skins/` (의상 메시 5개 · 텍스처 14 · MI · `M_Skin_Tex` / `M_Skin_Color`), `/Game/_Jelly/Home/` 에 `WBP_Locker` · `SG_Locker` · `BFL_Locker` · UI 텍스처 12개, L_Home `HomeCamLocker`, `BP_HomeManager` · `BP_Bunny` · 홈 위젯 5개 그래프 바뀜, `Docs/UI_Source/Locker/`, `claude_tools/` 새 도구 7개 + 고친 3개, `images/locker_*.jpg` 3장 + `skin_poses.jpg` — HANDOFF.md 16장
> 🆕 2026-11-24 새벽 (3단계): 새 라커룸 — `/Game/_Jelly/Home/Locker/` (`T_Locker_RoomBg` · 후처리 `M_Home_LockerBackdrop`), UI 텍스처 19개 (`T_UI_SkinHead_*` 6 · `T_UI_SkinGray_*` 5 · `T_UI_CharHead_Bunny` · `T_UI_CharSil_Cat` / `Robot` · `T_UI_SkinCard_Navy` · `T_UI_Icon_Lock2` · `T_UI_Badge_Check` · `T_UI_Icon_Exit` · `T_UI_Icon_Toolbox`), `WBP_Locker` 다시 · `BP_HomeManager` (K · L 키, 잠금), L_Home (`HomeCamLocker` 후처리 · `Home_Bunny` Custom Depth), `Docs/UI_Source/Locker/textures_v2/` · `spec_v2/` · 새 도구 3개, `claude_tools/` 새 도구 3개 — HANDOFF.md 18-4
> 🆕 2026-11-24 새벽 (4단계): 새 훈련소 설정 — UI 텍스처 4개 (`T_UI_Gym_SetupBg` · `T_UI_SetupPanel9` · `T_UI_PanelShadow` · `T_UI_Ex_JumpSquat`), `WBP_TrainingSetup` 다시 · `BP_HomeManager` (운동 목록 · 오늘의 훈련 변수 + 함수 5개), L_Home (`HomeManager` 인스턴스 값), 새 폴더 `Docs/UI_Source/Training/`, `claude_tools/` 새 도구 3개 + `build_home_ui.py` 스크롤 막대 고침 (라커룸 `WBP_Locker` 도 다시 돌림), `images/setup_compare.jpg` — HANDOFF.md 18-5. 🆕 3-4 `Home/UI` · `UI/Textures` 목록에 2단계 것 (`WBP_ChapterSelect`, 그림 10개) 도 넣음 (에디터에서 다시 셈: 위젯 7 · 텍스처 92)
> 🆕 2026-11-24 저녁 (5단계): 훈련 중 화면 — 새 폴더 `/Game/_Jelly/Home/Training/` (`T_Gym_TrainBg` 체육관 그림 · `MI_Home_GymBackdrop` 후처리), UI 텍스처 11개 (`T_UI_ExSq_*` 5 · `T_UI_Icon_Camera_O` · `T_UI_Icon_Home_O` · `T_UI_Icon_ChevUp` · `T_UI_Icon_ChevDown` · `T_UI_Icon_CheckG` · `T_UI_Icon_Warn` → `UI/Textures` 103개), `WBP_TrainingHUD` 다시 (위젯 · 그래프), `BP_HomeManager` 훈련 진행 (OSC 서버 `HomeOSC` · 세기 · 일시정지 · 키 U J I O N E), L_Home (`HomeCamTrain` 자리 · 후처리, `HomeManager` 인스턴스 값), `Docs/UI_Source/Training/` 그림 12 · 배치표 · 도구 7, `claude_tools/` 새 도구 4개 + `build_home_ui.py` (`widget` · `vis`), `images/train_*.jpg` 3장 — HANDOFF.md 18-6
> 🆕 2026-11-24 밤 (6단계): 훈련 완료 · 기록 · 보상 — `/Game/_Jelly/Home/Training/` 에 `T_Gym_DoneBg` · `MI_Home_DoneBackdrop`, 새 SaveGame `Blueprints/SG_Training`, 새 위젯 `UI/WBP_TrainComplete`, `WBP_RecordPopup` · `WBP_RewardPopup` 다시 (위젯 · 그래프), `WBP_TrainingSetup` 에 선물 · 달력 버튼, UI 텍스처 17개 (`T_UI_Done_Check` · `Flame` · `Clock` · `HomeDark` · `T_UI_Rec_Close` · `T_UI_Rwd_Stamp` · `T_UI_Rwd_GiftW` · `T_UI_RwdCard_*` 5 · `T_UI_RwdBlur_*` 5), `BP_HomeManager` 기록 · 날 세기 · 의상 열기 · 완료 화면 · D / L 키, L_Home (`HomeCamDone` 카메라, `HomeManager` 인스턴스 값), `Docs/UI_Source/Training/` 그림 18 · 배치표 3 (+ 설정 배치표에 버튼) · 도구 11 · 미리 보기 4, `claude_tools/` 새 도구 4개 + `build_home_ui.py` (`wrap` · `block`) · `pie_train_test.py` 순서 11개 더, `images/done_compare_n08.jpg` · `record_compare_n09.jpg` · `reward_compare_n10.jpg` · `done_states.jpg` — HANDOFF.md 18-7
> 🆕 2026-11-25 새벽 (런지 카메라 인식): 새 `Tools/vision/jellygym/lunge.py` · `jellygym/poselog.py` · `Tools/vision/tests/` (파이썬 단위 테스트), `runner_pose.py` (런지 판정 · 판정 숫자 기록), 새 `claude_tools/pose_replay.py`, `build_train_logic.py` (세는 법 4) · `pie_train_test.py` (`lunge`), `BP_HomeManager` · `WBP_TrainingHUD` · L_Home, `images/lunge_hud.jpg` — HANDOFF.md 18-8
> 🆕 2026-11-25 저녁 (홈 맵 배경 그림): 새 폴더 `/Game/_Jelly/Home/Backdrops/` (`T_Home_Bg` · `MI_Home_HomeBackdrop`), 그림 바뀜 `T_Gym_TrainBg` · `T_Gym_DoneBg` · `T_Locker_RoomBg` · `T_UI_Gym_SetupBg` (1920×1080), L_Home (`HomeCam` 그림 후처리 · `HomeCamTrain` 자리 · 체육관 카메라 2개 White Temp 9000), 새 `Docs/UI_Source/Backdrops/` (받은 그림 · 도구 · 홈 그림), `claude_tools/home_backdrops2.py` · `pie_backdrops_plan.py` · `changed_since.py`, `images/home_backdrops_final.jpg` · `home_backdrops_train_vs_mockup.jpg` — HANDOFF.md 19장
> 🆕 2026-11-26 저녁 (런지 인식 고침): `Tools/vision/jellygym/lunge.py` (`stance_seen` · `StandBase` · `lunge_step`), `runner_pose.py` (끊김 갈래 · 런지 블록), `Tools/vision/tests/` (`posegen.py` · `test_lunge.py` · `test_poselog.py` · `test_runner_wiring.py`), `claude_tools/pose_replay.py` — 에셋 · 블루프린트 · 맵은 안 바뀜 (HANDOFF.md 18-9)
> 🆕 2026-11-22 새벽: 보스 4-4 상자·부품·던지기·기절 — `/Game/_Jelly/FX/` `M_Boss_Part` · `T_FX_DizzyStar` · `M_FX_DizzyStar`, `/Game/_Jelly/UI/` `WBP_BossItem` · `Textures/T_UI_Item_Gear`, BP_BossArena (컴포넌트 8 · 변수 27 · 함수 `FindPartBoxes` · `PartUpdate` · `StunUpdate` · 이벤트 10), `Boss_Throw` · `Boss_Throw_V3` 다시 가져옴 (제자리), `Docs/UI_Source/Boss/`, `claude_tools/` 7개, `images/boss_part_test.jpg` — HANDOFF.md 14-21
> 🆕 2026-11-22 새벽 (2): 보스 4-5 버니 공격 + 드론 체력바 — `/Game/_Jelly/UI/WBP_BossHP` · `Textures/T_UI_BossHP_Fill` · `T_UI_Drone_Icon`, `/Game/_Jelly/FX/T_FX_HitBurst` · `M_FX_HitBurst`, BP_BossArena (컴포넌트 `HitBurst` · `HitLight` · 변수 19 · 함수 `HitUpdate` · 이벤트 `ShowBossHP` · `StartAttackTurn` · `DoPunch` · `PunchHit` · `EndAttackTurn` · `DroneDefeated` + 원래 그래프 9곳), `Docs/UI_Source/Boss/` (4-5 그림 3장 · 드론 사진 · `make_boss45_tex.py`), `claude_tools/` 7개 (+ 화면 사진을 찍는 테스트 도구 17개에 `_safe_shot`), `images/boss_part_ui_check.jpg` · `boss_attack_test.jpg` — HANDOFF.md 14-22 · 14-23
> 🆕 2026-11-22 오후: 태엽 게이지 크기 1.4 → 1.15 (`WBP_Subtitle` 의 `WindGauge`), `claude_tools/ui_gauge_probe.py` · `ui_gauge_size.py`, `images/gauge_size.jpg` — HANDOFF.md 14-24
> 🆕 2026-11-22 저녁: 보스 4-6 쓰러짐 · 문 · 탈출 · 클리어 — `/Game/_Jelly/UI/WBP_StageClear` · `Textures/GameOver/T_UI_StageClear_Title`, `/Game/_Jelly/FX/T_FX_ExitGlow` · `M_FX_ExitGlow`, `/Game/_Jelly/Props/Industrial_Door_Closed/StaticMeshes/SM_ExitDoor_Leaf` · `SM_ExitDoor_Frame`, `WBP_GameOver` (`LineText` · `WindText` 변수), BP_BossArena (컴포넌트 6 · 변수 41 · 함수 `FindExitDoor` · `PrepareExitDoor` · `ExitUpdate` · 이벤트 `DroneDefeated` (다시) · `ExitSequence` · `ShowStageClear` · Tick 1곳), `claude_tools/` 4-6 도구 9개, `Docs/UI_Source/Boss/` 그림 2 + `tools/make_boss46_tex.py`, `images/boss_exit_test.jpg` · `boss_exit_fixes.jpg` — HANDOFF.md 14-25
> 🆕 2026-11-22 밤: 웹캠 끊김 고침 — 새 `Tools/vision/jellygym/camera.py`, `runner_pose.py` · `jellygym/managed_runtime.py` 바뀜, `claude_tools/cam_diag_info.py` · `cam_probe.py` · `cam_probe_launch.py` · `pie_camera_drop_test.py`, 진단 결과 `Saved/ClaudeDiag/`
> 🆕 2026-11-22 밤 (2): 드론 레이저를 두 눈에서 두 줄로 — BP_BossArena (컴포넌트 `LaserBeam2`, 변수 `EyeL` · `EyeR` · `LaserWidth` · `BeamsOn` · `BeamAim`, 함수 `PlaceLaserBeams` · `AimLaserBeams` · `HideLaserBeams` · `FollowLaserBeams`), `claude_tools/laser2_probe.py` · `laser2_probe2.py` · `build_laser2.py` · `pie_boss_laser2_test.py`, `images/boss_laser2_test.jpg`, 조사 결과 `Saved/ClaudeSurvey/laser2/` — HANDOFF.md 14-26
> 🆕 2026-11-23 새벽: 허리 돌리기 카드 그림 — `/Game/_Jelly/UI/Textures/Tutorial/T_UI_Warmup_Hip_Circle_Tile` · `T_UI_Warmup_Hip_Circle_Tile_Long` (새로), `WBP_MainStageStart` (`Tile1` 그림), `BP_Player` (`StartWarmup` · `AddWarmup` 에 행동 카드), `Docs/UI_Source/WarmupCard/` (PNG 2장 + 다시 만드는 도구 `tools/` + `README.md`), `claude_tools/build_warmup_card.py` · `pie_warmup_card_test.py`, `images/warmup_card_check.jpg` — HANDOFF.md 17장
> 🆕 2026-11-27 밤: 스테이지 클리어 + 설정 화면 (HANDOFF.md 20장) — `/Game/_Jelly/UI/WBP_StageClear2`, `/Game/_Jelly/Home/UI/WBP_Settings`, 그림 `/Game/_Jelly/Home/UI/Textures/T_UI_Clear_*` (4) · `T_UI_Set_*` (8), `/Game/_Jelly/Home/Blueprints/SG_Settings` · `BFL_Settings`, 원본 `Docs/UI_Source/StageClear/` · `Docs/UI_Source/Settings/`
> 🆕 2026-11-28 저녁: 팀원 새 운동 애니 → 훈련소에만 (HANDOFF.md 21장) — 새 폴더 `/Game/_SourceArt/BunnyEx/` (`SK_BunnyEx` · `SK_BunnyEx_Skeleton` + 팀원 take 8개 `Ex_Squat` · `Ex_JumpSquat` · `Ex_Lunge` · `Ex_Oblique` · `Ex_KneeRoll` · `Ex_ShoulderRoll` · `Ex_WaistRoll` · `Ex_WristAnkleRoll`), `/Game/_Jelly/Anims/IK_BunnyEx` · `RTG_BunnyExV3`, `bunny_v3/Anims/Ex_Squat_V3` · `Ex_JumpSquat_V3` · `Ex_Lunge_V3` · `Ex_Oblique_V3`, `BP_HomeManager` (`ExAnims`) · `L_Home` 바뀜, `claude_tools/bunny_ex_prep.py` · `import_bunny_ex.py` · `pie_train_anim_shots.py`, `images/training_new_anims.jpg`. 손질한 FBX 는 `Saved/BunnyEx/` (커밋 안 함)
> 🆕 2026-11-28 밤: 게임 사운드 (HANDOFF.md 22장) — 새 폴더 `/Game/_Jelly/Sound/` (`AMB` · `BOSS` · `BUNNY` · `JINGLE` · `OBS` · `TRAIN` · `UI` 소리 43개, `SC_BGM` · `SC_AMB` · `SC_SFX` · `SC_Voice`, `SM_Settings`, `BOSS/SA_DroneHover`), BP 6개 (`BP_BossArena` · `BP_Bunny` · `BP_GameManager` · `BP_Player` · `BFL_Settings` · `BP_HomeManager`) 와 위젯 16개에 `Snd_` 함수 · 버튼 소리, `claude_tools/build_sound.py` · `pie_sound_test.py` · `sound_check.py`. 원본 WAV 사본은 `Saved/SoundSource/` (커밋 안 함)
> 🆕 2026-11-30 낮: 버니 · 경비 드론 목소리 (HANDOFF.md 23장) — 새 폴더 `/Game/_Jelly/Sound/VOICE/` (`BUNNY/VO_BUNNY_*` 46 · `DRONE/VO_DRONE_01` ~ `09`), 새 `/Game/_Jelly/Sound/SM_VoiceDuck`, `SC_Voice` 바뀜 (Passive Sound Mix Modifiers), BP 4개 (`BP_GameManager` 변수 `BunnyVoice` · `DroneVoice` · `NextLostAt`, 함수 `VoiceBunny` · `VoiceDrone` · `VoiceCount` · `Vo_Lost` / `BP_Player` 변수 `Streak` / `BP_BossArena` 변수 `DamageSaid` / `BP_HomeManager` 변수 `BunnyVoice` · `NextCoachAt`, 함수 `VoiceBunny` · `VoiceCount` · `VoiceCoach` · `Vo_*` 8개) 에 대사 44곳, `claude_tools/build_voice.py` · `voice_prep.py` · `voice_check.py` (새) · `pie_sound_test.py` (바뀜). 게임용 사본은 `Saved/SoundSource/VOICE/` (커밋 안 함)
> 🆕 2026-11-30 저녁: 게임 안 UI 새 시안 (HANDOFF.md 24장) — 새 폴더 `/Game/_Jelly/UI/Textures/GameHUD/` (`T_GH_*` 37장), 위젯 10개 다시 (`WBP_CameraView` · `WBP_ExercisePanel` · `WBP_Subtitle` (카드 · 함수 `CardIconFor`) · `WBP_CameraPanel` · `WBP_WindGauge` · `WBP_BossHP` · `WBP_BossItem` · `WBP_TutorialStart` (`ShowLunge`) · `WBP_MainStageStart` (`HomeButton`) · `WBP_TutorialClear` (`GoHome` · `Retry`)), 홈 `WBP_Home` · `WBP_ChapterSelect` ("폐기 레일"), `BP_Player` (카드 제목 · `TutorialEnd`) · `BP_GameManager` (`TutClearWidget` · Enter), 새 `Docs/UI_Source/GameHUD/` (시안 · 그림 · 배치표 · 도구 · 설계), `Docs/UI_Source/Home/spec_v2/*.json` · `tools/spec_home2.py` 글자, `claude_tools/build_game_hud.py` · `pie_gamehud_test.py`
> 🆕 2026-12-01 저녁: 오블리크 = 서서 하는 크런치 (HANDOFF.md 25장) — 새 `Tools/vision/jellygym/oblique.py` · `tests/test_oblique.py`, 바뀐 `runner_pose.py` · `jellygym/poselog.py` (팔 칸) · `tests/` (`posegen.py` · `test_poselog.py` · `test_runner_wiring.py`), 새 폴더 `Docs/AI_Handoff/oblique_crunch/` (`DESIGN.md` · `PLAN.md`), 도구 새 `oblique_text_fix.py` · `audio_meter_probe.py` (소리, 22-10) · 바뀐 `pose_replay.py` · `build_train_logic.py`, 에셋 글자 4곳 (`WBP_StageClear2` · `BP_HomeManager` · L_JellyRoom 트리거 외부 액터 2개), `Docs/UI_Source/StageClear/spec/spec_WBP_StageClear2.json`
> 🆕 2026-12-03: 만세 + 웃는 얼굴 (HANDOFF.md 26장) — 새 `/Game/_SourceArt/BunnyEx/Ex_Victory`, `bunny_v3/Anims/Ex_Victory_V3` · `Ex_VictoryLoop_V3`, `bunny_v3/Head_Color_Happy`, 바뀐 `bunny_v3/Head_Mat` · `Hair_Mat` · `SK_Bunny_V3_Skeleton` (곡선 메타 `FaceBlend`), `/Game/_Jelly/Skins/Materials/M_Skin_Tex` + 의상 머리 · 귀 MI 10개, `BP_BossArena` (`ClearLoopAnim`, `PlaceClearShot`) · `BP_HomeManager` (`ShowAnim` · `DoneLoop`, `ApplySkin`), 새 `claude_tools/build_victory.py` · `build_face_mats.py` · `build_victory_bp.py` · `level_vals.py` · `pie_victory_test.py`, `victory_face/PLAN.md`, `images/victory_face_test.jpg`. 손질한 FBX v2 · 그림 원본은 `Saved/BunnyEx/` (커밋 안 함)
> 🆕 2026-12-03 저녁: 태엽 열쇠 · 버니 발 높이 · 보스 대사 카메라 (HANDOFF.md 27장) — 바뀐 `/Game/_Jelly/UI/Textures/GameHUD/T_GH_Gauge_Key` (97 × 87) · `/Game/_Jelly/UI/WBP_WindGauge` (`KeyImage`), `BP_Bunny` (새 함수 `UpdateGround`, 변수 `GroundOn` · `GroundAnims` · `GroundDrops` · `GroundAnim` · `GroundDrop` · `FloorRel` · `FloorRef` · `MeshBaseZ` · `GroundRadius` · `GroundUp` · `GroundDown` · `FloorMin` · `FloorMax` · `FloorInterp` · `DropInterp`), `BP_BossArena` (변수 `TalkCamOn` · `TalkCamLoc` · `TalkCamRot` · `TalkCamFov` · `TalkBlend` · `FightBlend`, `StartIntro` 노드 2곳), `Docs/UI_Source/GameHUD/` (열쇠 그림 · `_meta.json` · `make_gamehud_tex.py`), `claude_tools/` 새 도구 9개, `images/ground_talkcam_test.jpg`
> 🆕 2026-12-03 밤: 드론 등장 컷 · 천천히 일어나기 · 튜토리얼 태엽 패널 (HANDOFF.md 28장) — `BP_BossArena` (새 함수 `IntroCamUpdate`, 변수 `DroneCamOn` · `WinCamLoc` · `WinCamRot` · `WinCamFov` · `WinTurnSpeed` · `FaceCamEnd` · `FaceCamTime` · `IntroDroneInY` · `IntroLookOff` · `IntroCamOn` · `IntroCamGoal` · `IntroCamMove` · `IntroTurnSpeed`, `StartIntro` 3곳 · Event Tick), `BP_Bunny` (변수 `ScaredFallTime` · `ScaredHold` · `ScaredRiseRate`, `PlayScared` · `UpdateGround`), 바뀐 `/Game/_SourceArt/bunny_v3/Anims/Stumble_Backwards_V3` (애니 곡선 `GroundDrop`), `WBP_Subtitle` (이벤트 `ShowWarmupPractice` · `UpdateWarmupCount`) · `BP_Player` (`StartWarmup` · `AddWarmup`), 새 `/Game/_Jelly/UI/Textures/GameHUD/T_GH_Demo_HipCircle` · `T_GH_Icon_HipCircle` (원본 `Docs/UI_Source/GameHUD/textures/` + `tools/make_warmup_panel_tex.py`), `claude_tools/` 새 도구 7개 + `build_ground.py` 바뀜, `images/dronecam_scared_warmup.jpg`
> 🆕 2026-12-03 밤 (2): 노션 「보스전 기획」 섀도우 · 환풍구 · 눈 X (HANDOFF.md 29장) — 새 `/Game/_Jelly/FX/T_FX_ShadowEye` · `M_FX_ShadowEye` (어둠 속 눈, Additive) · `T_FX_DroneXEye` · `M_FX_DroneXEye` (쓰러진 드론 눈 X), 새 폴더 `/Game/_Jelly/Props/Vent/` (임시 환풍구 `SM_Vent_Frame` · `SM_Vent_Grill` · `M_Vent_Metal` · `M_Vent_Dark`, Geometry Script), `BP_BossArena` (컴포넌트 `VentRoot` · `VentFrame` · `VentGrill` · `ShadowEyeL/R` · `VentLight` · `XEyeL/R`, 변수 37, 함수 `VentUpdate` · `ShadowSay` · `VentCamCut` · `BossCamBack` · `XEyeCut` · `Snd_VentRattle` · `Snd_PartLand`, 이벤트 `VentRattle` · `ShadowIntro` · `StartVentThrow`, `NextAttack` · `LaserEnd` · `PartLanded` · `StartPickup` · `PartHit` · `StartAttackTurn` · `DroneDefeated` · Event Tick 고침), `Docs/UI_Source/Boss/textures/` 그림 2 + `tools/make_shadow_tex.py`, `claude_tools/` 새 `pie_vent_probe.py` · `build_shadow.py` · `pie_shadow_test.py`, `images/shadow_vent_test.jpg`
> 🆕 2026-12-04 새벽: 레이저 바닥 효과 · 렌즈 위 X 눈 · 보이는 환풍구 + 튕기는 부품 (HANDOFF.md 30장) — 새 `/Game/_Jelly/FX/NS_LaserImpact` (레이저가 닿은 바닥, 이미터 7) · `NS_PartDust` (부품이 튕길 때 먼지 · 불꽃) · `M_FX_SparkAdd` · `M_FX_GlowAdd` · `M_FX_RingAdd` · `M_FX_ImpactHot` · `M_FX_ImpactSmoke` · `M_FX_ImpactScorch` · `T_FX_SmokePuff` · `T_FX_Scorch`, 바뀐 `M_Drone_EyeGlow` (Custom 노드 `DroneXEye` + 파라미터 13 = 렌즈 위 X 눈), `BP_BossArena` (컴포넌트 `XEyeL/R` 지움 · `VentRoot` 자리 · 크기 1.3, 새 함수 `PartBounce`, 새 변수 `HopT1` · `HopT2` · `HopS1` · `HopS2` · `HopH2` · `HopH3`, 지운 변수 `XEyeOff` · `XEyeScale`, 바뀐 `XEyeCut` · `PartUpdate` · `LaserFire`). 안 쓰게 된 것 `M_FX_DroneXEye` · `T_FX_DroneXEye`. 원본 `Docs/UI_Source/Boss/textures/T_FX_SmokePuff.png` · `T_FX_Scorch.png` · `tools/make_impact_tex.py`, 도구 `claude_tools/build_boss_fx.py` · `build_boss30.py` · `pie_impact_probe.py` · `pie_xeye_probe.py` · `pie_boss30_test.py`, 사진 `Docs/AI_Handoff/images/boss30_test.jpg`
> 🆕 2026-12-04 낮: 배경 음악 8곡 + 컨베이어 벨트 소리 (HANDOFF.md 31장) — 새 폴더 `/Game/_Jelly/Sound/BGM/` (웨이브 `BGM_01_Home` · `BGM_02_Training_Ready` · `BGM_03_Training_Workout` · `BGM_04_LockerRoom` · `BGM_05_Ch1_Run_A` · `BGM_06_Ch1_Run_B` · `BGM_07_Ch1_Boss_P1` · `BGM_08_Ch1_Boss_P2` + 같은 이름 MetaSound `MS_BGM_*`, 약 94 MB), BP 8개 (`BP_GameManager` 변수 `MusicAudio` · `MusicNow` · `MusicNext` · `MusicNextFade` · `RunBOn` · `BeltAudio`, 함수 `SetMusic` · `StopMusic` · `MusicVolume` · `MusicLater` · `MusicPending` · `BeltOn` · `BeltOff` · `Snd_BgmBegin` · `Snd_BgmRun` · `Snd_BgmRunB` · `Snd_BgmStop` / `BP_Player` `Snd_BgmEnd` · `Snd_BgmTutEnd` / `BP_BossArena` `Snd_BgmIntro` · `Snd_BgmFight` · `Snd_BgmPhase2` · `Snd_BgmStop` · `Snd_BgmResult` / `BP_HomeManager` 같은 음악 함수 + `Snd_BgmDone` · `Snd_BgmRest` · `Snd_BgmBack` · `Snd_BgmPause` · `Snd_BgmResult` / 위젯 `WBP_Home` · `WBP_TrainingSetup` · `WBP_Locker` · `WBP_TrainingHUD` 함수 `Snd_Bgm`), 도구 새 `claude_tools/bgm_prep.py` (컨테이너) · `build_bgm.py` · `bgm_check.py` (컨테이너) · 바뀐 `pie_sound_test.py`, 곡 사본 `Saved/SoundSource/BGM/` (git 아님)
> 🆕 2026-12-06 새벽: 보스전 새 목소리 + 보스방 새 모델 (HANDOFF.md 32장) — `/Game/_Jelly/Sound/VOICE/` 에 버니 21 (새 `BS_14` · `BS_17` ~ `BS_27` · `CO_10` · `CO_11` · `CO_13` · `CO_15` · `M1_05`, 다시 녹음 `CO_03` · `CO_07_05` · `S2_01` · `S2_04`) · 새 폴더 `SHADOW/VO_SHADOW_01` ~ `03` · `DRONE/VO_DRONE_10`, `BP_GameManager` 변수 `ShadowVoice` + 함수 `VoiceShadow`, `BP_HomeManager` 함수 `Vo_Calib`. 새 폴더 `/Game/_Jelly/Props/BossBattle/` (`BossWall` · `BossWall_Leaf` · `BossWall_Louver` · `BossDeck_1` · `BossDeck_2` · `BossGuardrail`, 각 `<이름>/<이름>/StaticMeshes` · `Materials` · `Textures`, 약 40 MB), `BP_BossArena` 컴포넌트 `BossWall` · `BossDeck_M0~3` · `BossDeck_L0~2` · `BossDeck_R0~2` · `BossRail_L0` · `L1` · `R0` · `R1` + 변수 `WallDoor` · `HideMeshes` · `HideBoxCenter` · `HideBoxExtent` + 함수 `HideOldArena` (BeginPlay). 원본 도구 `Docs/UI_Source/Boss/tools/boss_glb_prep.py`, 새 도구 `claude_tools/voice_prep2.py` · `build_voice2.py` · `import_boss_glb.py` · `build_bosswall.py` · `pie_bosswall_test.py`
> 🆕 2026-12-06 새벽 (2): 보스 등장 드론 길 (HANDOFF.md 33장) — `BP_BossArena` `StartIntro` 의 드론 시작 자리만 바뀜, 새 도구 `claude_tools/build_window_path.py` · `window_probe.py` (재기 결과 `Saved/ClaudeSurvey/window/geo.json`), 바뀐 도구 `pie_dronecam_preview.py`
> 🆕 2026-12-06 새벽 (3): 드론 바람 공격 다듬기 (HANDOFF.md 34장) — 새 `/Game/_Jelly/FX/` `T_FX_WindStreak` · `T_FX_RotorBlur` · `M_FX_WindStreak` · `M_FX_RotorBlur` · `NS_BossWind_Rotor` (프로펠러 바람 줄기) · `NS_BossWind_Dust` (바닥 먼지 · 부스러기 · 스치는 바람), `BP_Drone` (`RotorBlur_*` · `WindFx_*` · `WindFx(On)`) · `BP_BossArena` (`WindDust`, `CamFovUpdate`, 바람 자리 · 기울기 · 화각 변수), 새 도구 `claude_tools/build_boss_wind.py` · `build_wind_ns.py` · `pie_wind_test.py` · `pie_wind_preview.py`, 그림 원본 `Docs/UI_Source/Boss/textures/T_FX_WindStreak.png` · `T_FX_RotorBlur.png` + `tools/make_wind_tex.py`, 설계 · 계획 `Docs/AI_Handoff/specs/` · `plans/`
> 🆕 2026-12-06 오후: 오블리크 용어 통일 · 왼쪽 / 오른쪽 그림 (HANDOFF.md 35장) — 새 `/Game/_Jelly/UI/Textures/GameHUD/` `T_GH_Card_Oblique_L` · `_R` · `T_GH_Demo_Oblique_L` · `_R` (원본 `Docs/UI_Source/GameHUD/textures/` 같은 이름 PNG, 도구 `Docs/UI_Source/GameHUD/tools/make_oblique_sides.py`), 바뀐 `WBP_Subtitle` (새 함수 `ShowObliqueSide`, `ShowObliquePractice` · `ShowActionCard`) · `BP_Player` (`StartChallenge` 카드 이름, `OnStretch` 연습) · `BP_BossArena` (레이저 카드 글자), 새 도구 `claude_tools/build_oblique_sides.py` · `pie_oblique_test.py`
> 🆕 2026-12-06 오후 (2): 허리 돌리기 그림 새로 (HANDOFF.md 36장) — 바뀐 `/Game/_Jelly/UI/Textures/GameHUD/` `T_GH_Card_HipCircle` · `T_GH_Icon_HipCircle` · `T_GH_Step_Warmup` (원본 같은 이름 PNG, 새 도구 `Docs/UI_Source/GameHUD/tools/make_hipcircle_icon.py`)
> 🆕 2026-12-06 저녁: 성공 효과 · 속도선 (HANDOFF.md 37장) — 새 `/Game/_Jelly/FX/` `T_FX_AirRing` · `T_FX_SpeedLines` · `M_FX_Ghost` · `M_FX_AirRing` · `M_UI_SpeedLines` · `CS_Land` · `NS_Bunny_JumpBurst` · `NS_Bunny_AirTrail` · `NS_Bunny_LandDust` · `NS_Bunny_SlideDust`, 새 `/Game/_Jelly/Blueprints/BP_BunnyGhost` · `/Game/_Jelly/UI/WBP_SpeedLines`, 바뀐 `BP_Bunny` · `BP_Player` · `BP_BossArena` · `BP_GameManager`, 원본 `Docs/UI_Source/SuccessFX/`, 설계 · 계획 `Docs/AI_Handoff/specs/` · `plans/`
> 🆕 2026-12-06 밤: 디버그 글씨 · 결과 표지판 (HANDOFF.md 38장) — 새 `/Game/_Jelly/UI/Textures/GameHUD/T_GH_Result_Success` · `T_GH_Result_Fail` (성공 · 실패 표지판), 바뀐 `WBP_Subtitle` (`ShowResult`) · `BP_Player` · `BP_GameManager` · `BP_HomeManager` (Print String 화면 출력 끔), 원본 · 도구 · 글꼴 `Docs/UI_Source/GameHUD/` `tools/make_result_signs.py` · `fonts/DoHyeon-Regular.ttf` (OFL)
> 🆕 2026-12-07 새벽: 좌우 이동 잔상 뺌 (HANDOFF.md 39장) — 바뀐 `BP_Player` (`ChallengeTimeout`) · `BP_BossArena` (`StartDodge`). `BP_BunnyGhost` · `M_FX_Ghost` · `BP_Bunny` `SpawnGhosts` 는 남아 있지만 안 쓰임
> 🆕 2026-12-07 새벽 (2): 보스전 동작 바꾸기 + 훈련소 연습 (HANDOFF.md 40장) — 새 `Tools/vision/jellygym/sidelunge.py` · `squat.py` · `tests/test_sidelunge.py` · `test_squat.py`, 바뀐 `jellygym/oblique.py` (크로스 크런치) · `poselog.py` (`base_width`) · `runner_pose.py` · `tests/` · `claude_tools/pose_replay.py`; 새 텍스처 `/Game/_Jelly/UI/Textures/GameHUD/` `T_GH_Card_SideLunge` · `T_GH_Card_CrossCrunch` (다시 가져옴 `T_GH_Card_Oblique_L` · `_R` · `T_GH_Demo_Oblique_L` · `_R`), `/Game/_Jelly/Home/UI/Textures/` `T_UI_Ex_SideLunge` · `T_UI_Ex_CrossCrunch` · `T_UI_ExSq_SideLunge` · `T_UI_ExSq_CrossCrunch` (원본 `Docs/UI_Source/GameHUD/` `source/team_icons/` 팀 픽토그램 5 · `textures/` · `tools/make_team_move_icons.py`, `Docs/UI_Source/Training/textures/`); 바뀐 `BP_GameManager` · `BP_BossArena` (`BossCrossCrunch`) · `WBP_Subtitle` (`CardIconFor`) · `BP_HomeManager` (운동 5 · 6) · `WBP_TrainingHUD` (`BannerEx5` · `6`, 줄 `Row<k>Line` · `Row<k>NameFit`) · `WBP_TrainingSetup` (`Btn_Ex4` · `5`) · `WBP_TrainComplete` · `L_Home`; 새 도구 `claude_tools/build_boss_moves.py` · `pie_boss_moves_test.py`
> 🆕 2026-12-08 새벽: 오프닝 영상 + 라커룸 섀도우 (HANDOFF.md 41장) — 새 `Content/Movies/Opening.mp4` (영상 파일, LFS), 새 폴더 `/Game/_Jelly/Opening/` (`MS_Opening` · `MP_Opening` · `MT_Opening` · `WBP_Opening`), 바뀐 `BP_GameManager` (`OpeningOn` · `PlayOpening` · `OpeningEnd` · 컴포넌트 `OpeningSound`) · `WBP_TutorialClear` (다시 하기 = `NoOpening`) / 새 폴더 `/Game/_Jelly/Characters/Shadow/` (`SK_Shadow` · `SK_Shadow_Skeleton` · `T_Shadow_*` 8 · `MI_Shadow_*` 5 · `Anims/Idle_Shadow`), 새 `/Game/_Jelly/Anims/IK_Shadow` · `RTG_BunnyV3Shadow`, 새 `/Game/_Jelly/Home/UI/Textures/T_UI_SkinHead_Shadow` · `T_UI_CharHead_Shadow`, 바뀐 `WBP_Locker` (섀도우 칸 · 카드 · `ApplyShadowView`) · `BP_HomeManager` (`ShadowActor` · `SetCharPreview`) · L_Home (`Home_Shadow`). 원본 FBX · PNG 는 `Saved/SkinAssets/shadow/` (Git 아님), 도구 `claude_tools/build_opening.py` · `pie_opening_test.py` · `shadow_fbx_prep.py` · `import_shadow.py` · `build_shadow_idle.py` · `build_locker_shadow.py`, `Docs/UI_Source/Locker/tools/make_shadow_tex.py` · `spec_locker_shadow.py`
> 🆕 2026-12-09 새벽: 스테이지 클리어 동작 리포트 (HANDOFF.md 45장) — 다시 만든 `/Game/_Jelly/UI/WBP_StageClear2`, 새 `/Game/_Jelly/UI/M_UI_Ring` · `/Game/_Jelly/Home/UI/Textures/T_UI_Report_*` (4), 바뀐 `BP_GameManager` · `BP_Player` · `BP_BossArena` · `BP_HomeManager`; 새 `Tools/vision/jellygym/modelctl.py` · `tests/test_gate_report.py` · `test_modelctl.py`, 바뀐 `fittory_gate.py` · `runner_pose.py` · `jellygym/managed_runtime.py` · `tests/test_runner_wiring.py`; 원본 `Docs/UI_Source/StageClear/` (`mockup/` · `textures/T_UI_Report_*` · `tools/make_report_tex.py` · `spec_report.py`), 도구 새 `claude_tools/build_stage_clear3.py` · 바뀐 `pie_stage_clear_test.py` · `pie_train_test.py`, 설계 · 계획 `Docs/AI_Handoff/specs/` · `plans/` 2026-12-09
> 🆕 2026-12-09 새벽 (2): 환풍구 안 희미한 섀도우 (HANDOFF.md 46장) — 새 `/Game/_Jelly/FX/M_FX_ShadowLurk` (Unlit · Masked, 거의 검정 + 옅은 푸른 테두리, Custom Primitive Data 0 = Fade), 바뀐 `BP_BossArena` (컴포넌트 `ShadowBody` · 변수 `PeekOpen` · `ShadowBodyMax` · `VentUpdate`, 눈 자리 · `EyeSize` · `VentCamLoc`), 새 `claude_tools/build_shadow_vent.py` · `pie_shadow_vent_shots.py`, 그림 `Docs/AI_Handoff/images/shadow_vent.jpg`
> 🆕 2026-12-09 오후: 환풍구 섀도우 역광 실루엣 (HANDOFF.md 47장) — 새 `/Game/_Jelly/FX/M_FX_VentBackGlow` (Unlit · Opaque · 양면, 타원 푸른 빛 × Fade), 바뀐 `M_FX_ShadowLurk` (값) · `BP_BossArena` (컴포넌트 `ShadowBackGlow`, `ShadowBody` 자리 · 크기, 눈 자리, `VentLight` 0.5, `VentUpdate`), 새 `claude_tools/pie_shadow_vent_live.py`, 그림 `Docs/AI_Handoff/images/shadow_vent_backlit.jpg`
> 🆕 2026-12-09 오후 (2): 메인 달리기 속도 3단계 (HANDOFF.md 48장) — 바뀐 `BP_GameManager` (변수 `SpeedStepX` · `SpeedStepSpeed` · `SpeedStepFOV` · `SpeedStepLines` · `SpeedStep` · `StepT` · `SpeedBurst` · `StepSound` 등, 새 함수 `StartSpeedStep`, `UpdateStageSpeed` · `UpdateSpeedLines`) · `BP_Bunny` (`RunAnimRate`, `PlayRun`), 새 `claude_tools/build_speed_steps.py` · `pie_run_timeline.py`, 설계 · 계획 `specs/2026-12-09-speed-steps-design.md` · `plans/2026-12-09-speed-steps-plan.md`
> 🆕 2026-12-09 밤: 타이틀 화면 (HANDOFF.md 49장) — 새 `Content/_Jelly/Title/` (`WBP_Title` + `Textures/T_Title_*` 11개), 바뀐 `BP_GameManager` (`TitleOn` · `TitleWidget`, `ShowTitle` · `TitleStart` · `TitleQuit`), 새 `Docs/UI_Source/Title/` (`source/` 팀원 그림 9장 · `textures/` · `title_prep.py` · `title_layout.json` · `preview.png`), 새 `claude_tools/build_title.py` · `pie_title_test.py`
> 🆕 2026-12-10 새벽: 살아 있는 타이틀 (HANDOFF.md 49-8) — 새 `Content/_Jelly/Title/Live/` (UI 머티리얼 `M_TitleLive_Glow` · `Lid` · `Smoke` · `Dust` · `Sprite` · `Shine` + 인스턴스 `MI_TitleLive_*` 27개 + `Textures/T_TitleLive_*` 9장), 바뀐 `WBP_Title` (`Scene` > `SceneBoard` + `Live*` 이미지 26개), 새 `Docs/UI_Source/Title/live/` (`title_live_prep.py` · `live_fx.py` · `preview_live.py` · `live_cut.json` · `live_layout.json` · `textures/` · `preview_live.mp4`), 새 `claude_tools/build_title_live.py` · `pie_title_live_test.py`
> 🆕 2026-12-13 밤: 버니 깨우기 장면 (HANDOFF.md 61장) — 새 `Content/Movies/Wake01` · `Wake02` · `Wake03` · `Wake06` · `Wake07.mp4` (영상 파일, LFS), 새 폴더 `/Game/_Jelly/Wake/` (`WBP_BunnyWake` · `WBP_WakeGo`, `MS_` · `MP_` · `MT_Wake0n`, `S_Wake_Tick`, `Textures/T_Wake_*` 6개), 새 `Sound/VOICE/BUNNY/VO_BUNNY_WAKE_OneMore`, 새 `UI/Textures/GameHUD/T_GH_Card_FullBody` · `T_GH_Card_Check`, 바뀐 `WBP_Subtitle` (`CardCount` · `SetCardCount`) · `BP_GameManager` (`StartWake` · `WakeDone` · `BeginTutorialAwake` · `SkipWake` · 키 T) · `BP_Player` (`StartAwakeRun`), 새 `Docs/UI_Source/Wake/`, 새 도구 `claude_tools/import_wake_assets.py` · `build_wake_hud.py` · `wake_graph_helpers.py` · `build_wake_widget.py` · `build_wake_gm.py` · `pie_wake_test.py`
> 폴더 목록은 파일을 직접 훑어서 만들었고, 블루프린트 **안쪽**(노드·변수)은 `HANDOFF.md` 4~5장에 적힌 내용이 마지막으로 확인한 상태야.
> 블루프린트 내부를 최신으로 다시 확인하려면 맨 아래 "MCP로 다시 확인하는 법"을 따라 해.

---

## 1. 루트 폴더

| 항목 | 설명 |
|---|---|
| `Capstone1_Project.uproject` | EngineAssociation `"5.8"`. 플러그인: ModelingToolsEditorMode, GameplayStateTree, **OSC**, **JellyGymBridge**, **ModelContextProtocol**, **AllToolsets** |
| `CLAUDE.md` | Claude용 짧은 규칙 (먼저 읽기) |
| `Docs/AI_Handoff/` | `HANDOFF.md`(진행 기록), `PROJECT_MAP.md`(이 파일), 🆕 `DESKTOP_SETUP.md`(데스크탑 세팅 기록, 11/10~11), 🆕 (12/06) `specs/` (승인받은 설계: `2026-12-06-boss-wind-design.md` 드론 바람 공격) · `plans/` (그 설계의 작업 계획 `2026-12-06-boss-wind-plan.md`) |
| `Docs/UI_Source/TutorialFlow/` | 🆕 튜토리얼 시작·끝 UI 그림 원본 (PNG 6개 + 그림을 만든 `ui_assets.html` + `README.md`, 11/13 Claude가 만듦) |
| `Docs/UI_Source/Subtitle/` | 🆕 아래 자막 어둠 그림 원본 (`T_UI_SubtitleShade.png` + 만드는 스크립트 `make_shade.py` + 가져온 기록 `import_shade.py` + `README.md`, 11/18) |
| `Docs/UI_Source/FailFX/` | 🆕 챌린지 실패 빨간 가장자리 그림 원본 (`T_UI_Damage_Vignette.png` + 만드는 스크립트 `make_vignette.py` + `README.md`, 11/13) |
| `Docs/UI_Source/Home/` | 🆕 (11/20) 홈 화면 UI 원본: 받은 시안 6장(`mockups/`), 시안에서 잘라 낸 그림 47장(`textures/`), 화면 배치표 JSON(`spec/`), Noto Sans KR 서브셋 OTF + `OFL.txt`(`fonts/`), 맵 그림(`level/`), 만든 도구(`tools/`) + `README.md` 🆕 (11/24) 새 시안 12장 `mockups_v2/` (`n01` ~ `n12`, HANDOFF.md 18장), 새 시안 그림 `textures_v2/` + `_meta2.json`, 배치표 `spec_v2/`, 도구 `tools/spec_home2.py` · `make_home2_tex.py` · `measure_n0103.py` · `measure_n02.py` 🆕 (11/24 4단계) `tools/uispec.py` 의 `scroll` `always` · `size_var`, 버튼 `hfill` · `houtline` · `how` · `pfill` |
| `Docs/UI_Source/Locker/` | 🆕 (11/20 저녁) 라커룸 UI 원본: 카드 그림 6장 + 아이콘 6개(`textures/`), 배치표 `spec/spec_WBP_Locker.json`, 도구 `tools/` (`make_locker_tex.py`, `spec_locker.py`, `locker_cam_solve.py`), 미리 보기 3장(`preview/`) + `README.md` 🆕 (11/24) 새 시안 라커룸: 그림 19장 + 방 배경 `T_Locker_RoomBg.png` (`textures_v2/` + `_meta_locker2.json`), 배치표 `spec_v2/spec_WBP_Locker.json`, 도구 `tools/make_locker2_tex.py` · `spec_locker2.py` · `make_locker_bg.py` (HANDOFF.md 18-4) |
| `Docs/UI_Source/Training/` | 🆕 (11/24) 훈련소 UI 원본 (새 시안 n04 · n05 = 훈련소 설정): 그림 4장 `textures/` (`T_UI_Gym_SetupBg.png` 체육관 배경 1672×941 · `T_UI_SetupPanel9.png` 판 · `T_UI_PanelShadow.png` 판 그림자 · `T_UI_Ex_JumpSquat.png` 점프 스쿼트) + `_meta_training.json`, 배치표 `spec/spec_WBP_TrainingSetup.json`, 도구 `tools/` (`ring_fit.py` · `make_gym_setup_bg.py` · `make_setup_tex.py` · `make_jumpsquat_icon.py` · `measure45.py` + `m45.json` · `spec_training2.py`), 미리 보기 3장 `preview/` + `README.md`. 🆕 5단계 (훈련 중 n06 · n07): `textures/T_Gym_TrainBg.png` (1920×1080 체육관) + HUD 그림 11장 (`T_UI_ExSq_*` · `T_UI_Icon_Camera_O` · `Home_O` · `ChevUp` · `ChevDown` · `CheckG` · `Warn`), `spec/spec_WBP_TrainingHUD.json`, `tools/` (`make_gym_train_bg.py` · `check_gym_bg.py` · `measure67.py` + `m67.json` · `icons67.json` · `make_hud_tex.py` · `spec_training_hud.py`), `preview/` 4장 더 (`prev_train_bg.jpg` · `prev_hud_n06` · `n07` · `six.jpg`). 🆕 6단계 (완료 n08 · 기록 n09 · 보상 n10): `textures/` `T_Gym_DoneBg.png` (1920×1080 완료 화면 체육관) + `T_UI_Done_Check` · `Flame` · `Clock` · `HomeDark` · `T_UI_Rec_Close` · `T_UI_Rwd_Stamp` · `T_UI_Rwd_GiftW` · `T_UI_RwdCard_<5벌>` · `T_UI_RwdBlur_<5벌>`, `spec/spec_WBP_TrainComplete.json` · `spec_WBP_RecordPopup.json` · `spec_WBP_RewardPopup.json` (+ `spec_WBP_TrainingSetup.json` 에 선물 · 달력 버튼), `tools/` (`make_gym_done_bg.py` · `check_done_bg.py` · `make_done_tex.py` · `measure08.py` + `m08.json` · `spec_training_done.py` · `measure09.py` + `m09.json` · `make_record_tex.py` · `spec_training_record.py` · `measure10.py` + `m10.json` · `make_reward_tex.py` · `spec_training_reward.py`), `preview/` 4장 더 (`prev_done_bg.jpg` · `prev_done_n08` · `prev_record_n09` · `prev_reward_n10.jpg`) (HANDOFF.md 18-5 · 18-6 · 18-7) |
| 🆕 `Docs/UI_Source/SuccessFX/` | (12/06) 성공 효과 · 속도선 그림 원본 `textures/T_FX_AirRing.png` · `T_FX_SpeedLines.png` + 만드는 도구 `tools/make_success_tex.py` (Pillow), `README.md` (HANDOFF.md 37장) |
| `Docs/UI_Source/Boss/` | 🆕 (11/22) 보스 4-4 그림 원본: `textures/` (`T_UI_Item_Gear.png` 아이템 칸 아이콘 · `T_FX_DizzyStar.png` 기절 별), `capture/` (언리얼에서 찍은 금빛 톱니바퀴 `gold_tilt_ldr/hdr.png`), 도구 `tools/make_boss44_tex.py` + `README.md`. 🆕 (11/22) 보스 4-5: `textures/` (`T_UI_BossHP_Fill.png` 체력바 막대 · `T_UI_Drone_Icon.png` 드론 아이콘 · `T_FX_HitBurst.png` 만화 "팍!"), `capture/` (`drone_front_ldr/hdr.png` 언리얼에서 찍은 드론), 도구 `tools/make_boss45_tex.py`. 🆕 (11/22 저녁) 보스 4-6: `textures/` (`T_UI_StageClear_Title.png` 클리어 제목 · `T_FX_ExitGlow.png` 문 밖 빛), 도구 `tools/make_boss46_tex.py`. 🆕 (12/03 밤) 섀도우: `textures/` (`T_FX_ShadowEye.png` 어둠 속 눈 · `T_FX_DroneXEye.png` 드론 X 눈, 둘 다 임시), 도구 `tools/make_shadow_tex.py` (환풍구 메시는 그림이 아니라 `build_shadow.py` 'mesh'). 🆕 (12/04 새벽) 레이저 바닥 효과: `textures/` (`T_FX_SmokePuff.png` 연기 덩어리 · `T_FX_Scorch.png` 그을음, 256 × 256), 도구 `tools/make_impact_tex.py`, 🆕 (12/06) `tools/boss_glb_prep.py` = 기획팀 보스방 GLB 4개 → 게임용 GLB 6개 (HANDOFF.md 32-3, README 끝), 🆕 (12/06 새벽 3) 드론 바람 공격: `textures/` (`T_FX_WindStreak.png` 128 × 512 바람 줄기 · `T_FX_RotorBlur.png` 512 × 512 회전 원판), 도구 `tools/make_wind_tex.py` (HANDOFF.md 34-3) |
| `Docs/UI_Source/WarmupCard/` | 🆕 (11/23) 허리 돌리기 카드 그림 원본: `T_UI_Warmup_Hip_Circle_Tile.png` (1254×1254) · `T_UI_Warmup_Hip_Circle_Tile_Long.png` (1201×1310) + 다시 만드는 도구 `tools/` (`make_hip_circle_card.sh` · `mh_build.py` · `card_pose.py` · `card_render.py` · `card_compose.py` · `measure_bg.py`, 블렌더 5.0.1 파이썬 모듈 + MakeHuman CC0 데이터) + `README.md` |
| `Docs/UI_Source/Backdrops/` | 🆕 (11/25 저녁) 홈 맵 배경 그림 원본: 받은 깨끗한 그림 `src/` (`gym_plate.png` 새 체육관 · `locker_plate.jpg` 라커룸 · `home_plate.jpg` 밤 공장 · `mockup_train_hud.png` 훈련 중 시안), 도구 `tools/make_backdrops.py` (그림 5장: 고리 · 라커룸 바닥 표시 · 발 밑 그림자 · 설정 흐림) · `ringfit.py`, 만든 홈 그림 `textures/T_Home_Bg.png` (나머지 4장은 `Training/textures/` · `Locker/textures_v2/`) + `README.md` (HANDOFF.md 19장) |
| `Docs/UI_Source/StageClear/` | 🆕 (11/27) 새 스테이지 클리어 화면 원본: 사용자 시안 · 그림 4장 · 배치표 `spec/spec_WBP_StageClear2.json` · 도구 · 미리 보기 (README) |
| `Docs/UI_Source/Settings/` | 🆕 (11/27) 설정 화면 원본: 사용자 시안 · 그림 8장 (배경 · `<` · 🔊 · 💬 · 손잡이 · 채운 막대 · 스위치 2) · 배치표 `spec/spec_WBP_Settings.json` · 도구 · 미리 보기 (README) |
| `Docs/UI_Source/GameHUD/` | 🆕 (11/30) 게임 안 UI 새 시안 원본: 받은 시안 `mockups/` (`m05` ~ `m10` + 지금 게임 캡처 `c01` ~ `c04` · `c11`), 그림 37장 `textures/` (`T_GH_*.png` + `_meta.json` · `_box9.json` · `_sheet.png`), 오블리크 시범 원본 `source/T_UI_Oblique_Tile.png`, 배치표 `spec/spec_gamehud.json`, 미리 보기 `preview/`, 도구 `tools/` (`make_gamehud_tex.py` · `spec_gamehud.py` · `preview_gamehud.py` · `uiextract.py`), 설계 `DESIGN.md` · 계획 `PLAN.md` + `README.md` (HANDOFF.md 24장) |
| 🆕 `Docs/UI_Source/Wake/` | (12/13) 버니 깨우기 장면 원본: 사용자 시안 `mockups/` (3장), 그림 `textures/` (`T_Wake_*` 6장 + 카드 2장 + `_meta.json` 자리표), 소리 `sounds/` (2개), `preview/`, 만드는 도구 `tools/wake_prep.py` · `wake_prep_check.py` (컨테이너), 설명 `README.md` (HANDOFF.md 61-3) |
| `Docs/AI_Handoff/claude_tools/` | 🆕 (11/17) Claude가 에디터를 확인할 때 쓰는 스크립트 (`bp_flow_dump.py`, `dump_state.py`, `pie_mainstage_driver.py`, `dirty_check.py`, `list_assets.py`, 🆕 `sync_instance_defaults.py`, `pie_windkey_test.py`, 🆕 `pie_cue_test.py`, `pie_stage_end_test.py`, `apply_boss_arena.py`, `probe_box.py`, 🆕 `pie_boss_intro_test.py`, `make_drone_eye_material.py`, `place_boss_arena.py`, `mcp_build_boss_intro.py`, 🆕 `pie_subtitle_test.py`, `remove_bubble_components.py`, 🆕 `pie_trackok_test.py`, 🆕 `pie_boss_input_test.py`, 🆕 `pie_boss_polish_test.py`, `pie_cam_candidates.py`, `move_cam_boss.py`, 🆕 `pie_boss_wind_test.py`, `pie_boss_gameover_test.py`, 🆕 `pie_boss_push_test.py`, `mixamo_import_boss.py`, `fbx_inplace.py`, `pie_mix_preview.py`, 🆕 `mixamo_prepare.py`, `fbx_fix_twist.py`, `flip_probe.py`, `knee_probe.py`, `pie_mix_frames.py`, 🆕 `anim_check.py`, `pie_anim_sheet.py`, 🆕 `make_laser_materials.py`, `add_laser_comps.py`, `pie_boss_laser_test.py`, 🆕 (11/20 홈 화면) `import_home_glb.py`, `home_nanite_off.py`, `import_home_ui_assets.py`, `build_home_ui.py`, `build_home_logic.py`, `build_home_level.py`, `pie_home_test.py`, `home_bounds_dump.py`, 🆕 (11/20 저녁 라커룸) `skin_fbx_prep.py`, `import_skins.py`, `skin_thumbs.py`, `locker_cam_preview.py`, `add_locker_cam.py`, `pie_locker_test.py`, `skin_pose_check.py`, 🆕 (11/22 보스 4-4) `build_boss44.py`, `pie_boss_part_test.py`, `boss44_part_material.py`, `boss44_import_tex.py`, `boss44_throw_path.py`, `bp_node_types_probe.py`, `bp_compile_check.py`, 🆕 (11/22 보스 4-5) `build_boss45.py`, `pie_boss_attack_test.py`, `boss45_punch_path.py`, `boss45_icon_cap.py`, `boss45_types_probe.py`, `boss45_burst_probe.py`, `editor_window_check.py`, 🆕 (11/22 오후 태엽 게이지) `ui_gauge_probe.py`, `ui_gauge_size.py`, 🆕 (11/22 저녁 보스 4-6) `build_boss46.py`, `pie_boss_exit_test.py`, `boss46_survey.py`, `boss46_probe2.py`, `boss46_gs_probe.py`, `boss46_types_probe.py`, `boss46_mesh_check.py`, `boss46_cam_probe.py`, `boss46_leafbox_probe.py`, 🆕 (11/22 밤 웹캠) `cam_diag_info.py`, `cam_probe.py`, `cam_probe_launch.py`, `pie_camera_drop_test.py`, 🆕 (11/22 밤 레이저) `laser2_probe.py`, `laser2_probe2.py`, `build_laser2.py`, `pie_boss_laser2_test.py`, 🆕 (11/23 허리 돌리기 카드) `build_warmup_card.py`, `pie_warmup_card_test.py`, 🆕 (11/24 새 시안 홈 · 라커룸 · 훈련소) `home_fix1.py`, `save_guard.py`, `home2_prep.py`, `build_home2_logic.py`, `locker2_prep.py`, `locker2_backdrop.py`, `build_locker2_logic.py`, `setup2_prep.py`, `build_setup2_logic.py`, `pie_setup_test.py`, 🆕 (11/24 훈련 중) `train_backdrop.py`, `hud2_prep.py`, `build_train_logic.py`, `pie_train_test.py`, 🆕 (11/24 완료 · 기록 · 보상) `done_backdrop.py`, `bp_build_helpers.py`, `build_train_record.py`, `popup_prep.py`, 🆕 (11/25 런지) `pose_replay.py` (보통 파이썬), 🆕 (11/25 배경 그림) `home_backdrops2.py`, `pie_backdrops_plan.py`, `changed_since.py`) + `README.md` |
| `Docs/AI_Handoff/images/` | 🆕 (11/17 밤) 문서용 그림: `boss_arena_plan.png` (보스 공터 위에서 본 그림), `boss_arena_cam.jpg` (Cam_Boss 화면), `cue_lines_check.jpg` (대사 알림 캡처), 🆕 `boss_intro_strip.jpg` (보스 등장 연출 캡처 6장), `boss_intro_talk.jpg` (드론 눈 빨강 + 대사), 🆕 `subtitle_mockups.jpg` (자막 시안 A·B·C), `subtitle_check.jpg` (새 자막 Play 캡처), 🆕 `hideline_check.jpg` (HideLine 고친 뒤 TrackLost / TrackOk 캡처), 🆕 `boss_input_check.jpg` (4-1 보스전 입력: 왼·오른쪽 줄, 스쿼트 버티기, 점프), 🆕 `boss_polish_check.jpg` (4-1 다듬기: 카메라 전/후, 놀람, 깡총), `boss_cam_candidates.jpg` (보스 카메라 후보 4개 × 3줄), 🆕 `boss_wind_check.jpg` (4-2 바람: 버팀 성공·가만히 실패·나눠서 버팀 + 카드 게이지 확대), 🆕 `boss_push_check.jpg` (바람에 밀리기), `mixamo_windback_preview.jpg` (믹사모 1번을 게임 버니에 입힌 모습), 🆕 `mixamo_leg_flip_fix.jpg` (믹사모 1번 오른다리 튐 고치기 전/후, 프레임 8 ~ 13), 🆕 `mixamo_anim_sheet.jpg` (믹사모 14개를 게임 버니에 입힌 모습, 애니마다 5장), `boss_anim_check.jpg` (보스전에 끼운 Brace · KnockDown · Walk · FightIdle Play 캡처), 🆕 `boss_laser_test.jpg` (4-3 레이저 Play 12장), 🆕 `home_screens_compare.jpg` (홈 화면 5개: 시안 ↔ Play), `home_ui_parts.jpg` (시안에서 잘라 낸 UI 그림 47장), `home_level_plan.jpg` (L_Home 위에서 본 배치), 🆕 `locker_screens.jpg` (라커룸 Play 8장: 홈 → 라커룸 → 착용 → 잠금 모습 → 메인 스테이지), `locker_turn_skins.jpg` (돌린 모습 + 카드를 고르면 정면 · 의상 5벌), `locker_skins.jpg` (카드 그림 6장), `skin_poses.jpg` (의상 6벌 × 달리기 · 스쿼트 · 승리 포즈 확인), 🆕 `boss_part_test.jpg` (보스 4-4 Play 12장: 상자 터짐 → 부품 → 줍기 → 던지기 → 기절 → 재부팅 · 못 던졌을 때), 🆕 `boss_part_ui_check.jpg` (4-4 UI 확인 6장: 카드 · 아이템 칸 · 성공 · 기절 · 재부팅), `boss_attack_test.jpg` (보스 4-5 Play 12장: 체력바 → 버니 공격 카드 → 펀치 · 팍! → 체력 5 → 2바퀴째 → 체력 0 → 떨어짐 → 승리), 🆕 `gauge_size.jpg` (태엽 게이지 크기 전 1.4 / 후 1.15), 🆕 `warmup_card_check.jpg` (허리 돌리기 카드: UI 팀 카드와 나란히 + 메인 시작 화면 · 워밍업 행동 카드, 카메라 미리보기는 가림), 🆕 `setup_compare.jpg` (11/24 훈련소 설정: 시안 n04 · n05 와 Play 나란히 + 6개 넣었을 때), 🆕 `train_compare_n06.jpg` · `train_compare_n07.jpg` · `train_states.jpg` (11/24 훈련 중), 🆕 `done_compare_n08.jpg` · `record_compare_n09.jpg` · `reward_compare_n10.jpg` (11/24 밤 완료 · 기록 · 보상: 위 시안, 아래 Play — 카메라 칸 가림) · `done_states.jpg` (새 의상 띠 · 운동 6개 · 6주 달 · 설정 위 기록 · 보상 8일 · 28일), 🆕 `lunge_hud.jpg` (11/25 런지 중 HUD: 알약 "왼발 8 · 오른발 0", 버니 대사 — 카메라 칸 가림), 🆕 `home_backdrops_final.jpg` (11/25 저녁 홈 맵 배경 그림: 홈 · 설정 · 훈련 중 · HUD 끈 모습 · 완료 · 라커룸 Play, 카메라 칸 가림) · `home_backdrops_train_vs_mockup.jpg` (훈련 중 시안 ↔ Play), 🆕 (12/03 밤) `shadow_vent_test.jpg` (섀도우 · 환풍구 · 눈 X Play 사진 6장, HANDOFF.md 29-8) |
| `Config/` | `DefaultEngine.ini`, `DefaultGame.ini`, `DefaultEditor.ini`, `DefaultInput.ini`, `DefaultEditorPerProjectUserSettings.ini`, `Layouts/` |
| `Content/` | 게임 에셋 (아래 3장) |
| `Plugins/JellyGymBridge/` | 우리 C++ 플러그인 (아래 4장) |
| `Source/Capstone1_Project/` | 빈 C++ 모듈 (플러그인 빌드용으로만 있음). Target.cs 두 개는 `BuildSettingsVersion.Latest` |
| `Tools/vision/` | **지금 게임이 실제로 쓰는** 파이썬 자세 인식 (아래 5장) |
| `Tools/FittoryAI/` | 10월 중순 받은 AI 번들(학습 모델·수집기·문서). **지금 자동 실행에는 안 씀** (아래 6장) |
| `AUTO_RECOGNITION_20261016.txt` | 10/16 자동 인식 변경 안내문 |
| `Capstone1_Project.uproject.before_fittory` | 플러그인 넣기 전 uproject 백업 |
| `UpgradeLog.htm`, `*.sln`, `*.slnx`, `.vs/`, `Binaries/`, `Intermediate/`, `Saved/`, `DerivedDataCache/` | 자동 생성물 — Git 제외. 🆕 `Saved/ClaudeSurvey/` = Claude가 쓰는 임시 파일(스크립트·덤프), `Saved/Fittory/Runtime/<id>/runtime.log` = 파이썬 자동 실행 로그, 🆕 `Saved/ClaudeDiag/` = 웹캠 진단 결과 (11/22) |
| `Backup/` | 예전 백업 폴더 |

### 설정 값 중 중요한 것
- `DefaultEngine.ini`
  - `GameDefaultMap=/Game/_Jelly/Maps/L_JellyRoom` (게임 실행 시 맵 = 튜토리얼. 🆕 메인 스테이지 L_MainStage는 에디터에서 열고 Play)
  - `EditorStartupMap=/Game/Levels/L_Art` (에디터 켤 때 열리는 맵 — 팀원 아트 맵. ⚠️ 절대 저장하지 말 것)
  - `GlobalDefaultGameMode=BP_ThirdPersonGameMode` (템플릿 기본값. L_JellyRoom의 World Settings 게임 모드는 MCP로 확인 필요 — `BP_JellyGameMode` 일 가능성 높음)
  - 렌더: Lumen(GI·반사), Virtual Shadow Map, Ray Tracing, Substrate 켜짐, DX12 SM6 → **사양 많이 탐** (내장 그래픽에서 느린 이유)
- `DefaultGame.ini`
  - `[/Script/JellyGymBridge.FittoryRuntimeSubsystem]` `bAutoStart=True`, `bAllowCameraHUD=False`, `RuntimeDirectory=Tools/vision`, `PythonExecutable=C:/Miniconda3/envs/jelly/python.exe`, `StartupTimeoutSeconds=90.0`
- `.gitignore`: Binaries, DerivedDataCache, Intermediate, Saved, Build, .vs, *.sln, *.slnx, 플러그인 Binaries/Intermediate, __pycache__, *.pyc, `Tools/FittoryAI/_preview_debug/`, `FittoryAutoStartBackups/`, UpgradeLog.htm, `*~`

---

## 2. 레벨(맵)

| 맵 | 용도 |
|---|---|
| `/Game/_Jelly/Maps/L_JellyRoom` | **튜토리얼 맵** (World Partition — 액터가 `__ExternalActors__/_Jelly/Maps/L_JellyRoom/` 에 따로 저장됨). 패키지 실행 때 기본 맵 |
| 🆕 `/Game/_Jelly/Maps/L_MainStage` | **메인 스테이지** (11/14~). L_Art 복제 + 180° 회전, 레인 폭 460, 끝 X 49635, 챌린지 트리거 20개, 보스 드론. 🆕 (11/17 밤) 끝에 보스 공터(아웃라이너 `BossArena`, `Cam_Boss` 🆕 11/18 (49850, 110, 620), 🆕 `BP_BossArena`) + 계단 + 문(X 52782). World Partition 아님 (파일 하나). HANDOFF.md 11장·14-10 |
| 🆕 `/Game/_Jelly/Maps/L_Home` | **홈 화면 맵** (11/20). 모델러 GLB로 만든 밤 공장 + 왼쪽 버니 + 카메라 3개(`HomeCam`, `HomeCamTrain`, 🆕 라커룸 `HomeCamLocker`) + `HomeManager`(BP_HomeManager). World Settings GameMode Override `GM_Home`. World Partition 아님. 액터 23개 모두 태그 `HomeBuild` (`claude_tools/build_home_level.py` 로 다시 만듦). 게임 기본 맵은 아님 (에디터에서 열고 Play). HANDOFF.md 15장. 🆕 (11/24) `HomeCamLocker` 에 후처리 `M_Home_LockerBackdrop` (라커룸 방 그림), `Home_Bunny` Render CustomDepth 켬 (18-4). 🆕 (11/24 5단계) `HomeCamTrain` (−520.4, −220.2, 155) FOV 55 + 후처리 `MI_Home_GymBackdrop` (체육관 그림), `HomeManager` 인스턴스 `ExKinds` · `ExAnims` · `ExCues` · `TrainYaw` 60 · Auto Receive Input Player 0 (18-6). 🆕 (11/24 밤 6단계) 카메라 하나 더 `HomeCamDone` (−428.7, −17.9, 160.2) Yaw 0 FOV 55 + 후처리 `MI_Home_DoneBackdrop` (태그 `HomeBuild`), `HomeManager` 인스턴스 `DoneCam` · `DoneYaw` 66 · `RewardDays` · `ExKcal` · `SkinNames` · `DoneLoop` (18-7). 🆕 (11/25 저녁) 다섯 화면 모두 배경 = 그림: `HomeCam` (−376.7, 120.4, 178) Yaw −10 FOV 55 + 후처리 `MI_Home_HomeBackdrop`, `HomeCamTrain` → (−521.3, −216.7, 167.5), `HomeCamTrain` · `HomeCamDone` White Temp 9000. 3D 방은 그림 뒤에 남음 (버니 조명). ⚠️ `build_home_level.py` 다시 돌리지 마 (HANDOFF.md 19장) |
| `/Game/_Jelly/Maps/Start_squence` | 시작 인트로 레벨 시퀀스 (지금 흐름에서는 안 씀) |
| `/Game/Levels/L_Art` | 팀원이 만드는 아트(배경) 맵. **저장 금지** |
| `/Game/Levels/L_Start` | 시작 화면 맵 (팀원 담당, 아직 게임 흐름에 연결 안 됨) |
| `/Game/_Jelly/L_FittoryTest` | 예전 미션 구역 시험용 맵 (옛 웹소켓 FittoryMissionZone, HANDOFF.md 12장) |

---|---|
| `/Game/_Jelly/Maps/L_JellyRoom` | **메인 게임 레벨** (World Partition — 액터가 `__ExternalActors__/_Jelly/Maps/L_JellyRoom/` 에 따로 저장됨) |
| `/Game/_Jelly/Maps/Start_squence` | 시작 인트로 레벨 시퀀스 |
| `/Game/Levels/L_Art` | 팀원이 만드는 아트(배경) 맵 |
| `/Game/Levels/L_Start` | 시작 화면 맵 (팀원 담당) |
| `/Game/_Jelly/L_FittoryTest` | 예전 미션 구역 시험용 맵 |

---

## 3. Content 에셋 전체 목록

(ThirdPerson 템플릿, `LevelPrototyping`, `Characters/Mannequins`, `__ExternalActors__` 는 생략 — 템플릿 기본 에셋이거나 자동 저장 파일)

### 3-1. 폴더별 역할
- `_Jelly/Blueprints` — 게임 로직 블루프린트 전부
- `_Jelly/UI` — 위젯, `_Jelly/UI/Textures` (옛 UI 그림), `_Jelly/UI/Textures/Tutorial` (UI 팀 최신 그림, 🆕 + 허리 돌리기 카드 2장은 Claude가 만듦 11/23), `_Jelly/UI/Textures/TutorialFlow` (튜토리얼 시작·끝 그림, 11/13), `FailFX` (빨간 가장자리), 🆕 `MainStage` (메인 시작 화면 제목), 🆕 `GameOver` (게임오버 제목·버튼), 🆕 `T_UI_Item_Gear` (보스 아이템 칸 아이콘, 11/22), 🆕 `T_UI_BossHP_Fill` · `T_UI_Drone_Icon` (드론 체력바 막대 · 아이콘, 11/22), 🆕 `GameOver/T_UI_StageClear_Title` (클리어 제목, 11/22 저녁), 🆕 `GameHUD` (게임 안 UI 새 시안 그림 `T_GH_*` 37장, 11/30)
- `_Jelly/Anims` — 리타깃 에셋 (IK Rig 5개 + Retargeter 3개. 🆕 V3용 `IK_BunnyV3` / `RTG_BunnyV3`, 🆕 11/18 밤 믹사모 새 버니용 `IK_BunnyMix` / `RTG_BunnyMixV3`, 🆕 11/28 팀원 운동 애니용 `IK_BunnyEx` / `RTG_BunnyExV3`)
- `_Jelly/Characters` — 예전 버니 버전들 (`SK_Bunny_v2`, `bunny_rigged`) — 지금 안 씀. 🆕 (12/08) `_Jelly/Characters/Shadow/` = **섀도우** (캡스톤 2 캐릭터, 지금은 라커룸 미리 보기만: `SK_Shadow` 140 cm · 버니와 같은 뼈 이름 + `Tail1`, `Anims/Idle_Shadow`)
- 🆕 `_Jelly/Opening` — (12/08) 튜토리얼 전 오프닝 영상: `MS_Opening` (파일 `Content/Movies/Opening.mp4`) · `MP_Opening` · `MT_Opening` · `WBP_Opening`
- 🆕 `_Jelly/Wake` — (12/13) 오프닝 다음 버니 깨우기 장면: 위젯 `WBP_BunnyWake` (영상 · 겹침 그림 · 상태 기계) · `WBP_WakeGo` (같이 가자 버튼), 영상 `MS_` · `MP_` · `MT_Wake01/02/03/06/07` (파일 `Content/Movies/Wake0n.mp4`), 소리 `S_Wake_Tick`, `Textures/` (`T_Wake_Neutral` · `KeySheet` · `MouthSheet` · `KeyArc` · `GoBtn` · `GoBtn_H`) — HANDOFF.md 61장
- `_Jelly/FX` — 증기 이펙트(`NS_Steam`, `M_Steam`), 카메라 흔들림 `CS_ChallengeFail` (11/13), 🆕 `CS_DroneThreat` (드론 돌진), 🆕 `M_Drone_EyeGlow` (드론 눈 빛, 11/17 밤), 🆕 `M_Boss_LaserBeam` · `M_Boss_LaserWarn` (드론 레이저 빔 · 바닥 빨간 경고, 11/20), 🆕 `M_Boss_Part` (금빛 부품) · `T_FX_DizzyStar` + `M_FX_DizzyStar` (기절 별, 11/22), 🆕 `T_FX_HitBurst` + `M_FX_HitBurst` (버니 펀치 "팍!", Disable Depth Test, 11/22), 🆕 `T_FX_ExitGlow` + `M_FX_ExitGlow` (문 밖 빛, Unlit, 11/22 저녁), 🆕 `T_FX_ShadowEye` + `M_FX_ShadowEye` (섀도우의 어둠 속 눈, Additive · 임시, 12/03 밤) · `T_FX_DroneXEye` + `M_FX_DroneXEye` (쓰러진 드론 눈 X, Translucent · 임시 — 🆕 12/04 부터 안 씀), 🆕 `NS_LaserImpact` (레이저가 닿은 바닥: 섬광 · 고리 · 녹은 자국 · 그을음 · 불꽃 · 연기 · 불씨, 12/04) + 머티리얼 `M_FX_SparkAdd` · `M_FX_GlowAdd` · `M_FX_RingAdd` · `M_FX_ImpactHot` · `M_FX_ImpactSmoke` · `M_FX_ImpactScorch` + 그림 `T_FX_SmokePuff` · `T_FX_Scorch`, 🆕 `NS_PartDust` (부품이 튕길 때 먼지 · 불꽃), `M_Drone_EyeGlow` 안에 렌즈 위 X 눈 (12/04), 🆕 (12/06) 드론 바람 공격: `NS_BossWind_Rotor` (프로펠러에서 버니 쪽 바람 줄기, `BP_Drone` `WindFx_*`) · `NS_BossWind_Dust` (바닥 먼지 · 부스러기 · 스치는 바람, `BP_BossArena` `WindDust`) + `M_FX_WindStreak` (줄기, Translucent) · `M_FX_RotorBlur` (회전 원판, `Blur` 0 ~ 1) + 그림 `T_FX_WindStreak` · `T_FX_RotorBlur` (HANDOFF.md 34장), 🆕 성공 효과 (12/06, HANDOFF.md 37장): `NS_Bunny_*` 4개 · `M_FX_Ghost` · `M_FX_AirRing` · `M_UI_SpeedLines` · `T_FX_AirRing` · `T_FX_SpeedLines` · `CS_Land`
- 🆕 `_Jelly/Home` — (11/20) 홈 화면 전부: 모델러 GLB 메시 5개 (`Home_ControlCabinet` · `Home_Conveyor_Long` · `Home_FactoryWall_L` · `Home_Floor` · `Home_WallLamp`, 각각 `<이름>/<이름>/StaticMeshes · Materials · Textures`), `Materials/` (`M_Home_*` 5개), `Textures/` (`T_Home_FloorMark`, `T_Home_SkyScreen`), `Blueprints/` (`GM_Home`, `BP_HomeManager`), `UI/` (위젯 5개), `UI/Textures/` (`T_UI_*` 47개, 시안에서 잘라 냄), `UI/Fonts/` (Noto Sans KR). 약 105 MB (HANDOFF.md 15장)
- 🆕 `_Jelly/Sound` — (11/28) 게임 소리: 분류 폴더 7개 (SoundWave 43개, `_loop` = 반복) + Sound Class `SC_BGM` · `SC_AMB` (BGM 아래) · `SC_SFX` · `SC_Voice` (SFX 아래) + Sound Mix `SM_Settings` (설정 볼륨) + `BOSS/SA_DroneHover` (드론 3D 감쇠). 어디서 나는지는 HANDOFF.md 22-5 🆕 (11/30) `VOICE/BUNNY` · `VOICE/DRONE` 목소리 55개 (`SC_Voice`) + Sound Mix `SM_VoiceDuck` (목소리가 날 때 다른 소리 줄이기). 어디서 무슨 대사인지는 HANDOFF.md 23-4 🆕 (12/04) `BGM/` 배경 음악: 웨이브 `BGM_01` ~ `08` (PCM, `SC_BGM`) + 게임이 트는 MetaSound `MS_BGM_01` ~ `08` (반복 구간 Loop Start · Duration). 어디서 무슨 곡인지는 HANDOFF.md 31-2
- `_Jelly/Props` — Meshy로 만든 공장/장난감 프롭 (🆕 11/17 기준 51종, 아래 3-4), 🆕 `Vent/` (12/03 밤, 보스 공터 임시 환풍구 — HANDOFF.md 29-3), 🆕 `BossBattle/` (12/06 새벽, 기획팀 보스방 모델 6개 = 끝 벽 · 문짝 · 환풍구 덮개 · 바닥 판 2 · 난간 — HANDOFF.md 32-4)
- 🆕 `_SourceArt/bunny_v3` — **지금 쓰는 버니 `SK_Bunny_V4`** (등에 KeySocket) + `SK_Bunny_V3`, 재질·텍스처, `Anims/` (V3 애니 10개 + 워밍업 4개), `Key/` (태엽 열쇠 `SM_WindKey`)
- 🆕 `_SourceArt/Drone` — 보스 드론 메시(몸통·링·마운트·로터) + `Textures/`
- `_SourceArt/bunny_final` — 옛 버니 `SK_Bunny_F` (Meshy "Patchwork Bandit Bunny") + `rigging_demo` — 🆕 이제 안 씀
- `_SourceArt/Bunny` + `/anim` — 옛 버니(`SK_Bunny`, 믹사모 리그)와 믹사모 원본 애니메이션 (리타깃 원본)
- 🆕 `_SourceArt/BunnyMix` — (11/18 밤) 믹사모 캐릭터 BUNNY_FOR_MIXAMO의 몸·뼈 `SK_BunnyMix` + 믹사모 원본 애니 `Boss_*` (🆕 14개: WindBack, WindLean, Brace, Walk, KnockDown, GetUp, Hit, DodgeLeft/Right, PickUp, Throw, FightIdle, Punch, Victory). 게임 버니용은 `bunny_v3/Anims/Boss_*_V3` (HANDOFF.md 14-17, 14-18). 🆕 (11/22) `Boss_Throw` 는 제자리(In Place)로 다시 가져옴 (14-21)
- 🆕 `_SourceArt/BunnyEx` — (11/28) 모델링 팀원이 고친 버니 (`Bunny_Exercises.fbx`, 뼈 V4 + `Tail`, 다리 바인드 자세 다름) `SK_BunnyEx` (머티리얼은 회색 `DefaultMaterial`) + 팀원 원본 애니 `Ex_*` 8개 (운동 4 + 돌리기 4, 24 fps). 훈련소용은 `bunny_v3/Anims/Ex_*_V3` 4개 (HANDOFF.md 21장). 🆕 (12/03) + 만세 원본 `Ex_Victory` (v2 파일에서 애니만, HANDOFF.md 26장)
- `Characters` — 옛 버니 게임용 애니메이션 `*_F` (SK_Bunny_F용) — 🆕 이제 안 씀 (지금은 `_SourceArt/bunny_v3/Anims/*_V3`)
- `Input` — 템플릿 Enhanced Input
- `Developers/박권희`, `Collections` — 개인/컬렉션 폴더

### 3-2. 블루프린트 한 줄 설명
| BP | 역할 |
|---|---|
| `BP_GameManager` | OSC 수신(7000) → 메시지 분배 (🆕 보스전이면 BP_BossArena로, `DebugJumpToBoss` = B 키), 튜토리얼 시작 화면(ShowStartScreen / BeginTutorial), 🆕 메인 시작 화면(ShowMainStart / BeginMainStage / StartMainStage), 🆕 게임오버(ShowGameOver), 🆕 속도 램프(함수 UpdateStageSpeed), StartRun, 테스트 키, 🆕 (12/04) 배경 음악 `SetMusic` · `StopMusic` · `MusicVolume` · `MusicLater` + 컨베이어 소리 `BeltOn` · `BeltOff` (HANDOFF.md 31-5). 변수 `IsMainStage`(레벨마다). 옛 웹소켓 컴포넌트 FittoryReceiver(안 씀) 🆕 (12/13) 버니 깨우기: `StartWake` · `WakeDone` · `BeginTutorialAwake` · `WakeSoundRestart`, 변수 `WakeOn` · `SkipWake` · `WakeWidget`, 컴포넌트 `WakeSound01/02/06`, 키 T (HANDOFF.md 61-6) |
| `BP_Player` | 플레이어(달리기·레인·점프·슬라이드), 챌린지, 태엽, 워밍업, 스쿼트 연습, 오블리크 연습, 튜토리얼 끝(TutorialEnd), 장애물에 닿았을 때(ObstacleHit), 🆕 메인(StartMainRun, GapLeap, OnJumpSquat, MainStageEnd, MainGameOver, 🆕 SayChallengeLine), 🆕 보스 공격에 맞음(BossDamage), 🆕 카메라 연출(점프 Yaw, 슬라이드 Pitch·Roll·FOV, 속도 FOV) 🆕 (12/13) `StartAwakeRun` (깨우기 뒤 태엽 꽉 찬 채로 출발) |
| `BP_Bunny` | 버니 캐릭터(레인 이동·휘청·슬라이드·Idle/Run 애니), 🆕 (11/20 저녁) BeginPlay 맨 앞에서 저장된 의상 입기(`LoadLocker` → `EquippedMesh`), 🆕 대사 `Say` (🆕 11/18부터 화면 아래 자막, 말풍선 컴포넌트는 지움), 🆕 SK_Bunny_V4 몸, 태엽 열쇠(WindKey, UpdateWindKey, WindKeyTurn — 🆕 허리 돌리기 1번 = 1바퀴, 첫 동작에 뒤돌기), 워밍업 시범(StartWarmupAnim / UpdateWarmup / StopWarmupAnim), 🆕 놀람 `PlayScared` (11/17 밤, 🆕 11/18 끝까지 넘어졌다가 거꾸로 일어남), 🆕 `LaneConstSpeed` (보스전 줄 이동을 일정 속도로) |
| 🆕 `BP_Drone` | 보스 드론 (로터 회전, 둥실둥실, BossIntro → UpdateIntro 상태 0~6), 🆕 눈 빛 `SetEyes`, 대사 `Talk` (🆕 11/18부터 화면 아래 자막) |
| 🆕 `BP_BossArena` | 보스전 진행 (11/17 밤). `StartIntro` 등장 연출 → `Phase` 1. 🆕 (11/18 오후) 보스전 입력 `BossStretch(Dir)` · `BossSquatDown` · `BossSquatUp` · `BossJumpSquat`, 🆕 깡총 `StartDodge` (`Dodging`), 🆕 4-2 드론 바람 공격 `StartWind` → Tick `WindUpdate` → `WindSuccess` / `WindFail` → `NextAttack`, 🆕 바람에 밀리기 `BunnyPush(Dt)` · `ReturnHome`, 🆕 믹사모 애니 `PlayKnockDown` (KnockDown · Walk · FightIdle, Brace는 11/19 되돌림), 🆕 4-3 드론 레이저 `StartLaser` → `FireLaser` · `LaserBlink` · `LaserFire` → `LaserEnd` (`PlayLaserHit`), 컴포넌트 `LaserBeam` · `LaserWarn`, `NextAttack` 바람 ↔ 레이저, 🆕 4-4 상자·부품·던지기·기절 `StartBoxBurst` · `BoxBurstFx` · `PartLanded` · `StartPickup` · `ShowItem` · `StartThrowPhase` · `DoThrow` · `PartHit` · `StunEnd` · `ThrowFail` + 함수 `FindPartBoxes` · `PartUpdate(Dt)` · `StunUpdate(Dt)`, 컴포넌트 `PartMesh` · `PartLight` · `BurstBox` · `BoxFlash` · `BoxSmoke` · `Star0~2`. L_MainStage에 1개 (BossCam = Cam_Boss). HANDOFF.md 14-11 · 14-14 · 14-15 · 14-16 · 14-17 · 14-18 · 14-19 · 14-20 · 14-21. 🆕 4-5 버니 공격 + 드론 체력바 `ShowBossHP` · `StartAttackTurn` · `DoPunch` · `PunchHit` · `EndAttackTurn` · `DroneDefeated` + 함수 `HitUpdate(Dt)`, 컴포넌트 `HitBurst` · `HitLight`, 체력바 위젯 `HPWidget` (`WBP_BossHP`). HANDOFF.md 14-23. 🆕 4-6 쓰러짐 · 탈출 · 클리어 `DroneDefeated` (다시) · `ExitSequence` · `ShowStageClear` + 함수 `FindExitDoor` · `PrepareExitDoor` · `ExitUpdate(Dt)`, 컴포넌트 `ExitCam` · `DoorHinge` · `ExitLeaf` · `ExitFrame` · `DoorGlow` · `DoorLight`, 변수 41 (★ 29개는 레벨 디테일에서 손볼 수 있음). HANDOFF.md 14-25. 🆕 (11/22 밤) 레이저 두 눈에서 두 줄: 컴포넌트 `LaserBeam2`, 변수 `EyeL` · `EyeR` · `LaserWidth` · `BeamsOn` · `BeamAim`, 함수 `PlaceLaserBeams` · `AimLaserBeams` · `HideLaserBeams` · `FollowLaserBeams` (Event Tick). HANDOFF.md 14-26 |
| 🆕 `BP_MainStageEndZone` | 메인 끝 트리거 (Box만). L_MainStage X 49635 → BP_Player MainStageEnd → 드론 BossIntro |
| 🆕 `BP_BunnyGhost` | (12/06, 🆕 12/07 부터 안 쓰임 — 기획팀 의견으로 잔상 뺌, HANDOFF.md 39장) 성공한 줄 이동 · 보스 깡총의 잔상 하나: Poseable Mesh `Ghost` 가 버니 메시 · 자세를 복사 (`InitGhost`), `M_FX_Ghost` 로 0.3초 동안 옅어지고 사라짐. 버니 `SpawnGhosts` 가 3개 만듦 (HANDOFF.md 37장) |
| `BP_Jelly` | 🆕 실제로는 ObjectRedirector (예전 이름 → BP_Bunny). 레벨의 버니 라벨이 `BP_Jelly` 인 이유. GameManager 변수 이름도 JellyRef |
| `BP_JellyGameMode` | 게임 모드 |
| `BP_ObstacleTrigger` | 챌린지 트리거 박스 (Action 값: stretch_right / stretch_left / squat / 🆕 jumpsquat_right / jumpsquat_left). L_JellyRoom 3개, 🆕 L_MainStage 20개 |
| `BP_SquatZone` | 스쿼트 반복 구간 |
| `BP_ObliquePracticeZone` | 오블리크 연습 시작 트리거 (Box만). L_JellyRoom (3020, 0, 0)에 1개 (11/9) |
| `BP_TutorialEndZone` | 튜토리얼 끝 트리거 (Box만). L_JellyRoom (13400, 0, 0)에 1개 → BP_Player `TutorialEnd` (11/13) |
| `BP_Obstacle`, `BP_Obs_High`, `BP_Obs_Low`, `BP_Obs_Pillar`, `BP_Obstacle_Teddy` | 충돌 장애물 (닿으면 ObstacleHit). L_JellyRoom에 Teddy 1개만, L_MainStage에는 없음 |
| 🆕 `GM_Home` | (11/20, `/Game/_Jelly/Home/Blueprints/`) 홈 화면 게임 모드: 폰 없음, HUD 기본. L_Home World Settings의 GameMode Override |
| 🆕 `BP_HomeManager` | (11/20, `/Game/_Jelly/Home/Blueprints/`) 홈 화면 진행: BeginPlay에 `WBP_Home` + `HomeCam` + 마우스 커서 + 🆕 `LoadSkins` (저장된 의상), `StartTraining` / `StopTraining` (TrainCam ↔ HomeCam 0.8초, 버니 스쿼트 ↔ 대기, Yaw 90 ↔ 42.1 — 🆕 Tick이 `TurnYaw` 로 부드럽게 돌림). 🆕 라커룸: `StartLocker` / `StopLocker` (HomeCamLocker ↔ HomeCam), `ApplySkin` · `EquipSkin` · `TurnBunny` · `PlayShowAnim`. 변수 `HomeCam` · `TrainCam` · `LockerCam` · `Bunny` · `IdleAnim` · `SquatAnim` · `ShowAnim` · `HomeYaw` · `TrainYaw` · `LockerYaw` · `TurnYaw` · `HomeWidget` · `SkinMeshes` · `Save` · `CurrentSkin` · `SkinUnlocked` · `bUnlockAll` · `bLockerOn`. L_Home에 1개. HANDOFF.md 15-6 · 16-7 🆕 (11/24 3단계) 의상 잠금: `bUnlockAll` false, `RewardOrder` · `SkinsVersion`, `UnlockNextSkin` (K) · `RelockSkins` (L), Auto Receive Input = Player 0, `StartLocker` / `StopLocker` = 짧은 검은 페이드 (HANDOFF.md 18-4) 🆕 (11/24 4단계) 운동 목록 `ExNames` · `ExCounts` · `ExReps` · `ExTags` · `ExIcons` (0 스쿼트 · 1 점프 스쿼트 · 2 런지 · 3 오블리크 · 4 와이드 스쿼트) + `BaseRoutine` · `MaxRoutine`, 오늘의 훈련 `Routine` · `RoutineFixed` · `RoutineVersion` (+ `bAddOk`), 함수 `ResetRoutine` · `EnsureRoutine` · `RoutineAdd` · `RoutineRemove` · `RoutineMoveUp` (HANDOFF.md 18-5) 🆕 (11/24 5단계) 훈련 진행: BeginPlay 에 OSC 서버 0.0.0.0:7000 (`HomeOSC`, EndPlay 에서 Stop) → `HandleMotion(Motion, Dir)`, 세는 법 `ExKinds` · 시범 애니 `ExAnims` · 대사 `ExCues`, 상태 `TrainOn` · `TrainPaused` · `TrainBlocked` · `TrainSwitching` · `TrainDone` · `TrainIdx` · `CurEx` · `CurKind` · `CurTarget` · `TrainCount` · `TrainLeft` · `TrainRight` · `TrainTime` · `TrainLine` · `ToastText` · `ToastSeq` · `TrainVersion` 등, 함수 `ResetSession` · `SetCur` · `AddRep` · `Counted` · `BeginSwitch` · `NextExercise` · `SkipExercise` · `PauseTrain` · `ResumeTrain` · `TrainTick` · `FinishExit` · `TrainToast`, 키 U J I O N E, `TrainYaw` 60 (HANDOFF.md 18-6) 🆕 (11/24 밤 6단계) 기록 · 보상: 변수 `TrainSave` (SG_Training) · `SaveVer` · `StartMin` · `LastKcal` · `LastSec` · `NewSkin` · `RewardDays` · `ExKcal` · `SkinNames` · `DoneCam` · `DoneYaw` · `DoneLoop`, 함수 `DayNumOf` · `NowInfo` · `LoadTraining` · `SaveTraining` · `RoutineSum` · `AddSession` · `UpdateRewards` · `RecordSession` · `MarkStart` · `AddTestDay` (D) · `ResetTraining` (L), 이벤트 `ShowDone`, `FinishExit` = `RecordSession` ▷ `ShowDone` (HANDOFF.md 18-7). 🆕 (12/04) 배경 음악 `SetMusic` · `StopMusic` · `MusicVolume` · `MusicLater` (홈 화면 위젯들이 Event Construct 에서 부름, HANDOFF.md 31-5) |
| 🆕 `SG_Locker` | (11/20 저녁, `/Game/_Jelly/Home/Blueprints/`) SaveGame: `EquippedSkin` · `EquippedMesh` · `Unlocked[]`. 저장 칸 `Locker`. HANDOFF.md 16-6 |
| 🆕 `SG_Training` | (11/24 밤, `/Game/_Jelly/Home/Blueprints/`) SaveGame: 훈련한 날 `Days` (날 번호, 겹침 없음) + 기록 1건 = 같은 칸 `SessDay` · `SessStart` · `SessEnd` (그날 몇 분째) · `SessSec` · `SessKcal` · `SessText`. 저장 칸 `Training`. HANDOFF.md 18-7 |
| 🆕 `BFL_Locker` | (11/20 저녁) 블루프린트 함수 라이브러리: `LoadLocker` · `SaveLocker` · `UnlockSkin(Index)` (나중에 퀘스트·스테이지 보상에서). HANDOFF.md 16-6 · 16-7 |
| 🆕 `SG_Settings` | (11/27, `/Game/_Jelly/Home/Blueprints/`) SaveGame: `BgmVolume` 0.6 · `SfxVolume` 0.8 · `BunnySubtitle` true. 저장 칸 `Settings`. HANDOFF.md 20-4 |
| 🆕 `BFL_Settings` | (11/27) 함수 라이브러리: `LoadSettings` · `SaveSettings` · `BunnySubtitleOn`, 🆕 (11/28) `ApplyVolumes(Bgm, Sfx)` (Sound Mix Class Override + Push) · `ApplySound()` (저장값으로) — HANDOFF.md 22-3 |

### 3-3. 위젯
| 위젯 | 역할 |
|---|---|
| `WBP_Subtitle` | 메인 HUD (자막(🆕 11/18 영화 자막 `ShowLineAs`, 🆕 `HideLine` = 자막만 지움)·카운트다운·카드·🆕 카드 안 시간 막대(🆕 보스 바람 땐 `SetHoldBar` 로 채우는 게이지)·태엽·튜토리얼 이름표·증기·운동 패널·🆕 카메라 패널) |
| `WBP_SpeechBubble` | 🆕 버니 머리 위 말풍선 (`ShowLine`, 11/17 밤) — 🆕 11/18부터 안 쓰임 |
| `WBP_DroneTalk` | 🆕 드론 대사 상자 (`ShowLine`, 한 글자씩, 11/17 밤) — 🆕 11/18부터 안 쓰임 |
| 🆕 `WBP_BossItem` | (11/22) 보스전 왼쪽 위 아이템 칸 (금빛 톱니바퀴 + "부품 획득!"). `ShowGot` (튀어나옴) · `UseItem` (줄어 사라짐), BP_BossArena `ShowItem` 이 만듦. HANDOFF.md 14-21 |
| 🆕 `WBP_BossHP` | (11/22) 보스전 오른쪽 위 드론 체력바 (10칸 + 드론 아이콘, 태엽 게이지와 같은 줄). `ShowBar(Max, Now)` (미끄러져 들어옴) · `SetHP(Now)` (빨간 막대 + 연노랑 막대가 따라 줄어듦, 흔들림 · 번쩍) · `HideBar`, BP_BossArena `ShowBossHP` 가 만듦. HANDOFF.md 14-23 |
| 🆕 `WBP_StageClear` | (11/22 저녁) 스테이지 클리어 화면. 부모 `WBP_GameOver` (판 · 버튼 · Enter · 진행도 그대로) + 변수 `WindLeft` · `WindTotal` + 함수 `ApplyClear` (제목 그림 · 한 줄 · 남은 태엽 · 칸 5개 · 어두운 테두리). BP_BossArena `ShowStageClear` 가 만듦. HANDOFF.md 14-25 |
| 🆕 `WBP_StageClear2` | (11/27) 새 스테이지 클리어 화면 (지금 쓰는 것). 🆕 (12/09) 동작 리포트로 다시: 카드 3장 (횟수 + 고리 `M_UI_Ring`: 자세 점수 · 성공률) · 훈련소 추천 · 칼로리 · 훈련소 가기 (`GoTraining` = L_Home?Training) · 홈으로 (`GoHome`) · 다시 플레이 (`Retry`). `BP_BossArena.ShowStageClear` 가 만듦. HANDOFF.md 20-6 · 45장 |
| `WBP_WindGauge` | 태엽 5칸 + 실패 효과. HUD (`WBP_Subtitle` 의 `WindGauge`) 에서 Render Scale 🆕 1.15 (11/22 오후, 전 1.4). HANDOFF.md 14-24 🆕 (11/30) 시안 m05: 남색 막대 + 금색 열쇠 + 칸 그림 `T_GH_Gauge_*` (912×124, HUD 폭 728 px) |
| `WBP_ExercisePanel` | 운동 연습/실전 패널 (11/5 MCP로 만듦) 🆕 (11/30) 시안 m07: 563×767 판, 3:4 칸 두 개, 개수 `CountNow` · `CountMax` |
| `WBP_Counter` | 예전 카운터 위젯 (지금 거의 안 씀) |
| `WBP_TutorialStart` | 🆕 Play 하면 뜨는 튜토리얼 시작 화면 (플레이 시작 버튼, 11/13). 🆕 (11/30) 시안 m06: 흐린 뒤 화면 + 단계 4칸, 변수 `ShowLunge` (4번째 칸 장애물 / 런지) |
| `WBP_TutorialClear` | 🆕 튜토리얼 끝 "튜토리얼 완료!" 배너 (11/13). 🆕 (11/30) 시안 m08: 판 + `HomeButton` (`GoHome` → L_Home) · `RetryButton` (`Retry` → L_JellyRoom) |
| `WBP_DamageFlash` | 🆕 챌린지 실패 때 화면 가장자리 빨간 깜빡임 (11/13) |
| 🆕 `WBP_SpeedLines` | (12/06) 메인 달리기 속도선: 화면 전체 Image `Lines` (`M_UI_SpeedLines`), `SetStrength(Value)`. `BP_GameManager` 가 `StartRun` 에서 만들고 (ZOrder −2) Tick 의 `UpdateSpeedLines` 가 세기를 정함 (HANDOFF.md 37장) |
| `WBP_MainStageStart` | 🆕 메인 스테이지 시작 화면 (코스 소개 4칸·규칙·시작 버튼, 11/16). 🆕 (11/30) 시안 m09: "챕터 1 · 폐기 레일" 판 + 출발하기 + 집 `HomeButton` (→ L_Home), 코스 소개는 없어짐 |
| `WBP_GameOver` | 🆕 메인 게임오버 (진행도·통과 수·다시 하기·홈, 11/16). 🆕 (11/22) `LineText` · `WindText` 변수 켬 = 자식 `WBP_StageClear` 가 씀 |
| `WBP_CameraView` | 🆕 카메라 화면 (부모 C++ JellyCameraPanelWidget, 11/17). 🆕 (11/30) `Frame` > `Fit` (ScaleToFill) > `CameraImage` = 칸을 덮음 |
| `WBP_CameraPanel` | 🆕 "카메라 미리보기" 판 (WBP_Subtitle 오른쪽 위, 11/17). 🆕 (11/30) 시안 m10: 제목 없이 카메라가 판을 채움 |
| 🆕 `WBP_Home` | (11/20, `/Game/_Jelly/Home/UI/`) 홈: 위 막대(로고·플레이·라커룸·코인·설정), 오른쪽 플레이 판(스토리·배틀·훈련소 탭, 챕터 1, 이어하기, 챕터 선택), 버니 이름표. 훈련소 탭 → 훈련소 설정, 이어하기 → L_MainStage 🆕 (11/24) 새 시안: 코인 없음, 플레이 판 탭 스토리 / 훈련소 / 배틀 (잠금) — 스토리 ▶ 플레이하기 → L_MainStage · 챕터 선택 → `WBP_ChapterSelect`, 훈련소 ▶ 플레이하기 → 훈련소 설정 (HANDOFF.md 18-3) |
| 🆕 `WBP_ChapterSelect` | (11/24, `/Game/_Jelly/Home/UI/`) 챕터 선택: 배경 + "< │ 챕터 선택" + 가운데 금테 카드 + 양옆 카드 + 화살표 + ▶ 플레이하기. 챕터 3개 중 1만 열림 (2 · 3 은 자물쇠 · "곧 열려요" · 회색 "잠긴 챕터"). HANDOFF.md 18-3 |
| 🆕 `WBP_TrainingSetup` | (11/20) 훈련소 설정: 오늘의 훈련 목록 4줄 + 운동 추가 + 훈련 시작(→ StartTraining + HUD), 오른쪽 운동 추가 판(캐릭터 4, 운동 3), 아래 조작 안내. ← · 위 플레이 → 홈 🆕 (11/24) 새 시안 n04 · n05 로 다시: 체육관 배경, ← 훈련소 (→ 홈 훈련소 탭), 오늘의 훈련 / 추천 루틴 (줄 칸 6개 · ≡ 한 칸 위로 · − 더한 것만 · 5개부터 스크롤), + 운동 추가 → 판이 왼쪽으로 미끄러지고 오른쪽 운동 추가 판 (캐릭터 탭 · 버니 하체 4개 · "최대 6개" 안내), ▶ 훈련 시작. 위 막대 · 아래 조작 안내 없음. 함수 `Refresh` (HANDOFF.md 18-5). 🆕 (11/24 밤) 오른쪽 위 `TopRight` 선물 `Btn_Gift` · 달력 `Btn_Calendar` → 보상 · 기록 팝업 (18-7) |
| 🆕 `WBP_TrainingHUD` | (11/20, 🆕 11/24 5단계에 새 시안 n06 · n07 로 다시) 훈련 중: "오늘의 훈련 i / N" + 운동 수만큼 칸, 운동 배너 (`BannerEx0` ~ `4`) + 큰 횟수 / 목표, 오블리크 · 런지 알약, 운동 순서 6줄 (지금 · 끝냄 체크), 내 자세 보기 (`CamView` = `WBP_CameraView`, ^ / ˅ 접기), 초록 · 주황 알림, 버니 자막, 일시정지 팝업 (계속하기 / 홈 화면으로), 선물 · 달력 → 팝업 (떠 있으면 안 셈). 그래프는 매니저 값을 보고 `Refresh` (HANDOFF.md 18-6) |
| 🆕 `WBP_RewardPopup` | (11/20, 🆕 11/24 밤 새 시안 n10 으로 다시) 훈련 보상: 다음 보상 2장 (`Card0` · `Card1`: 의상 그림 흐림 / 선명, "N일차 보상", 자물쇠 / "획득 완료") + 이번 주 7칸 (`Stamp` 도장 · `Small` 고리 · `Big` + `GiftO` 주황 / `GiftG` 회청 선물 · `Label` "N일" · 선 `Line<k>On` / `Off`), X. 함수 `Refresh`, Tick 이 `SaveVer` 를 봄 (HANDOFF.md 18-7) |
| 🆕 `WBP_RecordPopup` | (11/20, 🆕 11/24 밤 새 시안 n09 로 다시) 훈련 기록: 달력 42칸 (`Day0` ~ `Day41` 버튼 = 날 고르기, ‹ › 달), 고른 날 "M월 D일 하루 합계" · 총 운동 시간 · 예상 소모 칼로리, "운동 내역 N건" + 기록 8칸 (시각 · 분 · 운동 글 · kcal, 최근 것부터), 빈 날 글, X. 함수 `Refresh` · `PickCell` · `MonthShift` (HANDOFF.md 18-7) |
| 🆕 `WBP_TrainComplete` | (11/24 밤) 훈련 완료 (n08): 왼쪽 위 "훈련소", 오른쪽 판 = ✓ 훈련 완료! · 🔥 예상 소모 칼로리 `KcalText` kcal · 🕒 총 운동 시간 `TimeText` · 운동 기록 (`RowScroll`, 줄 `Row0` ~ `Row5`) · 새 의상 띠 `NewSkinBand` · 홈 화면으로 `Btn_Home`. `BP_HomeManager.ShowDone` 이 만듦 (HANDOFF.md 18-7) |
| 🆕 `WBP_Locker` | (11/20 저녁) 라커룸: 위 막대(라커룸 주황), ← 라커룸, 왼쪽 선택한 의상 정보, 가운데 3D 버니 + 돌리기 버튼, 오른쪽 `내 의상` 카드 3×2 (고름 · 착용 중 · 잠김) + 착용하기. 홈 · 훈련소 설정의 `라커룸` 버튼에서 옴 (🆕 11/24 4단계부터 홈에서만). HANDOFF.md 16-5 · 16-7 🆕 (11/24) 새 시안 n11 · n12 로 다시: 제목 · 나가기, 캐릭터 판 (버니 · 고양이 · 로봇 잠금), 스킨 선택 가로 스크롤 `SkinScroll` 카드 6장 (잠긴 의상 = 회색 + 자물쇠 + "N일차 훈련 보상"), 장착하기 / 장착 중, 이름표. 돌리기 버튼 없음 (HANDOFF.md 18-4) |
| 🆕 `WBP_Settings` | (11/27) 설정: 배경음 · 효과음 슬라이더 · 버니 자막 스위치, 홈 ⚙ 로 홈 위에 뜸. HANDOFF.md 20-4 |
| 🆕 `WBP_BunnyWake` | (12/13, `/Game/_Jelly/Wake/`) 버니 깨우기 장면: 1920×1080 판 (ScaleBox) 에 영상 5개 · 누운 자세 섞기 상자 2개 (`MT_Wake01`) · 열쇠 · 입 그림판 · 떨림 선, HUD 아래 (ZOrder −1). 이벤트 `StartScene` · `RegisterFullBody` · `RegisterHipTurn` · `PressEnter` · `GoTogether`, 상태 `Phase` 0 ~ 7, Destruct 가 플레이어를 닫음. HANDOFF.md 61-5 |
| 🆕 `WBP_WakeGo` | (12/13) "같이 가자" 버튼 (`ShowButton` · `HideButton`) + 끝 검은 페이드 `FadeToBlack(Seconds)`, ZOrder 20. 🆕 (12/14) `FadeFromBlack(Seconds)` (검정 → 투명 뒤 스스로 지워짐, GM `WakeGoWidget` 이 부름) |

### 3-4. 에셋 이름 전체

> 🆕 2026-11-17 에디터 에셋 레지스트리로 다시 뽑음 (`claude_tools/list_assets.py`, 469개). ThirdPerson·LevelPrototyping·Mannequins·`__ExternalActors__` 는 뺌. 괄호 안은 클래스 (적힌 게 없으면 블루프린트·위젯·텍스처 등 이름으로 알 수 있는 것).

**/Game/Characters/** (10)

`A_Run_F`, `Air_Squat_Bent_Arms_F`, `Air_Squat_F`, `Arm_Circles_F`, `Idle_F`, `Jumping_F`, `Left_Strafe_F`, `Right_Strafe_F`, `Running_Slide_F`, `Stumble_Backwards_F`

**/Game/Input/** (2)

`IMC_Default`, `IMC_MouseLook`

**/Game/Input/Actions/** (4)

`IA_Jump`, `IA_Look`, `IA_MouseLook`, `IA_Move`

**/Game/Input/Touch/** (3)

`BPI_TouchInterface`, `UI_Thumbstick`, `UI_TouchSimple`

**/Game/Levels/** (2)

`L_Art` (umap), `L_Start` (umap)

**/Game/Levels/_GENERATED/윤형주/** (2)

`Boolean_81DA5206`, `Boolean_8731B30A`

**/Game/_Jelly/** (1)

`L_FittoryTest` (umap)

**/Game/_Jelly/Anims/** (6)

`IK_BunnyNew` (IK Rig), `IK_BunnyOld` (IK Rig), `IK_BunnySrcAuto` (IK Rig), `IK_BunnyV3` (IK Rig), `RTG_Bunny` (Retargeter), `RTG_BunnyV3` (Retargeter)

**/Game/_Jelly/Blueprints/** (19)

🆕 `BP_BossArena`, `BP_Bunny`, `BP_Drone`, `BP_GameManager`, `BP_Jelly` (리다이렉터), `BP_JellyGameMode`, `BP_Jelly_C` (리다이렉터), `BP_MainStageEndZone`, `BP_ObliquePracticeZone`, `BP_Obs_High`, `BP_Obs_Low`, `BP_Obs_Pillar`, `BP_Obstacle`, `BP_ObstacleTrigger`, `BP_Obstacle_Teddy`, `BP_Player`, `BP_SquatZone`, `BP_TutorialEndZone`, `Default__BP_Jelly_C` (리다이렉터)

**/Game/_Jelly/Characters/** (11)

`Image_0_jpg`, `M_Bunny`, `SK_Bunny_v2`, `SK_Bunny_v2_Skeleton`, `bunny_rigged`, `bunny_rigged_Anim`, `bunny_rigged_PhysicsAsset`, `bunny_rigged_Skeleton`, `normal`, `texture_0_metallic`, `texture_0_roughness`

🆕 `Shadow/` (12/08, HANDOFF.md 41-3): `SK_Shadow`, `SK_Shadow_Skeleton`, `T_Shadow_Body_Color` · `_Normal`, `T_Shadow_Clothes_Color` · `_Normal`, `T_Shadow_Head_Color` · `_Normal`, `T_Shadow_Shoes_Color` · `_Normal` (노멀은 Flip Green), `MI_Shadow_Body` · `Clothes` · `Head` · `Shoes` · `Zipper` (부모 `M_Skin_Tex`), `Anims/Idle_Shadow`

🆕 **/Game/_Jelly/Opening/** (12/08, HANDOFF.md 41-2): `MS_Opening`, `MP_Opening`, `MT_Opening`, `WBP_Opening`

🆕 **/Game/_Jelly/Wake/** (12/13, HANDOFF.md 61-3): `MS_Wake01` · `02` · `03` · `06` · `07`, `MP_Wake01` · `02` · `03` · `06` · `07`, `MT_Wake01` · `02` · `03` · `06` · `07`, `S_Wake_Tick`, `WBP_BunnyWake`, `WBP_WakeGo`, `Textures/`: `T_Wake_GoBtn`, `T_Wake_GoBtn_H`, `T_Wake_KeyArc`, `T_Wake_KeySheet`, `T_Wake_MouthSheet`, `T_Wake_Neutral`

**/Game/_Jelly/FX/** (🆕 12/09 폴더 파일 46개, `M_FX_ShadowLurk` · `M_FX_VentBackGlow` 더함)

`CS_ChallengeFail`, `CS_DroneThreat`, 🆕 `M_Drone_EyeGlow`, 🆕 `M_Boss_LaserBeam`, 🆕 `M_Boss_LaserWarn`, 🆕 `M_Boss_Part`, 🆕 `M_FX_DizzyStar`, 🆕 `M_FX_ExitGlow`, 🆕 `M_FX_HitBurst`, 🆕 `M_FX_DroneXEye` (12/04 부터 안 씀), 🆕 `M_FX_GlowAdd`, 🆕 `M_FX_ImpactHot`, 🆕 `M_FX_ImpactScorch`, 🆕 `M_FX_ImpactSmoke`, 🆕 `M_FX_RingAdd`, 🆕 `M_FX_RotorBlur`, 🆕 `M_FX_ShadowEye`, 🆕 `M_FX_ShadowLurk` (12/09, 환풍구 안 섀도우 몸), 🆕 `M_FX_VentBackGlow` (12/09 오후, 환풍구 구멍 안 뒤 빛), 🆕 `M_FX_SparkAdd`, 🆕 `M_FX_WindStreak`, `M_Steam`, 🆕 `NS_BossWind_Dust` (Niagara), 🆕 `NS_BossWind_Rotor` (Niagara), 🆕 `NS_LaserImpact` (Niagara), 🆕 `NS_PartDust` (Niagara), `NS_Steam` (Niagara), 🆕 `T_FX_DizzyStar`, 🆕 `T_FX_DroneXEye`, 🆕 `T_FX_ExitGlow`, 🆕 `T_FX_HitBurst`, 🆕 `T_FX_RotorBlur`, 🆕 `T_FX_Scorch`, 🆕 `T_FX_ShadowEye`, 🆕 `T_FX_SmokePuff`, 🆕 `T_FX_WindStreak`

🆕 **/Game/_Jelly/Home/** (11/20, 홈 화면 — HANDOFF.md 15장)

- `Blueprints/` (🆕 5): 🆕 `BFL_Locker`, `BP_HomeManager`, `GM_Home`, 🆕 `SG_Locker`, 🆕 `SG_Training`
- `Materials/` (5): `M_Home_Black`, `M_Home_FloorMark`, `M_Home_LampGlow2`, `M_Home_NavyWall`, `M_Home_SkyScreen`
- `Textures/` (2): `T_Home_FloorMark`, `T_Home_SkyScreen`
- `UI/` (🆕 8): 🆕 `WBP_ChapterSelect`, `WBP_Home`, 🆕 `WBP_Locker`, `WBP_RecordPopup`, `WBP_RewardPopup`, 🆕 `WBP_TrainComplete`, `WBP_TrainingHUD`, `WBP_TrainingSetup`
- `UI/Fonts/` (4): `F_NotoSansKR` (Font), `FF_NotoSansKR_Black`, `FF_NotoSansKR_Bold`, `FF_NotoSansKR_Medium` (FontFace)
- `UI/Textures/` (🆕 11/24 밤 6단계 완료 · 기록 · 보상 17 더 = 120: `T_UI_Done_Check` · `T_UI_Done_Flame` · `T_UI_Done_Clock` · `T_UI_Done_HomeDark` · `T_UI_Rec_Close` · `T_UI_Rwd_Stamp` · `T_UI_Rwd_GiftW` · `T_UI_RwdCard_Cook` · `Explorer` · `Police` · `Sailor` · `Winter` · `T_UI_RwdBlur_Cook` · `Explorer` · `Police` · `Sailor` · `Winter` / 11/24 저녁 에디터에서 센 전체 103 = 🆕 5단계 훈련 중 11: `T_UI_ExSq_Squat` · `T_UI_ExSq_JumpSquat` · `T_UI_ExSq_Lunge` · `T_UI_ExSq_Oblique` · `T_UI_ExSq_WideSquat` · `T_UI_Icon_Camera_O` · `T_UI_Icon_Home_O` · `T_UI_Icon_ChevUp` · `T_UI_Icon_ChevDown` · `T_UI_Icon_CheckG` · `T_UI_Icon_Warn` / 🆕 4단계 훈련소 설정 4: `T_UI_Gym_SetupBg` · `T_UI_SetupPanel9` · `T_UI_PanelShadow` · `T_UI_Ex_JumpSquat` / 🆕 2단계 홈 플레이 판 · 챕터 선택 10: `T_UI_Chapter1_v2` · `T_UI_TrainCard` · `T_UI_ChapterCard1` · `T_UI_ChapterCard2` · `T_UI_ChapterCard3` · `T_UI_ChapterSelect_Bg` · `T_UI_CardFrame_Gold` · `T_UI_CardFrame_White` · `T_UI_CardShade` · `T_UI_Icon_Dumbbell_D` / 🆕 11/24 새 라커룸 19: `T_UI_SkinHead_<6벌>` · `T_UI_SkinGray_<5벌>` · `T_UI_CharHead_Bunny` · `T_UI_CharSil_Cat` · `T_UI_CharSil_Robot` · `T_UI_SkinCard_Navy` · `T_UI_Icon_Lock2` · `T_UI_Badge_Check` · `T_UI_Icon_Exit` · `T_UI_Icon_Toolbox` / 47 + 🆕 라커룸 12: `T_UI_Skin_Default` · `Cook` · `Explorer` · `Police` · `Sailor` · `Winter`, `T_UI_Icon_Lock` · `CheckW` · `TurnL` · `TurnR` · `Locker_M` · `Locker_O`): `T_UI_Btn_Close`, `T_UI_Chapter1`, `T_UI_Costume_Ranger`, `T_UI_Costume_Sailor`, `T_UI_Ex_Lunge`, `T_UI_Ex_Oblique`, `T_UI_Ex_Plank`, `T_UI_Ex_Squat`, `T_UI_Ex_WideSquat`, `T_UI_Hint_BackKey`, `T_UI_Hint_DPad`, `T_UI_Hint_OK`, `T_UI_Icon_ArrowLeft`, `T_UI_Icon_Bear`, `T_UI_Icon_Book`, `T_UI_Icon_Calendar_O`, `T_UI_Icon_Calendar_W`, `T_UI_Icon_Check`, `T_UI_Icon_ChevronL`, `T_UI_Icon_ChevronR`, `T_UI_Icon_Clipboard`, `T_UI_Icon_Clock`, `T_UI_Icon_Coin`, `T_UI_Icon_Dumbbell_O`, `T_UI_Icon_Dumbbell_W`, `T_UI_Icon_FastForward`, `T_UI_Icon_Gear_O`, `T_UI_Icon_Gear_W`, `T_UI_Icon_Gift_O`, `T_UI_Icon_Gift_W`, `T_UI_Icon_Girl`, `T_UI_Icon_Handle`, `T_UI_Icon_Locker`, `T_UI_Icon_MinusCircle`, `T_UI_Icon_Pause`, `T_UI_Icon_Play`, `T_UI_Icon_Plus`, `T_UI_Icon_PlusCircle`, `T_UI_Icon_PlusCircle_Gold`, `T_UI_Icon_Robot`, `T_UI_Icon_Swords`, `T_UI_Logo_Fittory`, `T_UI_Orange9`, `T_UI_Portrait_Bunny`, `T_UI_Ring`, `T_UI_Stamp_Off`, `T_UI_Stamp_On`
- 🆕 `Locker/` (11/24): `T_Locker_RoomBg` (라커룸 방 그림 1920×1080, sRGB 끔 · BC7), `M_Home_LockerBackdrop` (Post Process, After Tonemapping: Custom Depth 버니 밖을 그림으로) — HANDOFF.md 18-4
- 🆕 `Training/` (11/24 5단계): `T_Gym_TrainBg` (훈련 화면 체육관 그림 1920×1080, sRGB 끔 · BC7 · 밉맵 없음), `MI_Home_GymBackdrop` (`M_Home_LockerBackdrop` 의 인스턴스, `Backdrop` ← 체육관 그림, `HomeCamTrain` 후처리) — HANDOFF.md 18-6. 🆕 (11/24 밤 6단계) `T_Gym_DoneBg` (완료 화면 체육관 그림, 같은 설정) · `MI_Home_DoneBackdrop` (`HomeCamDone` 후처리) — HANDOFF.md 18-7
- 🆕 `Backdrops/` (11/25 저녁): `T_Home_Bg` (홈 그림 1920×1080, sRGB 끔 · BC7 · 밉맵 없음), `MI_Home_HomeBackdrop` (`M_Home_LockerBackdrop` 인스턴스, `Backdrop` ← 홈 그림, `HomeCam` 후처리) — HANDOFF.md 19장. 🆕 같은 날 `Locker/T_Locker_RoomBg` · `Training/T_Gym_TrainBg` · `T_Gym_DoneBg` · `UI/Textures/T_UI_Gym_SetupBg` 도 디자이너 그림으로 바뀜
- `<메시>/<메시>/` (메시 5개 `Home_ControlCabinet`, `Home_Conveyor_Long`, `Home_FactoryWall_L`, `Home_Floor`, `Home_WallLamp` 각각): `StaticMeshes/<메시>` (Nanite 끔), `Materials/<메시>_material_0` (glTF 머티리얼 인스턴스), `Textures/<메시>_texture_0` · `_1` · `_2` (BaseColor · MetallicRoughness · Normal)

🆕 **/Game/_Jelly/Skins/** (11/20 저녁, 버니 의상 — HANDOFF.md 16-3)

- `Materials/` (2): `M_Skin_Color`, `M_Skin_Tex` (둘 다 양면)
- `Cook/`: `SK_Bunny_Cook`, `T_Cook_Head` · `Bandana` · `Clothes`, `MI_Cook_` Head · Hair · Bandana · Clothes · RedFabric · Cream · Berry · Leaf · Seed · Green · Yellow · Dark · Red
- `Explorer/`: `SK_Bunny_Explorer`, `T_Explorer_Body` · `Head` · `Bandana` · `Clothes`, `MI_Explorer_` Body · Head · Hair · Bandana · Clothes · Stitch · BootRim · Tan · Green · HatStitch · Leaf · LeafVein(안 씀) · Vest · VestDark · Brass
- `Police/`: `SK_Bunny_Police`, `T_Police_Body` · `Head` · `Clothes`, `MI_Police_` Body · Head · Hair · Clothes · Navy · BadgeDark · Stitch · Visor
- `Sailor/`: `SK_Bunny_Sailor`, `T_Sailor_Body` · `Head` · `Clothes` · `Collar`, `MI_Sailor_` Body · Head · Hair · Clothes · Collar · Stitch · BootCuff · SailorHatCream · SailorHatNavy · Scarf · Shirt
- `Winter/`: `SK_Bunny_Winter`, `MI_Winter_` Head · Hair (`T_Explorer_Head` 씀) · Denim · Sherpa · Emblem · WhiteStitch · Scarf · KnitPattern · KnitCuff · Knit
- 메시 5개 모두 스켈레톤 `/Game/_SourceArt/bunny_v3/SK_Bunny_V3_Skeleton`, 소켓 `KeySocket` (Spine2)

**/Game/_Jelly/Maps/** (🆕 4)

🆕 `L_Home` (umap), `L_JellyRoom` (umap), `L_MainStage` (umap), `Start_squence` (시퀀스)

**/Game/_Jelly/UI/** (14)

🆕 `WBP_BossItem`, 🆕 `WBP_BossHP`, `WBP_CameraPanel`, `WBP_CameraView`, `WBP_Counter`, `WBP_DamageFlash`, 🆕 `WBP_DroneTalk`, `WBP_ExercisePanel`, `WBP_GameOver`, `WBP_MainStageStart`, 🆕 `WBP_SpeechBubble`, 🆕 `WBP_StageClear`, `WBP_Subtitle`, `WBP_TutorialClear`, `WBP_TutorialStart`, `WBP_WindGauge`

**/Game/_Jelly/UI/Textures/** (12)

`T_GaugeHousing_4`, 🆕 `T_UI_BossHP_Fill`, `T_UI_DemoButton`, `T_UI_DemoFrame`, `T_UI_DemoImage`, 🆕 `T_UI_Drone_Icon`, `T_UI_InstructionPanel`, 🆕 `T_UI_Item_Gear`, `T_UI_ProgressOff`, `T_UI_ProgressOn`, `T_UI_ProgressPanel`, `T_UI_SpeechBubble`, `T_UI_SquatIcon`, 🆕 `T_UI_SubtitleShade`

**/Game/_Jelly/UI/Textures/FailFX/** (1)

`T_UI_Damage_Vignette`

**/Game/_Jelly/UI/Textures/GameOver/** (🆕 8)

`T_UI_GameOver_Home_Hovered`, `T_UI_GameOver_Home_Normal`, `T_UI_GameOver_Home_Pressed`, `T_UI_GameOver_Retry_Hovered`, `T_UI_GameOver_Retry_Normal`, `T_UI_GameOver_Retry_Pressed`, `T_UI_GameOver_Title`, 🆕 `T_UI_StageClear_Title` (11/22 저녁, 보스 4-6)

**/Game/_Jelly/UI/Textures/MainStage/** (1)

`T_UI_MainStage_Title`

**/Game/_Jelly/UI/Textures/Tutorial/** (24)

`T_UI_Countdown_1`, `T_UI_Countdown_2`, `T_UI_Countdown_3`, `T_UI_Countdown_Fail`, `T_UI_Countdown_Sucess`, `T_UI_Exercise_Tutorial_Panel`, `T_UI_Gauge_Cell_Gray`, `T_UI_Gauge_Cell_Orange`, `T_UI_Gauge_Damage_Border_Glow`, `T_UI_Gauge_Minus_1_Glow`, `T_UI_Gauge_Panel`, `T_UI_Icon_Burpee`, `T_UI_Icon_Oblique`, `T_UI_Icon_Squat`, `T_UI_Oblique_Tile`, `T_UI_Oblique_Tile_Long`, `T_UI_Posture_Check_Panel`, `T_UI_Squat_Tile`, `T_UI_Squat_Tile_Long`, `T_UI_Warmup_Arm_Rotation_Tile`, `T_UI_Warmup_Arm_Rotation_Tile_Long`, 🆕 `T_UI_Warmup_Hip_Circle_Tile`, 🆕 `T_UI_Warmup_Hip_Circle_Tile_Long`, `T_UI_Workout_Panel`

**/Game/_Jelly/UI/Textures/TutorialFlow/** (6)

`T_UI_Start_Button_Hovered`, `T_UI_Start_Button_Normal`, `T_UI_Start_Button_Pressed`, `T_UI_Start_Panel`, `T_UI_Start_Title`, `T_UI_Tutorial_Clear`

**/Game/_SourceArt/Bunny/** (10)

`Bunny_rigged`, `Image_0_jpg`, `SceneImport_bunny_rigged` (가져오기 기록), `bunny`, `bunny_rigged_Anim`, `bunny_rigged_PhysicsAsset`, `bunny_rigged_Skeleton`, `normal`, `texture_0_metallic`, `texture_0_roughness`

**/Game/_SourceArt/Bunny/anim/** (14)

`A_Run`, `Air_Squat`, `Air_Squat_Bent_Arms`, `Arm_Circles`, `Idle`, `Jumping`, `Left_Strafe`, `Right_Strafe`, `Running` (리다이렉터), `Running_Slide`, `SK_Bunny`, `SK_Bunny_PhysicsAsset`, `SK_Bunny_Skeleton`, `Stumble_Backwards`

**/Game/_SourceArt/Drone/** (19)

`Material`, `Material_006`, `Rotor_Dark`, `Rotor_Metal`, `Rotor_Yellow`, `SM_Drone_Back_Ring_FL`, `SM_Drone_Back_Ring_FR`, `SM_Drone_Body`, `SM_Drone_Drone`, `SM_Drone_Front_Ring_FL`, `SM_Drone_Front_Ring_FR`, `SM_Drone_Mount_Back_FL`, `SM_Drone_Mount_Back_FR`, `SM_Drone_Mount_Front_FL`, `SM_Drone_Mount_Front_FR`, `SM_Drone_Rotor_Back_FL`, `SM_Drone_Rotor_Back_FR`, `SM_Drone_Rotor_Front_FL`, `SM_Drone_Rotor_Front_FR`

**/Game/_SourceArt/Drone/Textures/** (4)

`T_Drone_BaseColor`, `T_Drone_Normal`, `T_Ring_BaseColor`, `T_Ring_Normal`

**/Game/_SourceArt/bunny_final/** (9)

`M_Bunny_F`, `Meshy_AI_Patchwork_Bandit_Bunn_1004024629_texture`, `Meshy_AI_Patchwork_Bandit_Bunn_1004024629_texture_metallic`, `Meshy_AI_Patchwork_Bandit_Bunn_1004024629_texture_normal`, `Meshy_AI_Patchwork_Bandit_Bunn_1004024629_texture_roughness`, `SK_Bunny_F`, `SK_Bunny_F_Skeleton`, `rigging_demo`, `rigging_demo_Skeleton`

**/Game/_SourceArt/bunny_v3/** (19)

`Bandana_Color`, `Bandana_Mat`, `Body_Color`, `Body_Mat`, `Body_Normal`, `Clothes_Color_lines_v2`, `Clothes_Mat`, `Hair_Mat`, `Hat_Color`, `Hat_Mat`, `Head_Color`, `Head_Color_ncl1_1`, `Head_Mat`, `Head_Normal`, `M_Gold`, `SK_Bunny_V3`, `SK_Bunny_V3_Skeleton`, `SK_Bunny_V4`, `Stitch_Mat`

**/Game/_SourceArt/bunny_v3/Anims/** (14)

`A_Run_V3`, `A_Warmup_KneeRoll`, `A_Warmup_ShoulderRoll`, `A_Warmup_WaistRoll`, `A_Warmup_WristAnkleRoll`, `Air_Squat_Bent_Arms_V3`, `Air_Squat_V3`, `Arm_Circles_V3`, `Idle_V3`, `Jumping_V3`, `Left_Strafe_V3`, `Right_Strafe_V3`, `Running_Slide_V3`, `Stumble_Backwards_V3`

🆕 (11/18 ~) 믹사모 `Boss_*_V3` (HANDOFF.md 14-17 · 14-18), 🆕 (12/03) 만세 `Ex_Victory_V3` · 반복 `Ex_VictoryLoop_V3` (곡선 `FaceBlend`, 클리어 화면 · 드론 쓰러짐 · 훈련 완료, HANDOFF.md 26장), 🆕 (11/28) 팀원 운동 애니 `Ex_Squat_V3` · `Ex_JumpSquat_V3` · `Ex_Lunge_V3` · `Ex_Oblique_V3` (훈련소 `ExAnims`, HANDOFF.md 21장)

**/Game/_SourceArt/bunny_v3/Key/** (3)

`M_WindKey_Gold`, `SM_WindKey`, `SM_WindKey_Temp`

**/Game/_Jelly/Props/** — 프롭 51종 (에셋 253개). 각 폴더에 보통 `StaticMeshes/`, `Materials/`, `Textures/`

`Canopy`, `Ceiling_Frame_X`, `Factory_WarningSign`, `Floor_Grating`, `Hazard_Gate`, `Industrial_Chute_Control_Unit`, `Industrial_Door_Closed`, `Lamp`, `Opened_Toy_Box`, `Parts_WireBasket`, `Prologue_Blue_Industrial_Pipe`, `Prologue_Weathered_Blue_Rivet`, `Rustclaw`, `Safety_Mesh_Fence_Corner`, `Spiderweb_Coner`, `Spiderweb_Coner_2`, `Stairs`, `Storage_Shelf_With_Boxes`, `Teddy_Bear`, `Toy_Box`, `Toy_Scrap_Cart_Set`, `Toy_Scrap_Collection_Unit`, `Toy_Storage_Shelf_Set`, `Wall_Conduit_Assembl`, `Wall_ControlPanel`, `Wall_Light_Caged`, `Wall_Pipe_Double_Elbow`, `Wall_Pipe_Double_Elbow_JunctionBox`, `Wall_Pipe_Double_JunctionBox`, `Wall_Pipe_Double_Offset`, `Wall_Pipe_Double_Straight`, `Wall_Pipe_Straight`, `Wall_Recess_Frame`, `Wall_Vent`, `Windup_Parts_Box_Set`, `belt_covered`, `belt_long`, `belt_short`, `chain`, `coulmn`, `floor`, `gear`, `hazard_stripes_column`, `rabbit`, `stair_Platform`, `stair_bar`, `steam_vent_pipe`, `steel_Frame`, `steel_structure`, `wall_panels`, `window_frame`

🆕 (11/22 저녁) `Industrial_Door_Closed/StaticMeshes/` 에 `SM_ExitDoor_Leaf` (문짝 + 경첩 + 손잡이 + 띠) · `SM_ExitDoor_Frame` (문틀) — 보스 4-6 문 열기용. 레벨 문 메시를 Geometry Script 로 둘로 나눔 (Nanite, 충돌 없음, HANDOFF.md 14-25)

🆕 (12/03 밤) `Vent/` (폴더 바로 아래, 하위 폴더 없음): `SM_Vent_Frame` (틀 220 × 150 × 33, 원점 = 벽 가운데 · 앞 −X, 슬롯 `VentMetal` · `VentDark`) · `SM_Vent_Grill` (철망, 원점 = 위 경첩) · `M_Vent_Metal` · `M_Vent_Dark` — Geometry Script 로 만든 **임시** 환풍구, 아트의 모델이 오면 바꿈 (HANDOFF.md 29-3)

---

## 4. 플러그인 `Plugins/JellyGymBridge` (C++)

| 파일 | 내용 | 지금 |
|---|---|---|
| `FittoryRuntimeSubsystem` | **Play 시 파이썬 자동 실행/종료.** `DefaultGame.ini` 설정을 읽어 `<Python> -u -m jellygym.managed_runtime --control-dir <dir> --parent-pid <pid>` 를 `Tools/vision` 에서 실행. Stop 하면 control-dir에 `stop` 파일을 써서 끔 | **씀** |
| 🆕 `JellyCameraFeedSubsystem` | 공유 메모리 `FittoryCamFeed` → 카메라 텍스처, 자세 상태, 다시 캘리브레이션 명령 (11/17) | **씀** |
| 🆕 `JellyCameraPanelWidget` | WBP_CameraView의 부모. CameraImage·StatusText·TrackingBadge·WaitingPanel을 매 프레임 채움 (11/17) | **씀** |
| `FittoryReceiverComponent` | WebSocket 수신 컴포넌트 (FittoryAI용, `ws://127.0.0.1:8767`, `fittory.squat.v1`). BP_GameManager에 붙어 있지만 서버가 없어 아무 일 안 함 | 옛것 (정리 후보) |
| `FittoryMissionZone` | 운동 미션 구역 액터 (8768). `L_FittoryTest` 에만 있음 | 옛것 (정리 후보) |
| `FittoryCameraWidget` | 옛 카메라 미리보기 위젯 (C++). FittoryMissionZone만 씀 | 옛것 (정리 후보) |
| `JellyGymReceiverComponent`, `JellyGymMotionFilter.h` | 최초 버전 WebSocket 수신기 (8766) | 옛것 (정리 후보) |
| `README.md` | 플러그인 설명 (FittoryAI 쪽 문서 기준, 카메라 C++은 안 적혀 있음) | |

- 5.8로 빌드된 DLL이 `Binaries/Win64` 에 있음 (Development + DebugGame). 코드 고치면 에디터를 끄고 다시 빌드해야 함 → 빌드 명령은 HANDOFF.md 12장.
- 옛것 정리 순서·주의점: HANDOFF.md 12장.

## 5. `Tools/vision` (지금 쓰는 인식)

| 파일 | 내용 |
|---|---|
| `runner_pose.py` | **메인 인식 스크립트.** MediaPipe Pose Landmarker(`pose_landmarker_lite.task`) → OSC `127.0.0.1:7000`. 🆕 (11/22 밤) 웹캠은 `jellygym/camera.py` 로 읽음. 🆕 (11/25) 런지 판정 (`jellygym/lunge.py`) → `/jelly/lunge` · `/jelly/lungefail`, Play 때 판정 숫자 기록 (`jellygym/poselog.py`) |
| `jellygym/managed_runtime.py` | 언리얼 자동 실행 어댑터. status.json(starting→ready→stopped/error), stop 파일 감시, 부모 프로세스 감시, "Jelly Runner" 창 다시 보이기, 백그라운드 절전 해제, 🆕 (11/22 밤) runner_pose.py 가 오류로 멈추면 다시 실행 · `JELLY_CONTROL_DIR` · Media Foundation GPU 변환 끔. 카메라 고르기는 `camera.py` 로 옮김 |
| `jellygym/camera.py` | 🆕 (11/22 밤) 웹캠 읽기: 따로 스레드, 카메라 고르기 (MSMF → DirectShow, 밝기 검사), 1.5초 동안 새 화면이 없으면 닫고 다른 방식으로 다시 열기 (0.75초 넘게 걸린 화면은 안 침), 30초마다 `[camera]` 로그, 테스트 파일 `camera_drop`. HANDOFF.md 3장 "웹캠 끊김" |
| `count_reps.py` | 맨 처음 만든 팔 굽히기 횟수 세기 예제 (안 씀) |
| `run.bat` | 수동 실행용. **자동 실행과 같이 켜면 카메라 충돌** |
| `pose_landmarker_lite.task` | MediaPipe 모델 (Git에 포함) |
| `requirements-jelly.txt` | 🆕 데스크탑 jelly 환경 `pip freeze` 목록 (Python 3.11, mediapipe 1.2.2, opencv-python / opencv-contrib-python 5.0.0, python-osc 1.10.2) |
| 🆕 `jellygym/modelctl.py` | (12/09) 언리얼의 "비워" 신호 받기: UDP 127.0.0.1:7001 `/jelly/model/reset` → `take_reset()`, `shared()` = 프로세스에 하나. runner_pose.py 가 받으면 모델 판을 비우고 `/jelly/model/resetok` 로 답함 (HANDOFF.md 45장) |
| `jellygym/camfeed.py` | 🆕 (11/17) 카메라 화면을 공유 메모리 `FittoryCamFeed` 로 언리얼에 넘김 (360×480, 뼈대 그림, 상태·이벤트·명령). 배치표는 파일 맨 위 주석 |
| `camfeed_test_pattern.py` | 🆕 (11/17) 웹캠 없이 가짜 화면을 공유 메모리에 씀 (언리얼 화면 확인용) |
| `jellygym/lunge.py` | 🆕 (11/25) 런지 판정 계산: `lunge_frame` (깊이 · 화면 / 3D 벌어짐 · 뒤 발 쪽) · `staggered` · `LungeWatch` (1번 = rep, 얕음 = fail), 🆕 (11/26) `stance_seen` (뒤 발목이 가려진 런지 자세 = 보이는 것) · `StandBase` (런지 깊이 기준 = 지금 서 있는 엉덩이 높이) · `lunge_step` (1프레임, runner_pose.py · pose_replay.py 가 같이 씀), 상수 `LUNGE_*` · `STAND_FOLLOW_*`. cv2 · numpy 없음 (HANDOFF.md 3장 "런지 판정" · 18-8 · 18-9) |
| 🆕 `jellygym/oblique.py` | (12/01) 오블리크 크런치 판정 계산: `crunch_frame` (든 무릎 쪽 · lift · 같은 쪽 팔꿈치 거리 dist · seen) · `CrunchWatch` (1회 = ±1, 무릎을 내려야 다음, `busy` = 점프 · 숙이기 막기) · `crunch_step` (runner_pose.py · pose_replay.py 공통). 기준값 `CR_*` (HANDOFF.md 25장) — 🆕 (12/07) 크로스 크런치도: 반대쪽 팔꿈치 거리 `cross` (더 가까운 팔꿈치 하나만 봄), `CrossWatch` · `cross_step`, `CX_DIST_ON` 0.35 · `CX_HOLD` 2 (HANDOFF.md 40장) |
| 🆕 `jellygym/sidelunge.py` | (12/07) 사이드 런지 판정 계산: `stand_width` (서 있을 때 옆 벌어짐, 캘리브레이션) · `side_frame` (벌어짐 width · 굽힌 무릎 각 bent · 곧은 무릎 각 straight · 깊이 · 쪽 · stance · seen) · `SideLungeWatch` (바닥에서 바로 1회, `busy` = 스쿼트 막기) · `side_lunge_step`. 상수 `SL_*` (HANDOFF.md 40장) |
| 🆕 `jellygym/squat.py` | (12/07) 스쿼트 상태 한 걸음 `squat_step(state, depth, blocked, start, down, up)` — runner_pose.py 의 스쿼트 판정을 옮김, `blocked` (사이드 런지 중) 이면 내려가는 중을 조용히 서 있음으로 |
| `jellygym/poselog.py` | 🆕 (11/25) 판정 숫자 기록 `PoseLog`: 언리얼 Play 때만 `Saved/Fittory/Runtime/<id>/pose_log.csv` (랜드마크 원래 값 42칸, 30분까지, 쓰기 오류면 기록만 꺼짐) + `read_log` · `row_landmarks` (`claude_tools/pose_replay.py` 가 씀) |
| `tests/` | 🆕 (11/25) 파이썬 단위 테스트: `test_lunge.py` · `test_poselog.py` · `test_runner_wiring.py` · 🆕 (12/01) `test_oblique.py` + 가짜 자세 `posegen.py` (🆕 `crunch` · `squat_body` · `lunge_body` · `lean_stretch`). `Tools/vision` 에서 `python -m unittest discover -s tests` (cv2 · mediapipe 필요 없음, 🆕 60개) 🆕 (12/07) + `test_sidelunge.py` · `test_squat.py` (크로스는 `test_oblique.py`), 모두 156개 |

### runner_pose.py 설정값
| 이름 | 값 | 뜻 |
|---|---|---|
| `CALIB_SEC` | 3.0 | 시작 후 3초간 서 있는 자세 기준 잡기 |
| `JUMP_ON` / `JUMP_OFF` | 0.12 / 0.06 | 코가 몸길이의 12% 위 → 점프 |
| `DUCK_ON` / `DUCK_OFF` | 0.30 / 0.15 | 코가 30% 아래 → 숙이기 |
| ~~`LEAN_ON` / `LEAN_OFF` / `STRETCH_HOLD`~~ | ~~0.25 / 0.10 / 3프레임~~ | 옛 옆구리 스트레치 — 🆕 (12/01) 지움 (아래 `CR_*`) |
| 🆕 `CR_LIFT_ON` / `CR_LIFT_OFF` / `CR_DIST_ON` / `CR_HOLD` / `CR_ELBOW_VIS` | 0.30 / 0.12 / 0.30 / 2프레임 / 0.3 | 🆕 (12/01) 오블리크 크런치 (값은 `jellygym/oblique.py` 안): 무릎 들기 = (낮은 무릎 Y − 높은 무릎 Y) / 서 있는 다리, 같은 쪽 팔꿈치 ~ 든 무릎 거리 / 서 있는 다리, 무릎을 0.12 아래로 내려야 다음 1회 (HANDOFF.md 25장) |
| 🆕 `SL_WIDE` / `SL_BENT` / `SL_STRAIGHT` / `SL_DOWN` / `SL_UP` / `SL_HOLD` | 0.45 / 140° / 155° / 0.10 / 0.05 / 2프레임 | 🆕 (12/07) 사이드 런지 (값은 `jellygym/sidelunge.py` 안): 옆 벌어짐 − 서 있을 때 ≥ WIDE, 굽힌 무릎 < BENT · 다른 무릎 > STRAIGHT, 깊이 ≥ DOWN 이 HOLD 프레임 → 1회, 깊이 < UP 이면 다음. ⚠️ 가짜 자세로만 정함 |
| 🆕 `CX_DIST_ON` / `CX_HOLD` | 0.35 / 2프레임 | 🆕 (12/07) 크로스 크런치 (`jellygym/oblique.py`): 무릎 들기는 `CR_LIFT_ON` 그대로, 반대쪽 팔꿈치 거리 ≤ 0.35 (같은 쪽보다 가까울 때). ⚠️ 가짜 자세로만 정함 |
| `SQ_START` / `SQ_DOWN` / `SQ_UP` | 0.10 / 0.29 / 0.10 | 스쿼트 깊이 = (엉덩이 Y − 서 있을 때 Y) / 다리 길이 |
| `VIS_MIN` | 0.5 | 랜드마크 신뢰도 하한 |
| `LOST_FRAMES` | 8 | 8프레임 연속 못 보면 tracklost |
| `TWIST_ON` / `TWIST_OFF` | 0.85 / 0.93 | 🆕 몸통 비틀기(트위스트, 워밍업). 정면 비율이 0.85 이하 → 한쪽으로 비틂, 0.93 이상 → 정면 복귀 |
| `TWIST_HOLD` | 3 | 비튼 상태가 연속 3프레임이어야 인정 |
| `TWIST_DIR_MIN` | 0.05 | 양 어깨 깊이(z) 차이가 이 이상이어야 방향을 정함 (월드 좌표 m) |
| `TWIST_SIDE_SEC` | 3.0 | 한쪽 → 반대쪽 도착이 3초 안이어야 1회 (왼쪽 + 오른쪽 = 1회) |
| `TWIST_POSE_GRACE` | 1.0 | "손 머리 뒤"(팔꿈치가 어깨보다 위) 자세를 마지막으로 본 뒤 1초까지 인정 |
| `TWIST_BASE_DECAY` | 0.001 | 정면 비율 기준이 프레임마다 천천히 낮아짐 (자세가 바뀌어도 따라가게) |
| `TWIST_VIS_MIN` | 0.3 | 트위스트 판정만 쓰는 신뢰도 하한 (비틀면 먼 쪽 어깨·엉덩이가 가려지므로) |
| `TWIST_COOLDOWN` | 0.4 | 1회 뒤 다음 1회까지 최소 간격(초) |
| ↑ `TWIST_*` | | 🆕 11/17에 트위스트 코드는 지움 (위는 기록용) |
| 🆕 `HIP_ON` / `HIP_OFF` | 0.12 / 0.05 | 허리 돌리기: 골반이 가운데보다 0.12(어깨폭 비율) 넘게 치우치면 한쪽 끝, 0.05 안으로 지나와야 다음 끝 |
| 🆕 `HIP_HOLD` / `HIP_TURN_SEC` / `HIP_COOLDOWN` | 2프레임 / 4.0 / 0.5 | 끝 유지 프레임 / 한쪽 → 반대쪽 시간 제한 / 1바퀴 사이 간격 |
| 🆕 `HIP_BASE_ALPHA` / `HIP_POSE_GRACE` | 0.03 / 1.0 | 가운데 따라가는 속도 / 손 허리 자세 인정 시간 |
| 🆕 `HIP_HAND_X` / `HIP_HAND_Y` / `HIP_ELBOW_OUT` / `HIP_VIS_MIN` | 0.55 / (0.35, 1.2) / 0.05 / 0.3 | 손 허리 판정, 신뢰도 하한 |
| 🆕 `JS_RISE` / `JS_WINDOW` | 0.08 / 1.0 | 점프 스쿼트: 스쿼트 down 동안 또는 일어난 뒤 1초 안에 코가 몸통 8% 위 |
| 🆕 `LUNGE_START` / `LUNGE_DOWN` / `LUNGE_UP` | 0.14 / 0.22 / 0.12 | 런지 (11/25, 값은 `jellygym/lunge.py` 안): 깊이 = 스쿼트와 같은 식, 🆕 (11/26) 기준은 지금 서 있는 엉덩이 높이 (`StandBase`). 벌어진 채 0.22 까지 내려갔다 0.12 위로 일어서면 1번 |
| 🆕 `LUNGE_STAG` / `LUNGE_STAG_Z` / `LUNGE_HOLD` / `LUNGE_COOLDOWN` | 0.10 / 0.15 m / 2프레임 / 0.4 | 런지 앞뒤 벌어짐 (화면 발목 높이 차이 / 다리 길이 · 3D 발목 z 차이, 서 있을 때를 뺌), 바닥 유지, 1번 사이 간격. ⚠️ B 단계에서 사용자 기록으로 맞출 값 (HANDOFF.md 18-8) |
| 🆕 `STAND_FOLLOW_UP` / `STAND_FOLLOW_DOWN` / `LUNGE_VIS` / `LUNGE_KNEE_VIS` | 0.05 / 0.01 / 0.5 / 0.3 | 🆕 (11/26) 서 있는 높이 기준이 따라가는 비율 (엉덩이가 위 / 아래일 때, 프레임마다), 뒤 발목이 가려진 런지 자세의 신뢰도 하한 (코 · 어깨 · 엉덩이 · 앞 발목 / 두 무릎) (HANDOFF.md 18-9) |

- 보내는 OSC (🆕 11/17): `/jelly/trackok`, `/jelly/tracklost`, `/jelly/squatdown`, `/jelly/squatfail`, `/jelly/squatup`, `/jelly/jump`, `/jelly/duck`, `/jelly/stretch`(값 ±1), `/jelly/jumpsquat`, `/jelly/hipcircle`, 🆕 (11/25) `/jelly/lunge`(값 ±1), `/jelly/lungefail`. (`/jelly/twist` 는 11/17부터 안 보냄)
- 워밍업 동작: 팔 돌리기(`armcircle`) → 몸통 비틀기(`twist`, 11/9) → 🆕 허리 돌리기(`hipcircle`, 11/17). 판정 방법은 HANDOFF.md 3장.

## 6. `Tools/FittoryAI` (받아 둔 AI 번들 — 참고용)

- 10/16 전후로 받은 별도 AI 프로젝트 묶음. 스쿼트·제자리 런지 **학습 모델**(`runs/exercise_v1/model.pt`, `runs/exercise_stgcnpp_v1/model.pt`), 데이터 수집기, 음성(TTS), 평가 도구, 문서가 들어 있음.
- 시작 안내: `FITTORY_START_HERE.md`, 구조: `docs/PROJECT_LAYOUT.md`, 언리얼 연동: `docs/UNREAL_EXERCISE_INTEGRATION.md`, `docs/UNREAL_AUTOSTART.md`
- 이 번들은 WebSocket(8767/8768) + `FittoryMissionZone` 방식이라 **지금 게임(OSC 7000 + runner_pose.py)과 연결 방식이 달라**. 자동 실행 경로도 `Tools/vision` 으로 바꿔 둔 상태.
- 나중에 "자세 품질 판정"이나 런지가 필요하면 참고. 섞어서 동시에 켜지 마 (카메라 충돌).

---

## 7. MCP로 다시 확인하는 법 (새 Claude용)

언리얼 에디터가 켜져 있고 unreal-mcp가 연결돼 있으면, 블루프린트 내부를 직접 볼 수 있어. 이 문서와 다르면 에디터 쪽이 정답이고, 확인한 뒤 이 문서를 고쳐.

1. **수정 전에 사용자에게 Git 커밋부터 하라고 해.** 🆕 그리고 사용자가 Play 중인지(`EditorAppToolset.IsPIERunning`) 확인 — Play 중에는 컴파일·수정 금지
2. 툴셋 목록: `list_toolsets` → `describe_toolset("editor_toolset.toolsets.blueprint.BlueprintTools")`
3. 에셋 목록: 🆕 `claude_tools/list_assets.py` (에디터 파이썬) 또는 `AssetTools.find_assets`
4. 블루프린트 변수/이벤트: `list_variables`, `list_events`, `list_graphs`, `find_nodes`, `get_node_infos` (읽기 전용이라 안전)
5. 🆕 이벤트 흐름 전체: `claude_tools/bp_flow_dump.py` (ProgrammaticToolset). `read_graph_dsl` 은 빈 커스텀 이벤트를 만들 수 있어서 쓰지 않음
6. 🆕 레벨 액터 위치·인스턴스 값: `claude_tools/dump_state.py`
7. 위젯: `UMGToolSet.GetWidgetDescription` → `ObjectTools.list_properties` / `get_properties`
8. 화면 확인: `EditorAppToolset.CaptureEditorImage`, `CaptureAssetImage`, `CaptureViewport`
9. 로그: `LogsToolset.GetLogEntries`
10. 고친 뒤엔 `compile_blueprint` → `AssetTools.save_assets` (World Partition 레벨에 새 액터를 놓았으면 사용자에게 Save All 부탁)
11. 🆕 Play 자동 테스트(메인 스테이지): `claude_tools/pie_mainstage_driver.py`
12. 🆕 BP에 변수를 새로 만들었으면 열린 레벨 인스턴스 값 맞추기: `claude_tools/sync_instance_defaults.py` / 버니 태엽 Play 테스트: `claude_tools/pie_windkey_test.py`
13. 🆕 대사 알림 Play 테스트: `claude_tools/pie_cue_test.py` / 메인 끝 장면(보스 공터) Play 테스트: `claude_tools/pie_stage_end_test.py` / 상자 범위 액터 찾기: `claude_tools/probe_box.py`
14. 🆕 보스 등장 연출 Play 테스트: `claude_tools/pie_boss_intro_test.py` / 🆕 화면 아래 자막 Play 테스트: `claude_tools/pie_subtitle_test.py` / 🆕 캘리브레이션 끝(TrackOk) 테스트: `claude_tools/pie_trackok_test.py` / 🆕 4-1 보스전 입력 테스트: `claude_tools/pie_boss_input_test.py` / 🆕 4-1 다듬기 테스트: `claude_tools/pie_boss_polish_test.py` / 🆕 4-2 바람 테스트: `claude_tools/pie_boss_wind_test.py` · 보스전 게임오버: `pie_boss_gameover_test.py` / 🆕 바람에 밀리기: `claude_tools/pie_boss_push_test.py` / 🆕 믹사모 가져오기: `claude_tools/mixamo_import_boss.py` (+ `fbx_inplace.py`, 보기 `pie_mix_preview.py`)
