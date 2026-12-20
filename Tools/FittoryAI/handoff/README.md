# Fittory × Unreal 팀원 전달 안내

2026-10-10 · 대상 프로젝트 UE 5.7 · 동일 Windows PC의 Python + Unreal · 1인 플레이

**처음 받았다면 ZIP 최상단의 `FITTORY_START_HERE.md`부터 읽으세요.** 웹캠 단독 시험 → 플러그인 빌드 → 3회 미션 구역 시험 순서로 안내합니다. `Tools/FittoryAI/test_webcam.bat`으로 게임 없이 카메라·횟수를 먼저 확인할 수 있습니다. 이 문서는 상세 연결·확장용 안내입니다.

**현재 게임 시점:** 사용자 결정에 따라 캐릭터를 뒤에서 바라보는 기존 시점을 유지한다. 1인칭 전환이나 별도 시점 변경 연출은 구현하지 않는다. 운동하는 사용자 웹캠을 게임 UI에 표시하는 기능은 그대로 사용한다.

**현재 운동 범위:** 스쿼트와 제자리 런지의 반복 미션 두 가지에 집중한다. 자세 유지·좌우 기울이기·준비운동은 후속 범위이며 이번 데모의 완료 조건이 아니다. 두 운동의 인식·횟수·카메라 영상·음성·미션 완료를 Windows 게임 환경에서 확인한다.

제공 범위는 실제 Python 코드/모델, Unreal 소스 플러그인, 소스 기반 미션 구역/카메라 HUD다. **Unreal UHT/UBT 빌드·실제 레벨 배치·패키징·실제 웹캠 정확도는 이 Mac에서 검증하지 못했다.** 아래 절차로 팀 PC에서 마무리한다. 기존 캐릭터/스토리/레벨을 자동 편집한 완성 게임은 아니다.

**이후 모델 교체:** 이번 전달본으로 연결을 확인하고, 새 모델은 별도 `runs/<버전>/` 폴더에 `model.pt`와 `evaluation.json`을 함께 추가한다. `--checkpoint`로 실행할 모델을 바꿀 수 있어 같은 통신 규격이면 Unreal을 다시 만들 필요가 없다. 교체 전 검사·실행·이전 버전 복귀·Python 코드 업데이트가 필요한 경우는 `Tools/FittoryAI/docs/MODEL_UPDATES.md`에 정리했다.

## 자동 실행 변경 사항

이제 매번 BAT를 실행할 필요가 없다. 최초 설치·플러그인 빌드 후 Play로 시작하고 Stop으로 종료한다. 자동 실행 옵션은 `Tools/FittoryAI/unreal_runtime.json`의 `arguments` 배열에 넣는다. 아래 BAT 예시는 **수동 진단용**이며 사용 전에 `Config/DefaultGame.ini`의 `[/Script/JellyGymBridge.FittoryRuntimeSubsystem]`에서 `bAutoStart=False`로 설정한다.

## 1. 파일 전달과 설치

**새 촬영·평가 도구:** 설치 후 `collect_webcam.bat`으로 촬영·정답 검토, `reviewed_data.bat inventory --root data/collection`으로 자료 확인을 할 수 있다. 두 모델의 분류·잘못 센 횟수·누락 횟수 비교 방법은 `Tools/FittoryAI/docs/REVIEWED_WEBCAM_TRAINING.md`에 있다. 새 V2 재학습은 성능이 떨어져 이 전달본의 실행 모델로 채택하지 않았다(`docs/ACTION_V2_EXPERIMENT.md`).

전달 ZIP은 기존 게임 프로젝트 위에 놓는 **추가 코드 묶음**이다. 게임의 Content는 포함하지 않는다. 원본 작업 프로젝트에서 사용한다. 업로드됐던 ZIP은 uasset/umap 1,231개가 모두 Git LFS 참조 파일이어서 그 ZIP만으로 게임을 실행할 수 없다.

