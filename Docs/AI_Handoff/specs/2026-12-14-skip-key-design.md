# Ctrl+Space 스킵 (전시용) — 설계 (12/14 00:59 사용자 "③ … 버니 깨우기 장면도 → 바로 달리기로 가자")

## 왜
- 팀원 (혜원, 12/14): "Ctrl+Space 누르면 스킵 될 수 있게 … 전시할 때 스킵할 수 있어야" — 훈련소 → 훈련 마무리 화면 / 게임모드 장애물 달리기 → 보스전 시작 / 보스전 → 보스 죽는 화면.
- 사용자: "스킵은 없는 것보다는 어떤 상황에 대비해 많을수록 좋으니" ③ = 위 3곳 + 튜토리얼 달리기 → 튜토리얼 완료 화면 + 버니 깨우기 장면 → 바로 달리기.
- 전시 운영자가 노트북 키보드로 누름 (전시용 리모컨 「PC REMOTE」 에는 Ctrl 이 없음 — 리모컨 연결은 따로, 12/08 설계).

## 목표 / 하지 않을 것 / 망가지면 안 되는 것
- 목표: 어느 순간에 눌러도 그 구간의 "끝 장면" 으로 바로 감. 스킵 뒤에 늦게 도는 연결 (Delay 뒤의 레이저 · 대사 · 다시 달리기 · 패널) 이 튀어나오지 않음.
- 하지 않을 것: 리모컨 버튼 연결, 레벨 저장, `.uproject`, C++.
- 망가지면 안 되는 것: 스킵을 안 누른 평소 흐름 전부 (가드는 스킵이나 쓰러짐 뒤에만 막음), Enter · B 키 등 기존 키, 게임오버 · 클리어 화면.

## 정한 것 (사용자 결정 + Claude 판단)
| 장소 | 누르면 | 메모 |
|---|---|---|
| 타이틀 · 오프닝 · 메인 시작 화면 · 튜토리얼 시작 화면 | Enter 와 같음 | (Claude) "많을수록 좋다" |
| 버니 깨우기 (WakeOn) | "같이 가자" 와 똑같이 (검정 0.4초 → "정말?! …" → 3.2초 뒤 달리기, 태엽 5) | 위젯 `SkipScene` = Phase 6 으로 놓고 `GoTogether` |
| 튜토리얼 달리기 (RunStarted, 스쿼트 구간 · 오블리크 연습 · 카드 중 포함) | 그 자리에서 `TutorialEnd` (멈춤 · 버니 돌아봄 · 대사 4초 → 완료 화면) | (Claude) 끝 지점으로 순간이동하지 않음: 스쿼트 구간 뒤 발판 높이 (+80) 가 달라서. 정리 = 카드 · 카운트다운 · 연습 패널 숨김, 연습 · 대기 플래그 끔 |
| 메인 태엽 감기 (IsWarmingUp) | 태엽 5칸까지 채움 (AddWarmup 반복) → 달리기 시작 → 아래와 같음 | 한 번 누르면 보스 공터 앞까지 |
| 메인 달리기 | 카드 취소 → X 47500 순간이동 (`DebugJumpToBoss`, B 키와 같은 곳) → 끝 지점 → 보스 등장 연출 | 점프 · 휘청 중이면 0.15초마다 다시 보고 끝나면 이동 |
| 보스 등장 연출 중 | 기억했다가 연출이 끝나 BossActive 가 되면 아래와 같음 | (12/14 00:56 Claude 제안, 사용자 이의 없음) |
| 보스전 (BossActive) | 정리 → 드론 체력 0 → `DroneDefeated` (쓰러짐 → 섀도우 인사 → 문 → 클리어) | 정리 = 바람 · 레이저 · 경고 · 부품 · 아이템 칸 · 카드 · 자막 끔, 카메라 `BossCamBack`, 버니 가운데 줄 · FightIdle |
| 훈련소 운동 중 (TrainOn) | `FinishExit` = 기록 저장 → 훈련 마무리 화면 | (12/14 00:56 Claude 제안) 끝까지 한 것처럼 기록 · 보상 |
| 게임오버 · 클리어 · 튜토리얼 완료 화면 | 아무것도 안 함 | |
| 일반 Space (디버그 점프) | Ctrl 을 누르고 있으면 안 함 | (Claude) 엔진의 키 조합 가림에 더해 Branch 로 한 번 더 |

## 만드는 방법
| 후보 | 내용 | 결과 |
|---|---|---|
| **A. 끝 장면 직접 부르기 + 가드 (고름)** | 스킵 = 정리 후 끝 이벤트를 부름. 늦게 도는 연결은 Delay 뒤 첫 노드 앞에 Branch(멈춤 플래그) 를 끼움: 보스 = `DroneDown`, 튜토리얼 = 새 `SkipLock` | 누르면 바로 감. 가드는 평소 흐름에선 늘 통과 (플래그가 꺼져 있음) |
| B. 안전한 순간까지 기다렸다가 | 공격 하나가 끝날 때까지 (레이저 3발 ~10초) 기다림 | 가드가 없어서 간단하지만 전시에서 10초 넘게 기다릴 수 있음 |
| C. 레벨을 다시 열어 그 지점부터 | 보스 공터에서 시작하는 맵 옵션 | 쓰러짐 연출이 처음부터 다시 만들어져야 함, 범위 큼 |

