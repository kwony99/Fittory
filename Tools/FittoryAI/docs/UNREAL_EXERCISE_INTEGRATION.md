# Fittory 스쿼트·제자리 런지 → Unreal 연결 가이드

**2026-10-10 추가:** 팀원 전달용 미션 구역 액터·카메라 HUD·Windows 실행 묶음은 [최신 통합 안내](../handoff/README.md)를 먼저 따른다. `start_unreal.py`는 운동 구역 명령을 기다리며 같은 웹캠의 JPEG 미리보기를 전송한다. 아래의 영상 미전송 설명은 기존 옵션 없는 실행에 해당하며, 이제 `--stream-preview`로 전송할 수 있다.

2026-10-09. 대상은 **`start_game.py` / `fittory.exercise.v1` / 포트 8768**이다. 이전 `start_fittory.py`(8767)와 `JellyGymReceiver`(8766) 문서를 혼용하지 않는다. 이 문서의 Blueprint 이름은 만들기를 제안하는 이름이며, 완성된 `.uasset`이 제공되는 것은 아니다.

현재 제공: Python 판정/통신 코드, Unreal C++ 소스 플러그인, Blueprint 연결 절차. **이 Mac에는 Unreal이 없어 플러그인의 UHT/UBT 빌드, Blueprint 실행, 패키징은 아직 검증하지 못했다.** 실제 팀 프로젝트의 UE 버전에서 빌드 확인이 필요하다.

## 1. 무엇을 어디에서 처리하는가

```text
웹캠 → Python: 관절 추출 → 운동 인식 → 한 동작 완료/중단 판정
                      ↓ WebSocket: 상태 + 개별 동작 이벤트
                 Unreal FittoryReceiver
                      ↓
         횟수 UI / 안내 자막·음성 / 캐릭터 반응 / 미션 진행

Unreal → Python: 스쿼트·런지 선택, 목표 횟수, 일시정지, 다시 준비
```

Python은 운동 종류·깊이·동작 복귀·추적 상태를 확인한다. Unreal은 캐릭터의 말투, 효과음, 보상, 컷신, 카메라 이동과 스토리를 결정한다. 모델이 대사를 학습할 필요는 없다. 예를 들어 `retry_depth`를 받으면 Unreal에서 “조금만 더 내려갔다가 다시 해보자!”라는 자막과 미리 녹음한 음성을 연결한다.

기본 일반 게임 모드는 **완료한 운동 종류가 맞으면 인정하고 자세 모델 점수는 참고로만 사용**한다. 완벽한 자세를 요구하는 모드가 아니다. 낮은 `LastModelScore`만 보고 Unreal에서 다시 실패 처리하면 이 정책이 무효화된다. 스쿼트는 요청에 따라 이전보다 최소 하강량이 10% 늘었고, 런지는 기존 기준을 유지한다.

## 2. 먼저 같은 컴퓨터에서 연결하기

### Python

`jellygym_ai` 폴더에서:

```bash
python3 start_game.py --exercise squat --target 5
```

5는 시험용 예시이며 확정 게임 규칙이 아니다. 카메라 권한을 허용하고 Python 창에 화면과 관절이 보이는지 확인한다. Unreal 연결 후에는 `--headless`로 Python 창을 숨길 수 있다. 이때도 카메라와 모델은 계속 실행된다.

### Unreal 소스 플러그인 설치

1. 에디터를 종료한 뒤 `unreal/JellyGymBridge` 폴더 전체를 게임 프로젝트의 `Plugins/JellyGymBridge`로 복사한다. 이전 복사본이 있다면 이번 소스로 갱신한다.
2. `<게임>/Plugins/JellyGymBridge/JellyGymBridge.uplugin`과 그 옆의 `Source/`가 있는지 확인한다.
3. Blueprint 전용 프로젝트라면 C++ 클래스 하나를 추가해 C++ 빌드 환경을 준비한다. 팀에서 쓰는 Unreal 버전의 프로젝트 파일을 생성하고 에디터 타깃을 빌드한다. C++ 반영은 에디터 재시작과 전체 빌드로 확인한다.
4. Plugins에서 JellyGym Bridge가 활성화됐는지 확인한다.
5. Actor Blueprint `BP_ExerciseManager`를 만들고 **FittoryReceiver** 컴포넌트를 추가한다. `JellyGymReceiver`가 아니다. 레벨에 매니저를 하나만 배치한다.
6. 컴포넌트의 다음 두 속성을 **모두** 변경한다. 호환성 때문에 코드 기본값은 이전 실행기 값이다.

