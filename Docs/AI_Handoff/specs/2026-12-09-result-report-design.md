# 스테이지 클리어 동작 리포트 (자세 점수 · 성공률 · 훈련소 추천) — 설계

- 날짜: 2026-12-09 새벽 (상의 2026-12-08 19:17 ~ 23:45)
- 요청: 팀장님 "게임이 끝나면 유사도 같은 것도 나와야 한다" (12/08 18:24 사용자 전달) → 사용자가 시안 (`STAGE CLEAR / 동작 리포트`, 1670×942) 을 보내며 "결과 화면에 이런 식으로", "실제로 운동할 때마다 한 동작에 맞춰서 값들이 변하는 거지"
- 사용자 결정은 6장. Claude 가 정한 것은 9장에 따로 모음

## 1. 왜 / 무엇이 좋아지나
- 지금 메인 스테이지 클리어 화면 (`WBP_StageClear2`, HANDOFF 20장) 은 횟수 3개 + 칼로리만 보여 줌. "얼마나 바르게 했나" 와 "다음에 무엇을 연습할까" 가 없음
- 팀장님 모듈 (`Tools/vision/fittory_gate.py`, 12/08 `ue58` 에 합침, HANDOFF 42-2) 이 동작마다 **자세 점수** (0 ~ 100) 를 이미 계산해서 OSC 로 보낼 수 있음. 지금은 기본 꺼짐 + 언리얼 쪽 받는 곳이 없음
- 성공 기준
  1. 보스를 이기고 나오는 클리어 화면에 시안처럼 동작 카드 3장 (횟수 + 동그란 % 고리), 훈련소 추천 한 줄, 예상 칼로리, 버튼 3개 (훈련소 가기 · 홈으로 · 다시 플레이) 가 보임
  2. 고리 값이 **이번 판 (이번 관람객)** 의 동작으로만 계산됨. 앞 판 · 훈련소에서 한 동작이 섞이지 않음
  3. 모델이 꺼져 있거나 값을 못 받았으면 0% 가 아니라 "—" 로 보임 (가짜 숫자를 안 보여 줌)
  4. 모델을 켠 뒤에도 카메라 · 판정 · 게임 속도가 지금과 같음
  5. "훈련소 가기" 로 홈의 훈련소 탭이 바로 열림

## 2. 목표 · 안 할 것 · 실패로 치는 것
- 목표
  1. 파이썬: 모델 모듈을 기본으로 켬 (기록 · 점수만, 막기는 계속 끔), 언리얼이 보내는 "비워" 신호를 받아 이번 판 점수를 처음부터 다시 셈, 오블리크 점수에 크로스 크런치 (보스 펀치) 가 섞이지 않게
  2. 언리얼: 판 시작 때 "비워" 를 보내고, 판 동안 오는 자세 점수를 받아 둠. 점프 스쿼트 카드 성공 · 얕은 스쿼트 횟수를 셈
  3. 클리어 화면을 새 시안대로 다시 만듦 (블루프린트만, C++ 빌드 없음)
- 안 할 것 (이번 설계 밖, 11장)
  - 게임오버 화면 · 훈련 완료 화면 · 달리는 중 HUD 에 점수 보이기
  - 모델로 동작을 막기 (`JELLY_MODEL_GATE_ACTIONS` 는 계속 `none`)
  - 횟수 세는 법 바꾸기 (카드의 "n회" 는 지금 게임이 센 값 그대로)
  - 리모컨 조작 (따로 설계됨, 42-1. 이번 화면도 나중에 리모컨 대상)
  - 자세 점수 눈금 맞추기 (`GOOD_PCT`, 팀장님 공개 영상 값 그대로)
- 실패로 치는 것
  - 앞 관람객 · 훈련소 · 앞 판의 점수가 이번 화면에 나옴
  - 값이 없는데 0% · 빈칸 · 깨진 글자가 나옴
  - 모델을 켜서 카메라 fps 가 떨어지거나 파이썬이 죽음 (포트가 이미 쓰이는 경우 포함)
  - 보스전 크로스 크런치 (펀치) 가 오블리크 자세 점수에 들어감
  - 판의 마지막 몇 회 점수가 화면에 안 들어감 (모듈이 1초에 한 번까지만 보내서)
  - 클리어 화면에서 Enter · 버튼이 두 번 돌거나, 버튼을 못 누름

