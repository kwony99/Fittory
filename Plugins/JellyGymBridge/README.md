**자동 실행:** `UFittoryRuntimeSubsystem`이 Play/게임 시작 시 `Tools/FittoryAI`의 Python AI를 실행하고 종료 시 정리합니다. 최초 환경 설치가 필요하며, 상세 설정·로그·패키징은 `Tools/FittoryAI/docs/UNREAL_AUTOSTART.md`를 참고하세요. 수동 BAT 시험은 `bAutoStart=False`에서 진행합니다.

# JellyGym Bridge — Unreal용 수신 컴포넌트

**2026-10-10 미션 구역/HUD:** `FittoryMissionZone` 액터는 구역 진입·시작 응답·횟수 완료·장벽 해제와 `FittoryCameraWidget` 미리보기를 제공한다. 프로젝트 루트의 `FITTORY_INTEGRATION.md` 또는 원본 AI 프로젝트의 `handoff/README.md`를 따른다. 새 액터는 8768/exercise.v1을 자동 설정한다. 신규 UCLASS와 UMG 의존성을 추가했으므로 전체 Editor 빌드가 필요하며 아직 엔진에서 검증하지 못했다.

**현재 스쿼트·제자리 런지 연결은 [Unreal 운동 연동 가이드](../../docs/UNREAL_EXERCISE_INTEGRATION.md)부터 읽으세요.** 새 `OnExerciseResult`는 개별 동작의 인정/깊이 부족/인식 불확실/추적 끊김을 Blueprint로 전달합니다. 아래의 8766/8767 설명은 이전 실행기용입니다.

UE 5 계열의 런타임 WebSockets/Json API를 대상으로 작성한 소스 플러그인이다. **이 작업 환경에는 Unreal이 없어 UBT/UHT 빌드·에디터·패키징 실행은 미검증이다.** 엔진 독립 `JellyGymMotionFilter.h`만 표준 C++ 컴파일러로 검증했다. 특정 엔진 버전과의 호환성을 보증하지 않는다.

**Fittory 장면 연결(2026-10-07):** 새 `FittoryReceiver` 컴포넌트는 `start_fittory.py`의 포트 **8767**, `fittory.squat.v1` 프로토콜을 사용한다. 반복/유지 장면 명령, 연습과 재시범, 게이지, 미션 완료 이벤트, 선택적 카메라 텍스처를 제공한다. 아래의 기존 `JellyGymReceiver`(8766)와 별개다. [Fittory 실행·Blueprint 연결 가이드](../../docs/FITTORY_SQUAT.md)를 따른다. 새 컴포넌트도 Unreal 전체 빌드·카메라 텍스처 렌더링은 미검증이다.

**스쿼트·제자리 런지 시험기(2026-10-09):** `python3 start_game.py`는 **8768 / fittory.exercise.v1**을 사용한다. `FittoryReceiver`의 `ServerUrl`과 `ProtocolName`을 함께 바꾸고 `StartScene("squat", 목표횟수)` 또는 `StartScene("lunge", 목표횟수)`로 선택한다. `repetition_accepted`를 게임 입력으로 쓰며 자세 판정은 연구용이다. [새 실행기·모델 한계·필드 안내](../../docs/EXERCISE_GAME.md)를 참고한다. 기존 기본값은 8767/squat.v1로 유지된다.

## 설치와 연결

1. 이 폴더 전체를 `<게임 프로젝트>/Plugins/JellyGymBridge/`로 복사한다. `.uplugin` 바로 아래에 `Source`가 있어야 한다.
2. 프로젝트의 엔진 버전에 맞는 C++ 빌드 환경에서 프로젝트 파일을 생성하고 빌드한다. Blueprint 전용 프로젝트라면 C++ 클래스 하나를 추가해 빌드 가능한 프로젝트로 준비한다. 엔진의 Plugins 화면에서 JellyGym Bridge 활성화를 확인한다.
3. 입력을 받을 Actor에 `JellyGymReceiver` 컴포넌트를 추가한다. BeginPlay에서 `Connect`를 호출한다. EndPlay에서는 자동 정리한다. Python과 Unreal은 같은 PC에서 실행한다. 주소 기본값은 `ws://127.0.0.1:8766`이다.
4. Python 프로젝트에서 `python -m jellygym serve-results --seconds 60`을 실행한다. 카메라 없는 MOCK 신호이므로 관절·자세 정확도를 시험하는 것은 아니다.
5. Actor/AnimBP에서 매 프레임 `SmoothedMotion`을 읽어 BlendSpace 또는 원하는 애니메이션 변수에 연결한다. 이 플러그인이 메시·스켈레톤 리타게팅·애니메이션 에셋을 제공하지는 않는다.