| 속성 | 새 실행기에 사용할 값 |
|---|---|
| ServerUrl | `ws://127.0.0.1:8768` |
| ProtocolName | `fittory.exercise.v1` |
| SmoothSeconds | 기본 0.08초부터 시험 |

7. BeginPlay에서 컴포넌트의 `OnExerciseResult`, `OnFittoryEvent`에 이벤트를 바인딩한 뒤 `Connect`를 호출한다.
8. `bConnected`와 `bFresh`가 모두 참이 될 때까지 기다린다. `Connect` 바로 다음 실행 핀에서 `StartScene`을 호출하면 아직 연결되지 않아 실패할 수 있다.

Python은 현재 `127.0.0.1`에만 바인딩한다. **Mac에서 Python, 다른 Windows PC에서 Unreal을 실행할 때는 IP만 바꿔서 연결할 수 없다.** 우선 동일 PC 구성을 시험한다. 두 PC가 필요하면 별도 터널 또는 서버 바인딩·접근 제어 구성이 필요하며, 이 변경에는 포함하지 않았다. 다른 PC로 옮길 때 Mac의 `.venv`를 복사하지 말고 해당 OS에서 의존성을 설치한다.

## 3. Blueprint에서 운동 미션 시작하기

연결 준비가 된 뒤 스쿼트 구간 진입 이벤트에서:

```text
StartScene(NewSceneId="squat", TargetReps=5, TargetHoldSeconds=0)
    → 반환된 request_id를 PendingRequestId에 저장
    → 빈 문자열이면 아직 전송 불가: 연결 상태를 표시
    → LastRequestId == PendingRequestId가 된 뒤 bLastRequestOK 확인
```

런지 구간은 `NewSceneId="lunge"`를 사용한다. 명령 전송 성공과 Python 적용 성공은 다르다. `bLastRequestOK=false`면 `LastRequestError`를 개발용 로그에 표시한다. 응답이 없으면 연결 상태를 확인하고 사용자가 다시 시작하도록 한다. 매 Tick마다 명령을 반복 전송하지 않는다. 현재는 최신 응답 한 개만 제공하므로 명령도 한 번에 하나씩 처리한다.

| Unreal 호출 | Python 동작 |
|---|---|
| `StartScene("squat", N)` | 새 스쿼트 미션, 횟수 초기화, 다시 준비 |
| `StartScene("lunge", N)` | 새 제자리 런지 미션, 횟수 초기화, 다시 준비 |
| `SendAction("pause")` | 일시정지, 진행 중 동작 취소, 인정 횟수 유지 |
| `SendAction("resume")` | 재개, 준비 자세 재확인 |
| `SendAction("recalibrate")` | 발 배치 변경 후 다시 준비, 인정 횟수 유지 |
| `SendAction("restart")` | 같은 운동으로 새 미션, 횟수 초기화 |

`StartScene`은 새 미션을 만드는 명령이므로 UI 갱신용으로 호출하지 않는다. 목표는 1~100 정수다. 완료한 미션은 resume으로 다시 열 수 없고 restart 또는 StartScene을 사용한다. `TargetHoldSeconds`, `demo_finished`는 이 실행기의 기능이 아니다. 시범/스토리 영상 중에는 pause를 적용하고, 영상 종료 후 StartScene으로 운동을 시작한다. 현재 실행기는 시작하자마자 준비/운동을 처리하므로 본 게임에서 사용할 횟수는 구간 진입 시 새 미션을 시작해 구분한다.

## 4. 횟수와 게이지 표시하기

Widget Blueprint `WBP_ExerciseHUD`에 횟수 텍스트, 안내 텍스트, 진행률 막대, 깊이 막대를 만든다. 매니저가 수신 컴포넌트의 현재 값을 읽어 위젯을 갱신하게 한다.