## 3. 지금 구조 (조사한 것, 12/08 ~ 12/09)
- **파이썬** (`Tools/vision/runner_pose.py`, Play 마다 `FittoryRuntimeSubsystem` 이 새로 켜지만 **같은 Play 안에서 레벨을 바꿔도 계속 돎** = L_Home 훈련 → L_MainStage → 다시 플레이가 한 프로세스)
  - 언리얼로: `SimpleUDPClient('127.0.0.1', 7000)`. 언리얼에서 받는 것: 공유 메모리 명령 `CMD_RECALIBRATE` 하나 (E 키, C++ `RequestRecalibrate`)
  - `gate = ModelGate.from_env()` — `JELLY_MODEL_GATE=1` 일 때만. `JELLY_MODEL_OSC=1` 이면 `gate.osc = osc`
  - 규칙 신호 때 `gate.check('squat' | 'jumpsquat' | 'stretch_left' | 'stretch_right' | 'lunge')`, 얕은 스쿼트 `gate.note_fail('squat')`. 크로스 크런치 · 사이드 런지는 `check` 안 부름
- **모듈** (`fittory_gate.py`, 팀장님 파일)
  - 1회 찾기를 스스로 함: 엉덩이 오르내림 = 스쿼트 · 런지 · 사이드 런지 후보, 무릎 들기 = 크런치 후보. 1회가 끝나면 그동안 모델이 본 동작의 기준과 코사인 유사도 → 백분위 → `form_score` (바른 사람 보통 수준 = 85점)
  - 크런치 모델 분류는 같은 쪽 · 반대쪽 팔꿈치를 **둘 다** 크런치로 배움 → 보스 크로스 크런치도 오블리크 기준으로 채점됨
  - 점수 · 실패가 생길 때마다 `_save_summary()` → 바뀐 동작만 `/jelly/model/report [동작, 횟수, 깊이 달성률, 기준 범위 비율, 자세 점수]` (없으면 −1). 단 **1초에 한 번까지** — 그 안에 생긴 마지막 값은 다음 일이 생길 때까지 안 나감
  - 판을 비우는 방법이 없음 (프로세스가 끝날 때까지 쌓임)
  - 동작 이름: `squat` / `jump_squat` (점수 없음) / `lunge` / `side_lunge` / `crunch` (= 오블리크)
- **언리얼**
  - `BP_GameManager` OSC 받기 → `CountRep(Method)` (달리는 중 · 보스 중 `squatup` → `RepSquat`, `stretch` → `RepStretch`, `jumpsquat` → `RepJump`) → 보스 / 달리기로 나눔. `/jelly/model/*` 은 지금 아무 데도 안 감
  - 메인 카드 20장: 스쿼트 6 · 점프 스쿼트 8 · 오블리크 6 (`BP_ObstacleTrigger`, `BP_Player.StartChallenge` → 3초 뒤 `ChallengeTimeout` 에서 성공 · 실패)
  - 클리어: `BP_BossArena.ShowStageClear` → `WBP_StageClear2` 만들기 → `SquatReps` · `StretchReps` · `JumpReps` 넣고 `ApplyRecord` → 키보드 포커스 `Btn_Home`. 매니저 Enter = `ClearWidget.GoHome`
  - `WBP_StageClear2` 는 배치표 (`Docs/UI_Source/StageClear/spec/`) → `build_home_ui.py` 로 만들고, 그래프는 `build_stage_clear2.py`
  - 홈: `WBP_Home.SetTab(1)` = 훈련소 탭 (HANDOFF 18장). 레벨 옵션 읽기는 `BP_GameManager` 의 `NoOpening` 과 같은 방법 (`HasOption(GetGameMode.OptionsString, …)`)