1. Unreal 에디터를 닫고 실제 에셋이 있는 프로젝트에 ZIP의 `Plugins/`, `Tools/`, `FITTORY_INTEGRATION.md`를 복사한다. 기존 JellyGymBridge 수정본이 있다면 먼저 변경점을 합친다.
2. Python 3.11 x64와 UE 5.7용 Visual Studio C++ 빌드 환경을 준비한다. Python과 Unreal을 **같은 PC**에서 실행한다. 서버는 127.0.0.1에 바인딩하므로 다른 PC의 IP만 입력해서 연결할 수 없다.
3. `Tools/FittoryAI/enable_plugin.bat`을 실행한다. `.uproject`의 다른 설정은 보존하고 플러그인만 활성화한다. Blueprint 전용 프로젝트에는 최소 C++ 빌드용 모듈과 Game/Editor Target을 추가한다. 원래 `.uproject`는 `.uproject.before_fittory`로 한 번 백업한다. 기존 C++ 모듈이 있다면 그대로 사용한다.
4. `.uproject` 우클릭 → Generate Visual Studio project files. 솔루션에서 **Development Editor / Win64**로 빌드하고 에디터를 연다. 최초 전체 빌드를 완료한 뒤 사용하며 Live Coding만으로 신규 UCLASS를 반영하지 않는다.
5. `Tools/FittoryAI/setup_windows.bat`을 실행한다. 이 폴더의 Windows 가상환경을 생성하고 의존성을 설치한 뒤 파일 해시와 모델 추론을 확인한다. Mac `.venv`는 복사하지 않는다. 최초 설치에는 네트워크가 필요하다.
6. **Play만 누른다.** GameInstance가 AI와 웹캠을 자동 실행하고 Stop 때 함께 종료한다. 운동 판정은 구역 명령을 기다린다. 이전 `Tools/vision/run.bat`/`runner_pose.py`/수집기는 동시에 실행하지 않는다. 상세 설정과 로그는 `Tools/FittoryAI/docs/UNREAL_AUTOSTART.md`를 참고한다.

모델 포함: `models/pose_landmarker_lite.task`, `runs/exercise_v1/model.pt`, `runs/exercise_v1/evaluation.json`. JSON은 가중치가 아니라 평가 정보이며 런타임이 가중치 해시도 검사하므로 함께 전달해야 한다. 원본 촬영 영상·개인 수집 자료·가상환경은 전달하지 않는다. 공개 데이터 혼합 모델은 현재 기록상 비상업 연구용이며 실제 웹캠 정확도는 미검증이다.

의존성은 `pyproject.toml`의 호환 범위로 설치한다. `requirements-tested.txt`는 Mac 환경 기록이며 Windows 고정 설치 목록이 아니다. Windows에서 모델 확인에 실패하면 설치 로그를 보고 버전을 조정해야 한다.

### 외부 사전 학습 모델로 실행

`run_unreal_stgcnpp.bat`은 **MMAction2 ST-GCN++의 NTU60 사전 학습 가중치를 가져와 현재 운동 데이터로 파인튜닝한 모델**을 실행한다. `run_unreal.bat`은 기존 CNN 비교용이다. 둘 중 하나만 켠다. 선택한 Python 모델만 달라지고 Unreal 주소·미션·JSON·카메라 HUD 사용법은 같다. 점프/숙이기까지 쓰려면 `run_unreal_stgcnpp.bat --runner-osc`로 실행한다.

추가 파일은 `runs/exercise_stgcnpp_v1/model.pt`, `evaluation.json`, `comparison.json`이다. `check_models.bat`으로 두 모델을 모두 확인한다. ST-GCN++는 추가 MMAction2/MMCV 설치 없이 PyTorch로 실행하며, 원본과 동일한 계산인지 실제 공개 가중치로 대조했다. 학습 방식·두 모델의 결과·관절 입력 제한은 [외부 모델 안내](docs/EXTERNAL_MODEL_FINETUNING.md)를 참고한다. 이 문서를 `handoff/README.md`에서 읽는 경우 [여기](../docs/EXTERNAL_MODEL_FINETUNING.md)를 사용한다.

