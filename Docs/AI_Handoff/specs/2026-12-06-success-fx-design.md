# 성공 이펙트 + 속도선 설계 (2026-12-06, 교수님 피드백 C 의 연출 부분)

## 왜 · 무엇
- 사용자 (12/06 16:17 ~ 16:25): "속도가 빨라지면 화면 가장자리에 빨라지고 있다는 이펙트", "보스나 보스까지 가는 길에 운동할때 전체적인 이펙트" → 실패 연출은 충분, **성공했을 때 이펙트가 적음**. 참고 사진 = 다른 피트니스 러너 게임 (가장자리 보라 · 흰 빛줄기)
- 원하는 것 (사용자 말): 점프 스쿼트로 레일을 넘을 때 뛰는 순간 "슉!" + 착지 이펙트, 슬라이딩 때 먼지, 오블리크 이동 때 잔상이 사르륵
- 목표: 성공한 동작이 화면에서 "잘했다" 로 느껴지게 → 몰입감 · 퀄리티 (교수님: "디테일을 다 잡으면 좋은 반응")

## 목표 · 아닌 것 · 하면 안 되는 것
- 목표: 아래 5개 효과, 메인 스테이지 + 보스전 (+ 같은 버니 이벤트를 쓰는 튜토리얼)
- 아닌 것: 아이템 (캡스톤 2), 소리 새로 만들기 (점프 · 착지 · 슬라이드 소리는 이미 있음 — 22장), 규칙 · 시간 · 판정 바꾸기, 보스 공격 연출 (바람 · 레이저 · 펀치는 이미 있음)
- 하면 안 되는 것: 실패 때도 성공 효과가 나옴 (실패의 자동 줄 이동 · 자동 도약은 성공 효과 없이), HUD (카드 · 카메라 미리보기 · 태엽 게이지 · 자막) 를 가림, 웹캠 게임이 버벅임 (프레임이 눈에 띄게 떨어짐), 레벨 저장

## 효과 5개
| # | 언제 (이미 있는 자리) | 보이는 것 |
|---|---|---|
| ① 속도선 | 메인 달리기 중, `BP_GameManager.UpdateStageSpeed` 의 Alpha (속도 300 → 600 = 0 → 1) | 화면 가장자리에서 가운데 쪽으로 흐르는 흰 · 연보라 빛줄기. Alpha 0.1 아래면 안 보임, 1 에서 가장 진함 (가운데는 늘 투명). 달리기가 끝나면 (보스 공터 · 게임오버 · 끝) 0.5초 동안 사라짐 |
| ② 도약 "슉!" | 버니 `LeapTo` · `DoJump` 의 JumpTimeline 시작 (`Snd_Jump` 자리) | 발밑에서 퍼지는 흰 공기 고리 + 뒤로 뻗는 짧은 바람 줄기 몇 가닥, 공중에 있는 동안 몸 뒤로 옅은 바람 줄기 |
| ③ 착지 | JumpTimeline Finished (`Snd_Land` 자리) | 바닥에 퍼지는 먼지 고리 + 작은 부스러기. 플레이어 카메라가 착지할 때 아주 작은 흔들림 |
| ④ 슬라이딩 먼지 | 버니 `DoDuck` 의 Running_Slide 앞 (`Snd_Slide` 자리), 0.8초 | 발밑에서 먼지가 뒤 (카메라 쪽) 로 날림 |
| ⑤ 잔상 | **성공한** 줄 이동: `BP_Player.ChallengeTimeout` 성공 갈래의 `StepLane(PendingDir)`, 보스전 `BP_BossArena.StartDodge` | 버니 모양 반투명 잔상 3개가 이동 길에 남아 0.3초 동안 옅어지며 사라짐 (연한 하늘색 테두리 빛) |

## 방법 (사용자 선택: A, 16:25)
| | A (선택) | B | C |
|---|---|---|---|
| ② ~ ④ | Niagara 3D 효과를 버니에 붙임 | 화면 위 그림 | A 와 같음 |
| ⑤ | 버니 자세를 복사한 반투명 실루엣 | 화면 번짐 | 몸에서 반짝이 가루 |
| ① | 화면 위 그림 (UMG, HUD 아래) | 〃 | 〃 |
- A 를 고른 이유: 효과가 모두 버니 몸에서 일어나는 일이라 3D 로 붙어야 몰입감이 큼