| 컴포넌트 속성 | UI/게임 용도 |
|---|---|
| `AcceptedRepetitions`, `TargetRepetitions` | `2 / 5` 형식 표시. Python 값을 그대로 대입 |
| `Progress` | 목표 대비 인정 횟수 비율, 0~1 |
| `DepthProgress` | 이번 동작의 게임 깊이 기준 대비 하강량, 0~1. 자세 점수 아님 |
| `bDepthReached` | 현재 반복 중 기준 깊이의 관측 시간이 확인됨. 이후 복귀 필요 |
| `Phase` | calibrating / ready / descending / bottom / ascending / paused / complete / tracking_lost |
| `Feedback` | 현재 상태에 대한 기본 안내 문구 |
| `ExpectedExercise`, `RecognizedExercise` | 지정 운동 / 임시 인식. 임시 인식으로 보상하지 않음 |
| `SmoothedCrouch` | 웅크림 시각 효과용 0~1 신호. 횟수 판정에 사용하지 않음 |
| `bFresh`, `bTrackingValid`, `bInputEnabled` | 연결·추적·입력 유효 상태 |

**매 Tick에 횟수를 +1 하지 않는다.** 표시 횟수는 `AcceptedRepetitions`를 그대로 사용한다. 한 번의 점프/충전 효과는 아래의 `repetition_accepted` 이벤트에서 실행한다. 연결 복구 시 이벤트를 놓쳤더라도 횟수/진행률은 최신 상태로 복원할 수 있다.

`Feedback`를 자막으로 계속 표시하는 것은 가능하지만, 그 문자열을 Tick마다 음성으로 읽으면 안 된다. 동작 결과 대사를 2초 정도 표시하는 동안에는 기본 상태 문구가 덮어쓰지 않게 `FeedbackUntil` 같은 UI 타이머를 둔다. 연결 끊김 안내는 우선 표시한다.

## 5. “카운트가 안 되면 다시 해보자” 연결하기

이번 소스에 추가한 `OnExerciseResult`를 사용한다. Blueprint에서 `Bind Event to On Exercise Result`를 연결하고, 이벤트의 `Result` 핀을 분리하거나 `Break Fittory Exercise Result`로 값을 꺼낸다. 이름의 띄어쓰기는 UE 표시 방식에 따라 다를 수 있다.

Result에는 해당 동작의 `EventId`, `MissionId`, `Type`, `Decision`, `Reason`, `FeedbackCode`, `Message`, `ExpectedExercise`, `RecognizedExercise`, `AcceptedRepetitions`가 들어 있다. `Message`는 바로 자막으로 쓸 기본 문장이다. 캐릭터 대사는 `FeedbackCode`로 선택한다. 같은 패킷에 여러 동작이 묶여 올 수 있으므로 이벤트 처리 시 최신 상태의 `QualityDecision`을 대신 읽지 않는다.

| FeedbackCode | 발생 상황 | 게임 대사 예시 | 횟수 |
|---|---|---|---|
| `accepted` | 완료한 동작 인정 | “좋아, 한 번 성공!” | Python이 이미 반영 |
| `retry_depth` | 시작한 동작이 기준 깊이를 충분히 충족하지 못하고 복귀 | “조금만 더 내려갔다가 다시 해보자!” | 유지 |
| `retry_tempo` | 깊이에는 도달했으나 그 깊이의 관측 시간 또는 전체 동작 시간이 부족 | “조금 천천히 내려갔다 올라와 보자!” | 유지 |
| `wrong_exercise` | 지정한 운동과 다른 운동으로 분류 | “지금은 스쿼트 차례야!” — ExpectedExercise에 맞춰 변경 | 유지 |
| `retry_uncertain` | 운동/관측 결과가 불확실 | “이번 동작을 잘 못 봤어. 다시 해볼까?” | 유지 |
| `tracking_interrupted` | 진행 중 추적 끊김/발 위치 변경 등 | “잠깐! 전신이 보이게 다시 준비해 줘.” | 유지 |
| `retry_form_reference` | strict 모드의 실험적 자세 기준 미충족 | “이번에는 기준에 못 미쳤어. 다시 해볼까?” | 유지 |

`Reason`은 상세 개발용 원인이다. `retry_depth`와 `retry_tempo`는 기존 Reason이 모두 `small_motion`이므로 분기는 FeedbackCode로 한다. `Decision`은 accepted / rejected / uncertain / wrong_exercise / ignored / unavailable이다. 작은/중단된 움직임은 완료 시도 횟수에도 포함하지 않는다. 움직임 시작 기준조차 넘지 않은 미세 움직임이나 가만히 서 있는 상태에는 결과 이벤트가 없다. 이는 실패가 아니다.