기존 모델을 기본 실행으로 유지한 이유와 새 후보의 채택 여부는 `comparison.json`에 기록한다. 새 모델도 실제 웹캠 검증을 거쳐 선택해야 하며, 자동으로 배우거나 사람의 자세 정답을 만드는 기능은 없다.

### Windows 확인과 한국어 음성

`check_windows.bat`으로 두 모델과 MediaPipe의 실제 로드/빈 영상 추론을 확인한다. 결과는 `windows_check.json`에 저장한다. `check_windows.bat --camera --voice`는 카메라 0을 잠깐 열고(저장 없음) 한국어 음성 설치도 확인한다. `check_voice.bat`은 카메라 없이 시험 문장을 읽는다.

음성 포함 실행은 **`run_unreal_voice.bat`**이다(ST-GCN++ + TTS). 기존 모델에는 `run_unreal.bat --tts`를 사용한다. 한국어 SAPI 음성이 설치돼 있어야 하며, 음성이 없거나 실패해도 운동 판정·자막은 계속한다. 외부 API 키가 필요 없고 음성은 같은 PC의 Python 프로세스에서 출력한다. Unreal 쪽 음성은 중복 재생하지 않는다.

노션 기획과 현재 구현의 차이, 씬 2 카메라 세팅, 최초 연습/자동 점프/착지 연결, Windows 진단 한계는 [Windows·기획·TTS 안내](docs/WINDOWS_GAME_FLOW_TTS.md)에 정리했다(`handoff/README.md`에서 읽을 때는 [여기](../docs/WINDOWS_GAME_FLOW_TTS.md)). **현재 실행기는 시작 즉시 카메라를 열며, 운동 구역에 들어올 때 카메라 HUD를 만든다.** `--wait-scene`은 카메라를 끄는 옵션이 아니라 운동 횟수 판정을 대기하는 옵션이다.

## 2. 가장 빠른 레벨 연결: FittoryMissionZone

빌드 후 Place Actors 또는 C++ Classes에서 **FittoryMissionZone**을 찾아 레벨에 배치한다. 파일명을 검색할 때는 `AFittoryMissionZone`도 참고한다. Blueprint 하위 클래스를 만들어 배치해도 된다.

1. Trigger 박스를 운동 구역 입구 크기로 배치한다. 플레이어 Pawn의 충돌에 Generate Overlap Events가 켜져 있고 이 박스와 Overlap하도록 설정한다. 시작 위치가 박스 안이면 BeginOverlap이 발생하는지도 확인한다.
2. Details의 `Exercise=squat`, `TargetReps=3`으로 첫 시험을 한다. 런지는 `lunge`다.
3. `bShowCameraHUD=true`면 오른쪽에 카메라 미리보기·횟수·안내·진행률을 소스로 생성한다. Widget Blueprint 에셋은 필요 없다.
4. 간단한 문/장벽 Actor를 `GateActor`에 지정한다. 미션 완료 시 충돌을 끄고, `bHideGateOnComplete=true`이면 숨긴다. 처음부터 장벽 충돌이 켜져 있어야 한다. 문을 움직이는 연출은 GateActor 대신 `OnMissionCompleted`에서 처리한다.
5. Play → 일반 이동 → 구역 진입 → 웹캠 앞에서 준비 → 3회 인정 → 장벽 해제 → 다음 구간.

구역은 연결 준비 후 StartScene을 **한 번** 보내고, request_id가 일치한 성공 응답의 mission_id를 자기 미션으로 저장한다. 미션 완료는 최신 상태의 `MissionId + Stage + AcceptedRepetitions`로 확인하므로 연결 복구 후 완료 이벤트를 놓쳐도 처리 가능하다. 구역별 완료는 한 번만 발생하며, 다른 구역의 결과로 문을 열지 않는다. 이 완료 상태는 현재 레벨 실행 중에만 유지된다. 게임 저장/불러오기는 기존 게임 시스템에 따로 연결한다.