## 4. 화면 (시안 + 정한 것)
```
 ┌──────────────── STAGE CLEAR ────────────────┐
 │ ────────────── 동작 리포트 ───────────────  │
 │ ┌─ 스쿼트 ─┐  ┌─ 오블리크 ─┐  ┌ 점프 스쿼트 ┐ │
 │ │   12회   │  │    10회    │  │     8회    │ │
 │ │  ( 62% ) │  │  ( 88% )   │  │  ( 75% )   │ │
 │ │ 자세 점수 │  │ 자세 점수   │  │   성공률    │ │
 │ └──────────┘  └────────────┘  └────────────┘ │
 │ ┌ 훈련소 추천 ──────────┐ ┌ 🔥 예상 소모 칼로리 ┐ │
 │ │ 스쿼트 깊이 연습        │ │     24 kcal      │ │
 │ │ 얕게 앉은 스쿼트가 3회… │ └──────────────────┘ │
 │ └──────────────────────┘                        │
 │ [ 훈련소 가기 ]  [ 홈으로 ]  [ 다시 플레이 ]       │
 └───────────────────────────────────────────────┘
```
- 화면 뒤는 지금처럼 진짜 3D 장면 (문 앞 버니 + 쓰러진 드론 + 별, `PlaceClearShot`)
- 세 번째 카드: 시안은 "런지" 지만 메인 스테이지에 런지가 없어서 **점프 스쿼트** (사용자 결정)

| 칸 | 값 | 값이 없을 때 |
|---|---|---|
| 카드 횟수 "n회" | 게임이 센 값 `RepSquat` · `RepStretch` · `RepJump` (지금 그대로) | "0회" |
| 스쿼트 고리 | 모듈 `squat` 의 `form_score` (반올림 %) | "—" + 회색 고리 |
| 오블리크 고리 | 모듈 `crunch` 의 `form_score` (오블리크 1회만, 7-1 ③) | "—" + 회색 고리 |
| 점프 스쿼트 고리 | 카드 성공률 = 성공한 점프 스쿼트 카드 ÷ 나온 점프 스쿼트 카드 × 100 (보통 n / 8) | 카드가 0장이면 "—" |
| 고리 색 | 70 이상 초록 (시안 민트), 70 미만 주황 (시안 주황) | 회색 |
| 고리 아래 작은 글 | 스쿼트 · 오블리크 "자세 점수", 점프 스쿼트 "성공률" | 같음 |
| 칼로리 | 지금 식 그대로 `floor(스쿼트 × 0.6 + 오블리크 × 0.3 + 점프 × 1.0)` | "0 kcal" |

- **훈련소 추천** = 값이 있는 고리 중 가장 낮은 것 (같으면 스쿼트 → 오블리크 → 점프 스쿼트 순)

| 가장 낮은 고리 | 제목 (주황) | 한 줄 |
|---|---|---|
| 스쿼트, 얕은 스쿼트 ≥ 1회 | 스쿼트 깊이 연습 | 얕게 앉은 스쿼트가 n회 있었어요 (n = 이번 판 `/jelly/squatfail` 수) |
| 스쿼트, 얕은 스쿼트 0회 | 스쿼트 자세 연습 | 자세 점수가 가장 낮았어요 |
| 오블리크 | 오블리크 자세 연습 | 자세 점수가 가장 낮았어요 |
| 점프 스쿼트 | 점프 스쿼트 연습 | 놓친 점프 스쿼트가 n번 있었어요 (n = 나온 카드 − 성공 카드) |
| 값이 있는 고리가 모두 70 이상 | 고르게 잘했어요! | 훈련소에서 다른 운동도 해 봐요 |

- 버튼: **훈련소 가기** (주황, 처음 키보드 포커스) = `L_Home` 을 열고 훈련소 탭 · **홈으로** (남색) = `L_Home` · **다시 플레이** (남색) = `L_MainStage` (지금과 같음). 매니저 Enter (포커스가 빠졌을 때) = 훈련소 가기
- 아래 버니 대사 띠 (`BunnyLine`) 는 시안에 없고 판이 커져서 겹치므로 뺌 (목소리가 있으면 소리는 그대로)