Blueprint 연결 예시(실제 붙여넣기 노드가 아닌 구성 순서):

```text
OnExerciseResult(Result)
    → 현재 MissionId와 Result.MissionId 확인
    → Switch on String(Result.FeedbackCode)
        accepted             → 성공 자막 / 짧은 성공 효과음
        retry_depth          → 재시도 자막 / 깊이 안내 음성
        retry_tempo          → 재시도 자막 / 속도 안내 음성
        wrong_exercise       → 현재 운동 이름을 포함한 안내
        retry_uncertain      → 인식 재시도 안내
        tracking_interrupted → 카메라·발 위치 안내
        retry_form_reference → strict용 일반 재시도 안내
        Default              → Result.Message가 있으면 자막만 표시
```

실패 동작 뒤에 StartScene을 다시 호출할 필요는 없다. Python은 다음 동작을 계속 받거나 준비 자세를 기다린다. 재시도마다 새 미션을 만들면 이미 성공한 횟수까지 사라진다. 런지에서 앞뒤 발을 바꿀 때만 `recalibrate`로 다시 준비한다.

현재 모델은 구체적인 자세 오류 종류를 학습하지 않았다. 따라서 불확실한 결과를 “무릎이 안쪽으로 들어갔어” 같은 진단으로 바꾸지 않는다. 게임 대사는 관측된 이유에 맞춰 작성한다.

## 6. 음성이 겹치지 않게 하기

게임 팀이 안내 음성 WAV/SoundWave 또는 SoundCue를 준비하고 `FeedbackCode → 자막·음성 에셋` 표를 Unreal에 만들 수 있다. 플러그인 자체에는 합성기가 없지만, Python의 `--tts` 또는 전달본 `run_unreal_voice.bat`으로 Windows 기본 한국어 음성을 출력하는 기능을 추가했다. [설치·현재 범위](WINDOWS_GAME_FLOW_TTS.md)를 참고한다. Python TTS와 Unreal 음성을 동시에 재생하지 않는다.