동시에 한 구역만 활성화된다. 완료된 구역은 다시 시작하지 않으며, 다음 구역은 새로운 mission_id와 0회로 시작한다. 두 트리거를 겹쳐 두지 않는다. 연결 실패/시작 응답 5초 초과/활성 미션의 통신 단절 15초 초과 시 실패 이벤트를 내고 기본 이동 잠금을 해제한다. 플레이어는 구역 밖으로 나갔다 들어오거나 `StartForPlayer`를 호출해 재시도할 수 있다. 완료된 미션을 매 Tick 새로 시작하지 않는다.

기본 이동 잠금은 **ACharacter의 CharacterMovement만** 멈춘다. 팀의 자동 전진이 Tick의 SetActorLocation/Timeline 등으로 구현됐다면 아래 이벤트로 그 이동을 직접 중지·재개해야 한다. 게임 전체를 Set Game Paused로 멈추면 통신/위젯 처리가 막힐 수 있으므로 운동 중에는 이동만 중지한다.

| 구역 이벤트 | 팀 게임에 연결할 기능 |
|---|---|
| OnMissionEntered | 자동 전진 중지, 기존 장애물 OSC 처리 비활성화 |
| OnMissionStarted | 서버가 미션 시작을 확인한 뒤 안내/연출 시작 |
| OnMissionCompleted | 문 열기, 다음 스테이지, 이동 재개, 성공 대사 |
| OnMissionFailed(Message) | 이동 재개, 재시도 버튼/안내; Message는 개발 로그용 |
| CancelMission 함수 | 메뉴의 미션 취소. 횟수 완료로 처리하지 않음 |

시범 영상이 먼저 필요하면 구역의 자동 흐름을 그대로 쓰지 말고 `FittoryReceiver`를 기존 BP_GameManager에 붙이는 아래 방식으로 시범 종료 후 StartScene을 호출한다. 모델은 시범 영상을 생성하지 않는다.

## 3. 기존 BP_SquatZone / BP_GameManager를 유지하는 연결

FittoryMissionZone 대신 매니저에 **FittoryReceiver** 컴포넌트 하나를 추가해도 된다. 두 방식으로 같은 미션을 동시에 시작하지 않는다.

- `ServerUrl=ws://127.0.0.1:8768`, `ProtocolName=fittory.exercise.v1`를 모두 설정한다. 수신 컴포넌트 자체의 기본값은 과거 8767/squat.v1이고, 새 MissionZone만 올바른 값을 자동 설정한다.
- BeginPlay에서 Connect. bConnected와 bFresh가 true가 된 뒤, 구역 진입/시범 종료에 StartScene("squat", 5, 0)를 호출한다.
- 반환된 request_id를 보관하고 LastRequestId가 같을 때 bLastRequestOK와 LastRequestMissionId를 확인한다. 전송 성공과 적용 성공은 다르다.
- 횟수는 `AcceptedRepetitions`를 대입한다. 매 Tick +1 하거나 기존 OSC 카운트와 합산하지 않는다.
- `OnExerciseResult`는 개별 동작의 자막·음성용이다. accepted / retry_depth / retry_tempo / wrong_exercise / retry_uncertain / tracking_interrupted로 분기한다.
- `OnFittoryEvent`의 repetition_accepted는 1회 성공 효과, mission_completed는 완료 효과다. 완료 상태는 MissionId로 중복 방지한다.
- `SendAction("pause")`는 운동 일시정지. `resume`/`recalibrate`는 준비를 다시 확인한다. `leave_scene`은 운동 구역을 떠나 일반 플레이 입력으로 돌아간다. `restart` 또는 새 StartScene은 횟수를 초기화한다.
- bFresh=false일 때 움직임 입력을 중지한다. 미션 완료 이벤트는 bInputEnabled로 다시 차단하지 않는다. 완료 순간 bInputEnabled=false가 정상이다.