## 5. 고른 방법 (사용자 결정 12/08 23:45 "너 추천대로 실시간 받기 + 비워 신호로 가자")
| | 방법 | 좋은 점 | 나쁜 점 |
|---|---|---|---|
| **A (고름)** | 파이썬이 점수가 바뀔 때마다 OSC 로 보내고 (이미 있는 `/jelly/model/report`), 언리얼은 판 시작 때 "비워" 신호를 보냄 | 모듈 계산을 그대로 씀, 블루프린트만, 화면이 뜰 때 기다릴 것 없음 | 파이썬에 받는 곳 (UDP 7001) 을 새로 염, 신호가 안 닿을 때 처리 필요 (확인 답) |
| B | 클리어 때 언리얼이 `model_summary.json` 파일을 읽음 | 파이썬 거의 안 바꿈 | 블루프린트로 JSON 을 못 읽어 C++ + 빌드, 파일은 1초마다라 마지막 값이 늦을 수 있음, 판 비우기는 어차피 필요 |
| C | 언리얼이 1회마다 오는 유사도 (`/jelly/model/similarity`) 를 모아 직접 계산 | 판 구분이 언리얼 안에서 끝남 | 팀장님 계산 (백분위 중앙값 → 동작별 눈금) 을 블루프린트로 다시 짜야 하고, 모듈이 바뀌면 둘이 달라짐 |

## 6. 사용자 결정 (12/08)
1. 메인 스테이지 클리어 화면을 새 시안대로 (사용자가 12/08 23:27 에 보낸 시안 → `Docs/UI_Source/StageClear/mockup/stage_clear_report_mockup.jpg`)
2. 카드 3장 = 스쿼트 · 오블리크 · 점프 스쿼트, 횟수 = 지금 게임이 센 값
3. 고리: 스쿼트 · 오블리크 = 팀장님 `form_score`, 점프 스쿼트 = 카드 성공률 "성공률" (모델에 점프 스쿼트 기준이 없어서)
4. 고리 색 70 이상 초록, 아래 주황
5. 추천 = 가장 낮은 고리, 제목 · 문구는 4장 표 (위 3줄)
6. 버튼 훈련소 가기 (주황, 먼저 골라짐) → 홈 훈련소 탭, 홈으로 · 다시 플레이 · 칼로리는 지금처럼
7. 판이 시작할 때마다 점수 비움, 모델이 꺼졌으면 "—"
8. 모델 모듈 기본 켜기 (기록 · 점수만, 막기 없음)
9. 이번엔 클리어 화면만 (게임오버 · 훈련 완료 · 달리는 중 HUD 는 나중)
10. 방법 A (5장)

## 7. 설계 (정한 것)

### 7-1. 파이썬
① **기본 켜기**: `jellygym/managed_runtime.py` 가 파이썬을 켤 때 `JELLY_MODEL_GATE=1` · `JELLY_MODEL_OSC=1` 을 `setdefault` (환경 변수로 끌 수 있음 = 운영자 비상용). `JELLY_MODEL_GATE_ACTIONS` 는 안 건드림 (기본 none = 막지 않음). `run.bat` 은 그대로 (꺼짐)

② **"비워" 신호 받기**: 새 파일 `jellygym/modelctl.py` (계산 · 소켓만, cv2 없음, 테스트 가능)
- `ModelControl(port=7001)`: 데몬 스레드에서 `pythonosc` 서버 `127.0.0.1:7001`, 주소 `/jelly/model/reset` 이 오면 플래그만 세움. 포트를 못 열면 한 줄 출력하고 아무것도 안 함 (게임은 그대로)
- `runner_pose.py` 메인 루프 (프레임마다): `if ctl.take_reset(): gate and gate.reset(); osc.send_message('/jelly/model/resetok', 1)` — 리셋 일은 메인 스레드에서만 (게이트 상태를 두 스레드가 같이 만지지 않게). 게이트가 꺼져 있어도 `resetok` 은 보냄 (언리얼 대기를 끝내려고; 그러면 점수가 안 와서 "—")
- `runner_pose.py` 의 바뀐 줄은 `# REPORT` 표시

③ **모듈 (`fittory_gate.py`) 에 더하는 것** — 팀장님 파일이라 **더하기만**, 기본 동작은 그대로, 줄마다 `# FITTORY` 표시, 테스트 추가
- `reset()`: 이번 판 숫자를 처음 상태로 — `stats` · `sims` · `detects` · `fails` · `vetoes` · `model_lunges` · `last_score` · `_rep_sent` · `_rec_sent` · 진행 중인 1회 (`_hip` · `_knee`) · `_obl_t`. 기록 파일 (`model_log` · `model_pose`) 은 이어 쓰고 `reset` 한 줄을 남김, 요약 json 은 바로 새로 씀. 모델 · 기준 · 관절 버퍼는 그대로
- 마지막 값 놓치지 않기: `_save_summary` 가 1초 제한으로 건너뛰면 `_sum_pending = True`, `tick()` (0.2초마다) 이 1초가 지났고 pending 이면 다시 부름 → 마지막 점수도 1.2초 안에 나감
- 오블리크만 채점 (`crunch_rule_only`, 기본 False = 팀장님 동작 그대로, `runner_pose.py` 가 True 로 켬): `check('stretch_left' | 'stretch_right')` 때 시각을 `_obl_t` 에 적고, 무릎 1회가 끝날 때 그 1회 안 (시작 − 0.3초 ~ 끝) 에 오블리크 신호가 있었을 때만 `crunch` 로 채점. 크로스 크런치 (보스 펀치) · 그냥 무릎 들기는 채점 안 함

