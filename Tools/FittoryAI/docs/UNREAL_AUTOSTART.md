# Unreal Play 자동 실행

> 2026-10-16: 프로젝트 루트 `AUTO_RECOGNITION_20261016.txt`가 최신 안내입니다.
> 자동 실행에서 로컬 카메라 화면과 JPEG 전송을 끄고, 전역 bAllowCameraHUD=False로
> 기존 레벨의 카메라 HUD도 차단합니다. 아래의 영상 관련 설명은 과거 동작입니다.

플러그인을 빌드하고 Python 환경을 한 번 설치하면 **Play / 게임 실행만으로 AI와 웹캠이 시작**됩니다. `run_unreal.bat`을 먼저 켜 둘 필요가 없습니다. 이 기능은 데스크톱의 단일 로컬 플레이어용입니다.

## 설치와 실행

1. 전달본의 `Plugins/JellyGymBridge`와 `Tools/FittoryAI`를 기존 UE 5.7 프로젝트에 반영합니다.
2. Windows에서는 `Tools/FittoryAI/setup_windows.bat`으로 Python 환경을 **최초 한 번** 설치합니다. 자동 실행 중 pip 설치나 모델 다운로드는 하지 않습니다.
3. 에디터를 닫고 Development Editor / Win64를 전체 빌드합니다. 신규 `UFittoryRuntimeSubsystem`을 반영해야 합니다.
4. 다른 웹캠 프로그램과 수동 AI 실행기를 종료하고 Play를 누릅니다. 에디터만 열어 둔 동안에는 카메라가 켜지지 않습니다.
5. 기존 `FittoryMissionZone`에 들어가면 준비 안내 후 웹캠 HUD와 운동 미션이 시작됩니다. 초기 모델 로딩은 기본 최대 90초 기다립니다.
6. Stop하면 정상 종료와 카메라 해제를 요청합니다. 보통 즉시 끝나며, 장치가 막힌 경우 자체 종료 제한은 약 5초, 엔진의 보조 종료 제한은 7초입니다. 다시 Play하면 이전 프로세스 정리를 기다린 뒤 시작합니다.

`UGameInstanceSubsystem`이 실행을 소유하므로 레벨 전환이나 여러 미션 구역 때문에 AI를 다시 실행하지 않습니다. 엔진이 비정상 종료돼도 Python이 부모 PID 종료를 감지합니다. 다른 프로세스를 이름이나 포트로 찾아 강제 종료하지 않습니다. 같은 포트의 관리 프로세스는 OS 파일 잠금으로 직렬화하며, 다른 Play 세션이 계속 실행 중이면 10초 뒤 오류가 납니다. 수동 서버가 이미 같은 포트를 쓰면 자동 실행은 오류를 보고하므로 아래 수동 모드를 사용합니다.

## 옵션 변경

`Tools/FittoryAI/unreal_runtime.json`의 arguments에 기존 실행 옵션을 넣습니다. 예를 들어:

```json
{
  "arguments": ["--camera", "1", "--tts"]
}
```

기본은 카메라 0, `runs/exercise_v1/model.pt`, 음성·OSC 끄기입니다. ST-GCN++를 쓰려면 `"--checkpoint", "runs/exercise_stgcnpp_v1/model.pt"`, 기존 장애물 입력을 쓰려면 `"--runner-osc"`를 추가합니다. OSC는 기존 Blueprint의 미션 중 입력 중복을 먼저 확인합니다. 변경 후 Play를 다시 시작합니다. 통신 포트는 기존 MissionZone과 같은 8768로 고정하며 자동 실행은 headless / wait-scene / stream-preview를 항상 사용합니다.

`Config/DefaultGame.ini`에서 관리 동작을 변경할 수 있습니다. 아래 설정은 기본값과 같습니다.

```ini
[/Script/JellyGymBridge.FittoryRuntimeSubsystem]
bAutoStart=True
RuntimeDirectory=Tools/FittoryAI
StartupTimeoutSeconds=90.0
```

`PythonExecutable`을 추가하면 사용할 파이썬 실행 파일 경로를 지정할 수 있습니다. 비어 있으면 런타임 폴더 안의 `.venv/Scripts/python.exe`(Windows), `.venv/bin/python`(macOS)를 사용합니다. 상대 경로는 Unreal ProjectDir 기준입니다. macOS에서는 모델 의존성이 설치된 호환 Python 환경과 카메라 권한이 별도로 필요합니다.