기존 `WBP_Counter`, `WBP_Subtitle` 내부는 실제 에셋이 없어 자동 연결하지 않았다. 기존 `/jelly/squatup`에 의한 횟수 증가/미션 시작은 새 운동 구역에서는 끄고 위 수신 값으로 바꾼다.

## 4. 카메라를 게임 옆에 표시하는 방법

이 묶음의 방식은 **웹캠 → Python(관절 추출/운동 판정 + JPEG 축소) → WebSocket → Unreal CameraTexture → UMG Image**다. 같은 프레임에서 판정과 미리보기를 만들며, Unreal은 웹캠 장치를 다시 열지 않는다.

기본값: 최대 가로/세로 480픽셀, JPEG 품질 65, 초당 최대 10개 새 프레임. WebSocket 상태는 별도 주기로 최신 이미지를 반복 포함할 수 있다. 고화질 방송용이 아니라 옆에서 자세를 확인하는 미리보기다. JPEG 인코딩과 Unreal 디코딩 비용이 추가되며 실제 지연/FPS는 팀 PC에서 확인해야 한다. Python 종료 시 화면도 끊긴다. 영상을 파일에 자동 저장하지 않는다.

```
run_unreal.bat --preview-skeleton
run_unreal.bat --preview-fps 5
run_unreal.bat --no-preview-mirror
run_unreal.bat --camera 1
```

기본 카메라 영상은 거울처럼 좌우 반전하며 **모델 입력 좌표는 반전시키지 않는다**. --preview-skeleton은 전송 영상에 관절 선을 덧그린다.

자체 Widget에서 쓰려면 UMG Image에 Receiver.CameraTexture를 Set Brush From Texture로 지정한다. `bFresh && bPreviewValid`일 때만 이미지를 표시하고 나머지에는 연결 안내를 표시한다. 오래된 이미지가 실시간처럼 남아 있지 않도록 한다. 인물 인식이 끊겨도 카메라 자체가 살아 있으면 화면은 계속 보여주므로 구도를 고칠 수 있다.