### 7-2. 언리얼 — 받기 · 세기 (`BP_GameManager`, 블루프린트만)
- 새 변수: `ModelClient` (OSC Client), `ModelAcked` (Bool), `ResetTries` (Int), `FormSquat` · `FormCrunch` (Float, −1), `RepSquatFail` (Int)
- 비우는 때를 달리기 시작으로 한 이유: 워밍업 (허리 돌리기) · 시작 화면에서 움직인 것이 엉덩이 1회로 잡혀 들어가지 않게, `CountRep` 이 세기 시작하는 때와 같게
- 비우기: 메인 스테이지에서 **달리기가 시작될 때** (워밍업 허리 돌리기 5회가 끝나 `RunStarted` 가 true 가 되는 곳, `IsMainStage` 일 때만) → 새 커스텀 이벤트 `ResetModel`: `FormSquat` · `FormCrunch` = −1, `ModelAcked` = false, `ResetTries` = 0 → `SendModelReset`. `SendModelReset`: 클라이언트가 없으면 `Create OSC Client (127.0.0.1, 7001)` → `/jelly/model/reset` 보내기 → `ResetTries + 1` → 확인 답이 없고 `ResetTries < 30` 이면 1초 뒤 다시 (파이썬이 아직 안 떴을 때 대비)
- 받기: OSC 받기의 맨 앞 (`CountRep` 앞, 보스 · 달리기 나누기 전) 에 `Method` 로 나눔
  - `resetok` → `ModelAcked` = true (다시 보내기 멈춤)
  - `report` → `ModelAcked` 일 때만: 문자열 0번 = 동작, 실수 3번째 값 = 자세 점수 (보낸 순서: 정수 횟수 1개 + 실수 3개 = 깊이 · 범위 · 자세). `squat` → `FormSquat`, `crunch` → `FormCrunch`, 나머지는 무시. −1 은 그대로 −1 ("—")
  - 그 밖의 `/jelly/model/*` (`signal` · `similarity` · `recommend`) 는 무시 (지금처럼 아무 데도 안 감)
- `CountRep` 에 `squatfail` → `RepSquatFail + 1` (달리는 중 · 보스 중만, 다른 셈과 같은 조건)

### 7-3. 언리얼 — 점프 스쿼트 카드 성공률 (`BP_Player`)
- 새 변수 `JumpCards` · `JumpCardsOk` (Int). `StartChallenge` 에서 `Action` 이 `jumpsquat` 로 시작하면 `JumpCards + 1`, `ChallengeTimeout` 의 성공 갈래에서 같은 조건이면 `JumpCardsOk + 1`
- 튜토리얼에는 점프 스쿼트 카드가 없음 → 메인만 해당