## 정해진 만드는 법
- ① 속도선: 새 위젯 `WBP_SpeedLines` (화면 전체 Image 하나, 마우스 안 막음) + UI 머티리얼 `M_UI_SpeedLines` (그림 `T_FX_SpeedLines` 를 화면 가운데 기준 각도 · 거리 좌표로 바깥 → 안쪽으로 흘림, 파라미터 `Strength` 0 ~ 1). 메인에서 달리기 시작 때 만들어 HUD 보다 뒤 (ZOrder 가 `WBP_Subtitle` 보다 낮게) 에 붙임. `UpdateStageSpeed` 가 `Strength` 를 정함
- ② ~ ④: 새 Niagara `NS_Bunny_JumpBurst` (고리 + 줄기, 한 번) · `NS_Bunny_AirTrail` (공중 동안 켜짐) · `NS_Bunny_LandDust` (한 번) · `NS_Bunny_SlideDust` (0.8초 켜짐). 재료는 바람 공격에 만든 `M_FX_WindStreak` · `T_FX_WindStreak`, 먼지 `M_FX_ImpactSmoke` 를 다시 씀, 공기 고리 그림 `T_FX_AirRing` 새로. `BP_Bunny` 에 Niagara 컴포넌트로 붙이고 (Auto Activate 끔) 위 자리에서 Activate / Deactivate. 만드는 법은 `build_wind_ns.py` 와 같음 (NiagaraToolset)
- ⑤: 새 액터 `BP_BunnyGhost` (Poseable Mesh 하나): 생길 때 버니 Skeletal Mesh 의 메시 (입은 의상 그대로) 를 받고 `Copy Pose From Skeletal Component` 로 그 순간 자세를 복사, 모든 칸에 새 머티리얼 `M_FX_Ghost` (Unlit · Translucent, 가장자리 빛 Fresnel, `Opacity` 파라미터) 의 MID, 0.3초 동안 `Opacity` 0.45 → 0 뒤 사라짐. `BP_Bunny` 새 이벤트 `SpawnGhosts`: 0.07초마다 3개 (그 순간 버니 자리)
- 실패 갈래 (자동 줄 이동 · 자동 도약) 에는 ⑤ 를 안 부름. ② · ③ 은 버니 도약에 붙어서 실패 자동 도약에도 나옴 → **Claude 결정**: 도약은 실패해도 버니가 실제로 뛰니 줄기 · 착지 먼지는 물리적으로 맞음. 성공일 때만 큰 "슉!" (공기 고리) 이 나옴 (아래 `BigLeap`)
- 성공 도약인지 아는 법: `BP_Bunny` 새 변수 `BigLeap` (bool). `BP_Player.GapLeap` 이 버니 `LeapTo` 를 부르기 바로 전에 `BigLeap` = 그 판의 성공 여부 (`ChallengeTimeout` 성공 갈래에서 GapLeap 이 불리는지 · `ChallengeSuccess` 가 그때 아직 true 인지 `bp_flow_dump.py` 로 먼저 확인, 아니면 성공 갈래에서 직접 넣음), JumpTimeline 시작에서 `BigLeap` 이면 고리 + 줄기, 아니면 줄기만, 착지 뒤 false. 튜토리얼 `StartLeap` (스쿼트 구간을 해낸 뒤의 도약) 은 성공이라 true
- 속도선 사라지기: `BP_GameManager` Event Tick 의 `Branch (RunStarted AND IsMainStage)` 의 False 쪽에서 `Strength` 를 0 쪽으로 (0.5초) 줄임 — 보스 공터 · 게임오버 · 끝에서 자연스럽게 꺼짐. 위젯은 메인 `StartMainRun` 에서 한 번 만들고 변수 `SpeedLinesWidget` 에 둠
- 손볼 값은 BP 변수로 (속도선 시작 Alpha · 최대 세기, 잔상 수 · 간격 · 수명 · 처음 투명도, 흔들림 세기)
- 모든 BP 수정은 L_Home 에서 (Play 아닐 때), 레벨은 저장하지 않음. 큰 BP (BP_Player · BP_Bunny · BP_GameManager · BP_BossArena) 는 새 노드를 다 만든 뒤에 옛 연결을 바꿈 (24-7)

## 빌더에게 맡기는 것 (Claude 결정, 문서에 적어 둠)
- 색 · 크기 · 개수 · 시간의 처음 값 (Play 사진을 보고 다듬음), 흔들림 에셋 `CS_Land` 의 값
- 속도선 그림을 직접 그림 (참고 사진 느낌: 가늘고 긴 줄 · 가장자리일수록 진함)
- 튜토리얼에도 ② ~ ⑤ 가 나옴 (같은 버니 이벤트). 속도선 ① 은 메인만 (튜토리얼은 속도 고정)
- 겨울 의상 (삼각형 57만) 은 잔상 3개가 무거울 수 있음 → Play 에서 프레임을 재 보고 많이 떨어지면 잔상 수를 줄이거나 LOD

## 확인 방법
- Play 자동 테스트 (L_MainStage, 가짜 OSC, `pie_mainstage_driver` 와 같은 방식): 카드마다 그 순간 효과 컴포넌트가 켜지는지 (Niagara Is Active), 잔상 액터 수 (성공 = 3, 실패 = 0), 속도선 `Strength` 가 Alpha 를 따라가는지, 달리기 끝에 0, 프레임 시간 (효과 전 · 중)
- 사진: 창이 떠 있을 때 `shot showui` (HUD 가 안 가려지는지), SceneCapture 로 3D 만
- 보스전: `DebugJumpToBoss` 뒤 옆 이동 → 잔상

## 빌더 점검 (Claude 가 빌더 입장에서 읽음, 12/06)
- 더 물어볼 것 없음 (사용자에게 갈 질문 0). 위 `BigLeap` · 속도선 사라지기 두 곳은 점검에서 채움