## 디버깅과 오류

- Blueprint에서 **Get Game Instance Subsystem → FittoryRuntimeSubsystem**으로 `State` (`starting`, `ready`, `error`, `stopped`, `disabled`), `LastError`, `LogPath`를 읽습니다. `ready`는 모델·웹캠으로 첫 결과를 처리했다는 뜻이고, 사람의 준비 자세 판정은 기존 Receiver 값으로 확인합니다.
- 메인 메뉴나 일반 이동을 로딩 동안 막으려면 기존 게임 흐름에서 `State == ready`를 조건으로 사용합니다. 이 전달본은 기존 게임 Blueprint 전체를 변경하지 않으며 운동 구역 시작만 준비 상태를 기다립니다.
- Python 로그: **`Saved/Fittory/Runtime/<실행 ID>/runtime.log`**, 상태: 같은 폴더의 `status.json`. Unreal Output Log에도 시작·준비·오류가 표시됩니다. 로그에는 영상이 저장되지 않습니다.
- 준비 실패나 실행 중 프로세스 종료는 미션 실패로 전달하고 이동 잠금을 해제합니다. 오류를 해결하고 구역에 재진입하면 AI를 다시 시작합니다. Blueprint의 `StartRuntime` / `StopRuntime`으로도 제어할 수 있습니다.
- 수신 컴포넌트는 Connect 이후 2초 간격으로 재연결합니다. Disconnect는 자동 재연결도 멈춥니다. 재연결 시 오래된 이벤트를 재실행하지 않는 기존 규칙을 유지합니다.
- 파이썬 중단점 디버깅은 별도 Python 디버거 연결이 필요합니다. 초기 디버깅 정지가 길면 StartupTimeoutSeconds를 늘립니다. 카메라 결과 중단에 대한 기존 15초 미션 통신 제한은 유지됩니다.

Python을 직접 실행해 디버깅하려면 `DefaultGame.ini`에서 `bAutoStart=False`로 설정한 뒤 `run_unreal.bat` 또는 Python 디버거로 서버를 시작합니다. 이때 Unreal은 수동 서버의 종료를 소유하지 않습니다.

## 패키징

일반 Unreal 패키징이 Python 환경까지 자동으로 포함하지는 않습니다. 배포 담당자는 `Tools/FittoryAI`를 **패키징된 게임의 ProjectDir 아래**에 별도 일반 파일로 배치하고 해당 PC용 Python 환경을 설치해야 합니다. 흔한 Windows 구조는 `<배포 폴더>/<프로젝트 이름>/Tools/FittoryAI`이며 실제 경로는 Output Log의 오류 경로로 확인합니다. `.pak` 안에만 넣으면 Python이 읽을 수 없습니다. 다른 폴더를 쓰는 설치 프로그램이라면 RuntimeDirectory/PythonExecutable을 지정합니다. 개발 PC의 가상환경은 경로와 OS 의존성 때문에 그대로 복사하지 않습니다.

최종 사용자에게는 설치 프로그램에서 이 준비를 마치고 게임 바로가기만 제공할 수 있습니다. 이 변경에는 독립 설치 프로그램이나 Python 단일 EXE 생성은 포함하지 않습니다. 설치 완료 후 매번 BAT를 실행하는 절차는 없습니다.

## 검증 범위

자동 테스트는 실제 하위 프로세스로 준비 신호, 정상 종료, 반복 실행, 동시 실행 대기, 부모 종료, 막힌 작업 강제 종료, 오류 로그를 확인합니다. 모델/카메라 처리 후 준비 신호와 자원 해제도 모의 장치로 검사합니다. 기존 실제 로컬 WebSocket·미션·JPEG 시험을 함께 실행합니다.

이 작업 환경에는 Unreal Engine이 없어 **UE 5.7 UHT/UBT 빌드, Windows 프로세스 API, 실제 웹캠, 패키징 실행은 검증하지 못했습니다**. 팀 Windows PC에서 전체 빌드 → BAT 없이 Play → 카메라 HUD → Stop 후 카메라 해제 → 빠른 Play 재시작 → 카메라 없는 오류 → 패키징 실행을 확인해야 합니다. 현재 제공된 Content는 Git LFS 포인터여서 실제 레벨 배치 시험에는 원본 에셋도 필요합니다.