### 7-4. 언리얼 — 클리어 화면 (`WBP_StageClear2` 다시 만들기)
- 이름은 그대로 (`BP_BossArena.ShowStageClear` · 매니저 `ClearWidget` 길이 그대로). 배치는 새 시안에서: 판 · 제목 그림 · "동작 리포트" 줄 · 카드 3장 · 추천 칸 · 칼로리 칸 · 버튼 3개 (`Docs/UI_Source/StageClear/` 의 그림 자르기 + 배치표 → `build_home_ui.py`, 시안 칸 점수 PASS < 16 은 지금과 같은 방법)
- 고리: 새 UI 머티리얼 `M_UI_Ring` (스칼라 `Percent` 0 ~ 1, 벡터 `FillColor`, 고리 두께 · 바탕 고리 색은 시안 값) → 카드마다 이미지 + 동적 머티리얼 인스턴스. % 글자는 고리 가운데 TextBlock
- 새 변수 (화면): `SquatReps` · `StretchReps` · `JumpReps` (지금 것), `FormSquat` · `FormCrunch` (Float), `JumpCards` · `JumpCardsOk` · `SquatFails` (Int). `ApplyRecord` 가 4장 표대로 글 · 고리 · 색 · 추천 · 칼로리를 채움
- `ShowStageClear` (BossArena) 가 매니저 · 플레이어에서 위 값을 넣고 `ApplyRecord` (지금 넣는 곳에 이어서), 포커스 = `Btn_Train`
- 버튼: `Btn_Train` 훈련소 가기 → `Open Level (L_Home, Options "Training")`, `Btn_Home` → `L_Home`, `Btn_Retry` → `L_MainStage`. 매니저 Enter 갈래 = `ClearWidget.GoTraining`

### 7-5. 홈 — 훈련소 탭으로 열기 (`BP_HomeManager`)
- BeginPlay 에서 `WBP_Home` 을 만든 바로 뒤: `HasOption(GetGameMode.OptionsString, "Training")` 이면 `SetTab(1)` (홈 화면 위에 훈련소 탭이 골라진 상태 = 사용자가 훈련소 탭을 누른 것과 같음)

### 7-6. 값이 어떻게 흐르나
```
달리기 시작 (워밍업 끝) ─▷→ ResetModel ─▷→ (7001) /jelly/model/reset ─▷→ 파이썬 gate.reset() ─▷→ (7000) /jelly/model/resetok ─▷→ ModelAcked
달리기 · 보스전 동작 ─▷→ 모듈이 1회마다 점수 ─▷→ (7000) /jelly/model/report ─▷→ FormSquat · FormCrunch (ModelAcked 일 때만)
게임 신호 squatup · stretch · jumpsquat · squatfail ─▷→ CountRep ─▷→ RepSquat · RepStretch · RepJump · RepSquatFail
점프 스쿼트 카드 ─▷→ BP_Player JumpCards · JumpCardsOk
문 밖 ─▷→ ShowStageClear ─▷→ WBP_StageClear2 값 넣기 ─▷→ ApplyRecord
```

| 경우 | 화면 |
|---|---|
| 모델 켜짐, 정면 카메라, 스쿼트 · 오블리크를 함 | 고리 3개 모두 숫자 |
| 모델 꺼짐 (환경 변수) / 가중치 없음 | 확인 답은 오지만 점수가 안 옴 → 스쿼트 · 오블리크 "—", 점프 스쿼트 성공률만 |
| 파이썬 받는 포트를 못 엶 / 30초 동안 확인 답 없음 | `ModelAcked` false → 점수를 안 받음 → "—" (앞 판 값이 섞일 수 없음) |
| 오블리크 1회가 채점 조건 (관절 · 모델 판단) 을 못 넘음 | 오블리크 "—" |
| 판 도중 파이썬이 죽고 다시 켜짐 | 다시 켜진 뒤 동작만 점수 (확인 답은 앞 프로세스 것) — 드문 경우라 그대로 둠 |

## 8. 확인 방법
- 파이썬 테스트 (컨테이너, `Tools/vision/tests`, 지금 180개 + 새 것)
  - `reset()` 뒤 요약 · report 가 비고, 다음 1회부터 다시 나감 (같은 값도 다시 보냄)
  - 1초 안에 두 번 생긴 점수 → 두 번째가 `tick()` 으로 1.2초 안에 나감
  - `crunch_rule_only`: 오블리크 신호가 있는 무릎 1회만 채점, 없는 것 (크로스 크런치 흉내) 은 안 함. 끄면 지금과 같음
  - `ModelControl`: 진짜 UDP 로 `/jelly/model/reset` 을 보내면 `take_reset()` 이 한 번만 True, 포트가 이미 쓰이면 예외 없이 꺼진 채로
  - 팀장님 테스트 24개 · 우리 테스트 156개 그대로 통과