실제 카메라 시험은 `python -m jellygym realtime --baseline --config configs/squat.json --headless --ws-port 8766 --seconds 60`이다. `--baseline`은 학습 전 연결 데모이며 올바른 자세를 판정하지 않는다. 자세가 검증된 모델로 오인하지 않는다. 사용법과 Mac 명령은 [전체 안내](../../docs/CAMERA_UNREAL_2026-10-04.md)를 참고한다.

## Blueprint에서 사용할 값

| 값 | 의미 |
|---|---|
| bConnected | WebSocket 연결 상태. 관절/모델 유효성과 별개 |
| bMotionValid | 연속 표시값이 신선하고 관측 가능함 |
| SmoothedMotion | 표시용 0..1. 스쿼트 굽힘/양팔 높이의 투영값 또는 mock 파형. 정확도 점수 아님 |
| bRecognitionValid | 최신 단계 결과가 유효함. 바른 자세라는 뜻이 아님 |
| Phase / RecognitionMode | 현재 단계 / rule_baseline, learned, mock 등 출처 |
| bQualityAssessed | 현재 Python은 항상 false. 아직 자세 평가를 하지 않음 |
| RepetitionCount | 서버 누적 완료 횟수. 초기 연결 전 과거 횟수도 포함 |
| OnRepetitions(Delta) | 새 유효 완료 횟수 차이를 한 번 전달. 기본적으로 learned/live/비합성만 허용 |
| bAllowDemoEvents | 기본 false. mock/replay/baseline의 이벤트 연결 시험에만 true |
| SourceAgeMs | 마지막 수신 패킷이 보고한 나이 + 같은 PC의 전송 지연. 매 Tick 증가하는 타이머가 아님 |

`OnRepetitions`는 현재 **바른 자세 보상 이벤트가 아니다.** 좋은 자세 보상을 만들려면 별도 검증된 품질 판정이 필요하다. 누적 횟수와 이벤트를 동시에 더하지 않는다. Delta가 여러 번이면 합계만 반영하고 과거 횟수만큼 Montage를 몰아서 재생하지 않는다.

표시값은 bMotionValid일 때 사용한다. false면 안내 UI를 띄우고 게임 입력/보상을 중단한다. 값 자체는 마지막 위치에서 동결된다. 중립 자세로 돌아가는 표현은 게임에서 만들되 운동 수행이나 반복 수로 세지 않는다. 분류 준비 중이어도 표시용 관절값이 관측되면 bMotionValid는 true일 수 있다.

## 끊김·재연결 동작

- 콜백은 잠금으로 보호된 최신 메시지 하나만 갱신한다. 파싱·UObject·Delegate 갱신은 컴포넌트 Tick에서 한다.
- 기본 SmoothSeconds=0.08은 시간 기반 지수 완화의 시정수다. 큰 값은 부드러움과 함께 반응 지연을 늘린다. 판정 결과나 반복 이벤트는 완화하지 않는다.
- source_age_ms와 같은 PC의 UTC 전송 시각을 검사하고, 이후 단조 시계로 기본 0.5초 만료를 확인한다. stale/연결 끊김/관절 누락에서는 표시를 동결하며 가상의 운동이나 유지 시간을 생성하지 않는다.
- session/sequence/시각/누적 횟수를 검사한다. 최초 연결·새 세션·명시적 재연결에서는 현재 누적값을 기준점으로 잡아 오프라인 동안의 행동을 다시 실행하지 않는다. Python 예제의 동일 세션 재접속 count 회복 정책과는 다르다.
- 자동 재연결 타이머는 제공하지 않는다. 연결이 끊기면 게임의 1~2초 타이머에서 Connect를 재호출하는 등 정책을 추가한다. 매 Tick마다 Connect를 호출하지 않는다. 사용자 종료 후에는 타이머도 해제한다.

게임 PC에서는 먼저 MOCK으로 연결/수신/프레임 완화/서버 중단/재연결을 확인하고, 웹캠 baseline으로 관측 누락을 시험한다. 이후 검증한 실제 단계 모델을 붙여 빌드와 패키징까지 확인한다. 매 패킷마다 애니메이션을 처음부터 시작하지 않도록 AnimBP에서 확인한다.

참조: [IWebSocket](https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/WebSockets/IWebSocket), [FWebSocketsModule](https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/WebSockets/FWebSocketsModule), [프로젝트의 전송 계약](../../docs/TRANSPORT.md).