## 가드 자리 (Delay · 이동 뒤 첫 노드 앞, 12/14 BP 읽음 — 노드 이름은 그때 기준)
- `BP_BossArena` (Branch(DroneDown) True = 멈춤): NextAttack · FireLaser 입구 · LaserBlink · LaserFire (경고 뒤) · LaserEnd · StartWind (드론 이동 뒤) · WindSuccess (드론 대사) · WindFail (InputOn 다시 켜기) · PlayLaserHit · StartBoxBurst ×2 · PartLanded · StartPickup ×2 · DoThrow ×2 · DoPunch ×2 · PartHit ×3 (기절 모드 2 가 쓰러짐 4 를 덮지 않게) · StunEnd ×2 · ThrowFail · ShadowIntro ×6 · StartVentThrow ×3 · DroneDefeated 입구 (두 번 불려도 한 번만) = 34곳
- `BP_Player` (Branch(SkipLock) True = 멈춤): 스쿼트 구간 처음 1.7초 뒤 · EndPractice 0.6초 뒤 · 5회 끝 1초 뒤 StartLeap 앞 · StartLeap 0.4초 뒤 · EndObliquePractice 1초 뒤 · 0.6초 뒤 StartRunning 앞 = 6곳, + `TutorialEnd` 입구 Branch(TutEndDone) (두 번 불려도 한 번만)

## 새로 만드는 것
- `BP_GameManager`: 키 Ctrl+Space (`SpaceBar`, Ctrl) → 이벤트 `SkipKey` (위 표대로 나눔), 변수 `SkipQueued`, 이벤트 `BossSkipWait` (0.2초마다 BossActive 확인). 일반 SpaceBar 2개 앞에 Branch(Ctrl 안 누름).
- `BP_Player`: 변수 `SkipLock` · `TutEndDone`, 이벤트 `SkipRun` · `SkipWarm` · `SkipPoll` · `CancelChallenge`, 가드 6 + TutorialEnd 입구.
- `BP_BossArena`: 이벤트 `SkipFight`, 가드 34.
- `WBP_BunnyWake`: 이벤트 `SkipScene`.
- `BP_HomeManager`: 키 Ctrl+Space → 이벤트 `SkipKey` → Branch(TrainOn) → `FinishExit`.
- 도구: `claude_tools/build_skip.py` (단계 check · player · arena · wake · gm · home · verify), `claude_tools/pie_skip_test.py` (스킵 이벤트를 직접 불러 Play 테스트).

## 빌더에게 남긴 것 / 확인 못 하는 것
- 진짜 Ctrl+Space 키 입력은 Play 자동 테스트에서 못 누름 (에디터에 키 흉내 금지). 키 노드 → `SkipKey` 연결은 빌더 'verify' 로, 실제 키는 사용자가 확인표대로.
- 훈련소에서 마우스로 누른 UMG 버튼이 키보드 포커스를 가지고 있으면 Space 가 그 버튼을 누를 수 있음 (Slate Accept) — 사용자 확인 때 보고, 그러면 그 버튼을 포커스 안 받게 고침.

## 만들면서 정한 것 (12/14 새벽, Claude) — 결과 HANDOFF.md 62장
| # | 내용 | 이유 |
|---|---|---|
| ① | 테스트는 장면마다 "실패 먼저" 대신 한 번에: 빌드 전 `flow` · `home` 이 "SkipKey 없음" 으로 FAIL 확인 → 다섯 BP 를 다 만든 뒤 13장면 | 모든 장면이 GM 의 `SkipKey` 를 거쳐서 들어감 |
| ② | 테스트의 "스킵 뒤 대사" 는 스킵 순간 이미 떠 있던 대사를 뺌 | 오블리크 양쪽을 다 하자마자 나온 "좋아! 이제 진짜로 해 보자!" 를 스킵 뒤 대사로 셌음 (위치 · 속도 검사는 그대로라 다시 달리면 잡힘) |
| ③ | 점프 중 기다리기 검사는 진짜 `Stumble` (0.6초) 로, 섀도우 장면은 자연히 지나가게 | 파이썬이 `IsJumping` · `ShadowMet` 를 못 바꿈 ("cannot be edited on instances"). `SkipPoll` 은 IsJumping · IsStumbling 을 같은 AND 로 봄 |
| ④ | 보스 가드는 34곳 (처음 셈 31 → 목록을 다시 세어 고침) | `ARENA_GUARDS` 목록이 기준 |