- 새 `/jelly/model/*` 메시지가 지금 판정에 안 끼는지: 메인 달리기 `Switch` · 보스 갈래 · L_Home 훈련 세기 (`HandleMotion`) 에 `signal` · `similarity` · `recommend` · `report` 를 섞어 보내도 횟수 · 이동이 그대로 (`pie_train_test.py` `moves` · `full`, `pie_boss_moves_test.py` 도 다시)
- 언리얼 Play 자동 테스트 (`pie_stage_clear_test.py` 'report' 새 계획, 앞뒤로 `pie_sound_test.py` pre / post + `save_guard.py`)
  - 테스트가 7001 에서 듣고 있다가 메인 시작 때 `/jelly/model/reset` 이 오는지, `resetok` 을 보내기 전 보낸 report 는 무시되는지
  - 가짜 OSC 로 squatup 12 · stretch 10 · jumpsquat 8 · squatfail 3 + report (`squat` 62, `crunch` 88) + 점프 카드 8장 중 6장 성공 → 클리어 화면 글 · 고리 % · 색 (주황 · 초록 · 초록) · 추천 "스쿼트 깊이 연습 / 얕게 앉은 스쿼트가 3회 있었어요" · 칼로리 · 포커스 `Btn_Train`
  - report 없음 → "—" 두 개 + 회색, 추천은 점프 스쿼트 기준
  - 모두 70 이상 → "고르게 잘했어요!"
  - 훈련소 가기 → L_Home 훈련소 탭, 홈으로 → L_Home 스토리 탭, 다시 플레이 → L_MainStage 에서 다시 비우기
  - 사진 (에디터 창이 떠 있을 때만) 으로 시안과 나란히
- 사용자 웹캠 Play (Claude 가 할 수 없음): 메인 한 판 → 화면 숫자 확인, Claude 가 `runtime.log` (카메라 fps · 자세 ms) 와 `model_summary.json` 을 읽어 모델을 켜기 전 숫자 (11/17: 19 ~ 20 fps, 12 ~ 20 ms) 와 비교. fps 가 눈에 띄게 떨어지면 기본 켜기 (7-1 ①) 만 되돌리고 고리는 "—" 로 둔 채 사용자와 다시 정함

## 9. 빌더에게 맡기는 것 / Claude 가 정한 것 (사용자가 보고 고칠 수 있음)
- Claude 가 정함: 고리 아래 작은 글 ("자세 점수" / "성공률") · 스쿼트 얕은 횟수 0 일 때 "스쿼트 자세 연습" · 모두 70 이상일 때 "고르게 잘했어요!" 줄 · 같은 점수일 때 순서 · 버니 대사 띠 빼기 · 매니저 Enter = 훈련소 가기 · 받는 포트 7001 · 확인 답 기다리기 1초 × 30번 · 오블리크 채점 창 (시작 − 0.3초 ~ 끝)
- 빌더가 정함: 시안에서 그림 자르기 (제목 · 불꽃 · 주황 버튼), 배치표 좌표, 고리 머티리얼 식 (각도 마스크) · 두께, OSC 노드 종류 (Get OSC Message Strings / Floats 등), 새 노드 자리
- 모르는 것: 실제 웹캠에서 자세 점수가 어느 정도로 나오는지 (팀장님 눈금은 공개 영상), 모델을 켰을 때 노트북 CPU 부담

## 10. 작업 순서 (계획에서 자세히)
1. 파이썬: 모듈 더하기 3개 + `modelctl.py` + runner · managed_runtime + 테스트 (컨테이너)
2. 시안 그림 · 배치표 · 고리 머티리얼 (컨테이너 + 에디터)
3. `WBP_StageClear2` 다시 만들기 + 그래프 (`build_stage_clear3.py` 새 도구)
4. `BP_GameManager` · `BP_Player` · `BP_BossArena` · `BP_HomeManager` 그래프
5. Play 자동 테스트 + 사진 → 문서 → 사용자 커밋 → 사용자 웹캠 한 판

## 11. 이번 설계 밖 (나중에 정할 것)
- 게임오버 화면 · 훈련 완료 화면 · 달리는 중 HUD 에 점수
- 훈련소에서 추천 운동을 미리 골라 두기 ("훈련소 가기" 가 지금은 탭만 엶)
- 자세 점수를 실제 게임 기록으로 다시 맞추기 (`GOOD_PCT`) — 사용자 · 팀장님 웹캠 기록이 쌓이면
- 리모컨 조작에 이 화면 넣기 (42-1 설계의 화면 표에 `Btn_Train` 추가)