Blueprint 이벤트 바인딩은 [Epic Event Dispatchers](https://dev.epicgames.com/documentation/en-us/unreal-engine/event-dispatchers-in-unreal-engine) 구조를 따른다. 내레이션은 [Spawn Sound 2D](https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/Engine/UGameplayStatics/SpawnSound2D)로 재생하고 반환된 AudioComponent를 저장하면 중지·교체를 제어할 수 있다.

권장 게임 정책:

- 자막은 동작 결과마다 갱신하고, 음성은 이전 음성이 끝났으며 마지막 안내 후 약 3초가 지난 경우에만 재생한다. 3초는 조정 가능한 제안값이다.
- 프레임마다 들어오는 상태나 횟수 정체로 재생하지 않는다. 결과 이벤트를 시작점으로 쓴다.
- 한 번의 마지막 성공에는 인정·미션 완료 이벤트가 함께 발생한다. `Stage == complete`라면 일반 성공 음성을 생략하고 완료 음성을 우선한다.
- 연결/추적 문제가 반복될 때는 상태 전환 시 한 번 안내하고, 같은 대사를 계속 겹쳐 재생하지 않는다.
- 보상 이벤트는 음성의 쿨다운과 별도로 처리한다. 음성 생략 때문에 성공 보상이 누락되면 안 된다.

## 7. 보상·다음 장면·연결 복구

기존 `OnFittoryEvent(Type, Action, Reason, MissionId)`는 유지된다.

| Type | Unreal 처리 |
|---|---|
| `repetition_accepted` | 점프 입력/충전 이펙트/성공 반응 한 번 |
| `mission_completed` | 문 열기/다음 구간 진입. MissionId별 한 번 |
| `repetition_assessed` | 새 OnExerciseResult에서 대사를 처리했다면 여기서 중복 재생하지 않음 |
| `movement_ignored`, `assessment_unavailable` | 마찬가지로 OnExerciseResult로 안내 |
| `control_applied` | 명령 적용 로그. 요청 성공 확인은 request_id 응답 사용 |

이벤트 수신기는 반복 전송된 이벤트를 중복 실행하지 않는다. **첫 연결·재연결·오래된 입력에서 복구한 첫 패킷은 상태만 맞추고 과거 이벤트는 재생하지 않는다.** 오래된 점프/대사가 갑자기 나오지 않기 위한 정책이다. 따라서 단발 이벤트의 완전한 전달 보장은 아니다. 64개의 최근 이벤트 버퍼를 사용한다.

게임 진행은 `MissionId + Stage + AcceptedRepetitions` 상태로 복구한다. 예를 들어 연결 복구 후 Stage가 complete인데 그 MissionId의 완료 처리를 하지 않았다면 문 열림/완료 UI를 한 번 적용한다. 과거 점프를 몰아서 실행하지 않는다. 보상 중복 방지 키는 MissionId이며, 미션 완료와 재연결 복구가 같은 처리를 공유하게 한다.

0.5초 이상 입력이 오래되면 bFresh/bInputEnabled가 꺼진다. 이때 캐릭터 입력·충전을 멈추고 “카메라 연결을 확인하고 있어요”를 표시한다. 카운트는 유지한다. `SmoothedCrouch` 값 자체는 마지막 표시값을 유지할 수 있으므로 움직임 반영 전에 유효 상태를 확인한다. **마지막 성공 시 Stage가 complete가 되어 bInputEnabled=false가 되는 것은 정상이다.** 이미 전달된 인정/완료 이벤트를 bInputEnabled로 다시 차단하지 않는다.

Disconnect 이후 자동 재접속 기능은 없다. 재연결 버튼에서 `Connect`를 호출하거나 Unreal 측 재접속 타이머를 별도로 만든다. 재접속할 때 자동 StartScene을 호출하면 진행이 초기화되므로 사용자가 새 미션을 시작할 때만 호출한다.

현재 새 실행기는 카메라 영상을 WebSocket으로 전송하지 않는다. CameraTexture 속성은 이전 실행기의 선택적 미리보기용이며 새 실행기에서 화면 영상이 안 뜨는 것은 정상이다. 운동 입력 연결에는 영상 전송이 필요하지 않다. 또한 스쿼트/런지 신호는 걷기 인식 신호가 아니다. 카메라 전진 연출은 게임 규칙에 따라 Unreal에서 별도로 연결한다.

## 8. Unreal 담당자 확인 순서

1. Python을 실행하고 Unreal에서 bConnected=true, bFresh=true 확인.
2. StartScene("squat", 3) 요청의 ID와 성공 응답 확인. 횟수 0/3부터 표시.
3. 정상 반복 한 번 → 횟수 1 증가, 인정 이벤트 한 번, 자막/음성 중복 없음.
4. 깊이가 부족한 한 동작 → retry_depth, 횟수 유지. 가만히 서 있을 때 음성 반복 없음.
5. 진행 중 관절을 가림 → tracking_interrupted 또는 추적 대기 상태. 잘못된 자세로 단정하지 않음.
6. 마지막 반복 → 완료 처리 한 번. 일반 성공 음성과 완료 음성이 겹치지 않음.
7. 연결을 끊고 복구 → 입력 정지 후 회복, 과거 보상 재생 없음, 횟수와 완료 상태 복원.
8. 런지 미션으로 변경 → 새 MissionId/횟수 초기화. 발을 바꾸고 recalibrate → 인정 횟수 유지.
9. 실제 UE 버전에서 에디터 및 패키징 빌드, 목표 전시 PC의 카메라/FPS까지 시험.

Python에서의 검증과 Unreal에서의 검증은 별개다. 자동 시험은 합성 관절 입력으로 판정 이벤트·중복 방지·WebSocket 전달을 확인하며 실제 사용자 인식 정확도를 증명하지 않는다.

이번 변경의 로컬 검증: `tests/test_exercise_game.py`, `tests/test_squat_game_input.py`, `tests/test_fittory.py`, `tests/test_unreal_filter.py` **78개 통과**. 인정/깊이 부족/빠른 동작/추적 중단의 개별 안내, 실제 로컬 WebSocket 전달, 중복 이벤트 억제, 오래된 입력 무효화, 엔진 독립 C++ 움직임 필터를 확인했다. `python3 start_game.py --check`도 통과했다. Unreal 수신 컴포넌트 자체의 엔진 빌드나 Blueprint 실행 시험을 대신하지는 않는다.

관련: [모델·데이터·판정 정책](EXERCISE_GAME.md) · [플러그인 소스와 설치](../unreal/JellyGymBridge/README.md).