카메라 영상 표시 자체는 Unreal에서 지원한다. [Epic의 UE 5.7 Live Video Capture 문서](https://dev.epicgames.com/documentation/en-us/unreal-engine/playing-live-video-captures-in-unreal-engine?application_version=5.7)는 Media Framework의 웹캠 HUD를 설명한다. 같은 장치를 Python과 Unreal이 함께 열 때의 충돌을 피하기 위해 이 통합본은 Python 프레임을 전달한다. Media Framework 직접 캡처를 사용한다면 Python이 쓰지 않는 두 번째 카메라 등을 사용하고 대상 PC의 캡처 지원을 확인한다. 문서상 Electra는 Live Video Capture를 지원하지 않는다.

여기서 ‘옆 화면’은 **같은 웹캠의 화면을 UI 오른쪽에 표시**한다는 의미다. 사람 옆쪽에서 촬영한 별도 측면 앵글이 필요하면 두 번째 카메라와 별도 표시 경로가 필요하며 이번 구현에는 포함하지 않았다.

## 5. 기존 점프·숙이기도 사용하려면

`run_with_runner_osc.bat`을 사용한다. 기존 runner_pose.py의 코 높이 기준 점프/숙이기 규칙을 공통 관절 입력에 옮겼다. OSC 주소는 127.0.0.1:7000, `/jelly/jump`, `/jelly/duck`, `/jelly/trackok`, `/jelly/tracklost`다. `/jelly/squat*` 신호는 보내지 않는다.

일반 플레이에서는 약 3초 준비 후 입력한다. 운동 미션이 시작되면 OSC 장애물 입력을 중단하고, 완료/leave_scene 이후 다시 3초 준비한다. 미션 도중 pause는 장애물 입력을 다시 켜지 않는다. 이 입력은 학습 기반 점프 판정이 아니라 게임 조작 규칙이다.

기존 OSC 수신 Blueprint가 tracklost를 ‘게임 전체 일시정지’로 처리한다면 해당 동작을 먼저 바꾼다. 미션 중에는 기존 OSC 처리 자체를 비활성화하고 새 Receiver로 안내한다. 기존 BP 처리를 확인하지 못했으므로 기본 실행에서는 OSC 옵션을 끄고, 운동 미션 연결을 먼저 확인하도록 했다. 갑작스러운 프로세스 강제 종료 시 OSC 종료 신호 전달은 보장되지 않는다.

## 6. JSON 파일이 연결의 전부인가?

모델은 `.pt`, 관절 모델은 `.task`로 Python에서 실행한다. Unreal이 모델 파일을 직접 로드할 필요는 없다. 연결은 JSON **파일을 계속 읽는 방식이 아니라**, JSON **문자열을 WebSocket으로 주고받는 방식**이다.

Unreal → Python 시작 명령의 예:

```json
{
  "protocol": "fittory.exercise.v1",
  "session_id": "현재 수신한 session_id",
  "mission_id": "현재 수신한 mission_id",
  "request_id": "명령마다 새 고유 ID",
  "action": "set_scene",
  "scene_id": "squat",
  "target_reps": 5
}
```

Python → Unreal 상태의 **일부 필드 예시**:

```json
{
  "protocol": "fittory.exercise.v1",
  "scene_id": "squat",
  "stage": "active",
  "phase": "ready",
  "accepted_repetitions": 2,
  "target_repetitions": 5,
  "progress": 0.4,
  "feedback": "준비 완료 · 스쿼트를 시작하세요."
}
```

위 상태 예시는 설명용 축약본이며 완전한 수신 패킷이 아니다. 실제 패킷에는 session_id, mission_id, sequence, 시간·신선도, 이벤트 목록, last_ack, 선택적 preview 등이 더 있다. 플러그인이 이를 처리하므로 Blueprint에서 JSON을 직접 파싱하지 않아도 된다. 미리보기의 preview.jpeg_base64는 JPEG 바이트를 문자열로 옮긴 값이다.

## 7. 팀 PC에서 확인할 항목

1. 모델 확인 배치 통과, UE 5.7 Development Editor 빌드 통과.
2. 게임 시작 후 운동 구역 밖에서 움직여도 운동 횟수가 늘지 않음.
3. 구역 진입 후 UI·웹캠 영상이 보이고 목표 횟수가 맞음.
4. 정상 반복, 얕은 반복, 추적 가림, 지정 운동과 다른 동작을 시험.
5. 목표 달성 시 문이 한 번만 열리고 다음 구역은 0회부터 시작.
6. Python 종료/재시작 때 이미지가 숨겨지고 보상이 추가되지 않음. 15초 단절 실패 뒤 재진입 가능.
7. 선택적 OSC 사용 시 미션 중 점프·숙이기가 동시에 실행되지 않음.
8. 실제 Windows 패키징 실행에서도 카메라 HUD와 문 해제 확인. Python은 별도 실행 프로세스다.

모델 자세 점수는 기본 게임 모드에서 참고용이다. 스쿼트/런지 종류 인식과 완료 구간으로 횟수를 인정한다. 낮은 자세 점수만 보고 Unreal에서 다시 실패 처리하면 정책이 달라진다. 무릎/허리의 구체적인 오류 진단은 현재 학습 대상이 아니다.

자동 검증 결과는 `verification.json`을 참고한다. 합성 관절·실제 로컬 WebSocket·JPEG 인코딩/복호화 시험이며 사람 인식 성능이나 Unreal 렌더링 검증을 대신하지 않는다.
