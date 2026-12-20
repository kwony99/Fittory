# 팀원 첫 실행 안내

> 2026-10-16 변경: 이제 게임 Play/실행이 AI를 자동으로 켜며 카메라 영상은 표시·전송하지 않습니다.
> 아래 과거 안내의 카메라 HUD 설정보다 프로젝트 루트의 `AUTO_RECOGNITION_20261016.txt`를 우선합니다.
> 기존 Python 설치가 있다면 다시 설치할 필요 없이 플러그인을 전체 빌드하고 시험합니다.
> 수동 runner_pose.py 또는 run_unreal.bat를 함께 실행하지 않습니다.

**먼저 이 문서 순서대로 한 구역만 시험해 주세요.** 이번 전달본의 목표는 스쿼트·제자리 런지 모델과 기존 게임의 연결 확인입니다. 모델은 나중에 교체할 수 있습니다. 실제 Windows·Unreal 빌드와 장치 작동은 팀 PC에서 처음 확인해야 합니다.

## 1. 기존 프로젝트에 넣기

실제 게임 에셋이 있는 UE 5.7 프로젝트를 사용합니다. 에디터를 닫고 ZIP의 `Plugins`, `Tools`를 **`.uproject` 파일과 같은 위치**에 복사합니다. 이미 수정한 같은 이름의 플러그인이 있다면 변경점을 먼저 합칩니다. ZIP 안에 게임 Content는 없습니다.

```text
내 게임 프로젝트/
  게임이름.uproject
  Content/
  Plugins/JellyGymBridge/
  Tools/FittoryAI/
```

Python 3.11 x64와 UE 5.7용 Visual Studio C++ 빌드 환경이 필요합니다. Python과 Unreal은 같은 PC에서 실행합니다.

## 2. Unreal을 켜기 전에 웹캠만 시험

아래 파일은 모두 `Tools/FittoryAI` 안에 있습니다.

1. `setup_windows.bat` 실행 → 설치와 두 모델의 시험 추론이 끝나고 **Setup completed**가 표시되는지 확인합니다. 오류가 있으면 다음 단계로 넘어가지 않습니다.
2. 기존 `runner_pose.py`, 수집기, 다른 카메라 프로그램을 종료합니다.
3. **`test_webcam.bat` 더블 클릭** → 카메라 화면이 보이는지 확인합니다. 전신이 보이게 약 1초 서서 준비한 뒤 스쿼트 3회 인식과 횟수 표시를 확인합니다.
4. 런지는 명령 프롬프트에서 `test_webcam.bat --exercise lunge`로 시험합니다. 앞뒤 발을 고정하고 내려갔다 올라옵니다. 시험을 마친 프로그램은 종료합니다.

카메라 번호가 다르면 `test_webcam.bat --camera 1`처럼 지정합니다. 인식이 안 되면 준비 자세·전신 가시성을 먼저 확인하고, 화면의 안내와 동작 조건을 알려 주세요. 실제 인식 정확도가 검증된 상태는 아니므로 이 단계의 결과가 필요합니다.

## 3. 플러그인 빌드와 첫 미션 배치

1. `enable_plugin.bat` 실행 → 기존 `.uproject` 설정을 보존하며 플러그인을 활성화합니다. Blueprint 전용이면 최소 C++ 빌드 모듈도 추가합니다.
2. `.uproject` 우클릭 → **Generate Visual Studio project files** → 솔루션에서 **Development Editor / Win64** 빌드 → Unreal 에디터를 엽니다. 최초 연결은 전체 빌드로 확인합니다.
3. Place Actors 또는 C++ Classes에서 **FittoryMissionZone**을 찾아 시험 레벨에 배치합니다. 필요하면 Blueprint 하위 클래스를 만들어 배치합니다.
4. Details에서 `Exercise=squat`, `TargetReps=3`, `Show Camera HUD=true`로 설정합니다.
5. 플레이어 시작점은 Trigger **밖**에 두고, Pawn과 Trigger의 Overlap이 발생하도록 설정합니다.
6. 통로를 막는 간단한 장벽 Actor를 `GateActor`로 지정합니다. 완료 시 이 Actor의 충돌이 꺼지고 기본 설정에서는 숨겨집니다. 기존 문 애니메이션 연결은 이 시험이 끝난 뒤 진행합니다.

기존 자동 전진이 CharacterMovement가 아닌 Tick/Timeline/SetActorLocation으로 움직인다면 **OnMissionEntered에서 전진 중지, OnMissionCompleted/OnMissionFailed에서 재개**를 직접 연결해야 합니다. 게임 전체 Pause는 사용하지 않습니다. 기존 OSC 운동 횟수 누적도 이 구역에서는 끕니다.

## 4. 연결 시험

**에디터에서 Play만 누릅니다.** AI·웹캠은 자동으로 시작되고 Stop하면 함께 종료됩니다. 별도 BAT 실행은 필요 없습니다. 최초 Python 설치와 플러그인 전체 빌드는 앞 단계에서 완료해야 합니다. 별도 Python 창 없이 카메라를 켜고 미션 명령을 기다립니다. 모델 로딩 중에는 준비 안내가 표시됩니다. 설정·로그·패키징은 `Tools/FittoryAI/docs/UNREAL_AUTOSTART.md`를 참고하세요.

**기대 순서:** 일반 이동 → 구역 진입 → 오른쪽에 카메라 화면·목표 3회 표시 → 전신 준비 → 3회 인정 → 장벽 해제.

스쿼트 연결이 확인되면 다른 위치에 구역을 하나 더 두고 `Exercise=lunge`로 설정합니다. 두 Trigger를 겹치지 않게 두고 다음 미션이 0회부터 시작하는지 확인합니다.

음성은 기본 시험 후 `Tools/FittoryAI/unreal_runtime.json`에 `{"arguments": ["--tts"]}`를 설정하고 Play를 다시 시작해 켭니다. `check_voice.bat`으로 별도 확인할 수 있습니다. 한국어 음성 미설치로 소리가 나지 않더라도 횟수와 자막은 동작해야 합니다. 외부 모델은 자동 실행 설정의 `--checkpoint` 옵션으로 선택합니다. BAT로 수동 시험할 때는 `DefaultGame.ini`의 `bAutoStart=False`를 설정합니다. 자동·수동 실행을 동시에 사용하지 않습니다.

## 5. 막히면 무엇을 확인하나

| 증상 | 먼저 확인할 것 |
|---|---|
| 설치 실패 | Python 3.11 x64 설치, 설치 창의 최초 오류 |
| FittoryMissionZone을 못 찾음 | 플러그인 활성화와 Development Editor 빌드 성공 여부 |
| 구역에 들어가도 화면이 안 뜸 | Pawn Overlap, 구역 밖에서 진입했는지, Show Camera HUD 설정 |
| 화면은 뜨지만 연결 준비에서 멈춤 | `Saved/Fittory/Runtime/<실행 ID>/runtime.log`, 최초 설치 여부, 기존 카메라/8768 포트 사용 프로그램 종료 |
| 카메라 화면은 나오는데 횟수가 안 늘어남 | 미션 시작 여부, 전신·발목 가시성, 준비 자세, 실제 운동 종류, Python 단독 시험 결과 |
| 미션 중 캐릭터가 계속 전진 | 기존 Tick/Timeline 전진을 구역 이벤트에서 중지했는지 |
| 횟수가 두 번씩 늘어남 | 기존 OSC 누적을 끄고 Receiver의 AcceptedRepetitions 값을 대입하는지 |
| 소리만 안 남 | `check_voice.bat` 결과와 설치된 한국어 음성 |

문제 공유 시 **어느 단계인지, 자동 실행 설정(unreal_runtime.json) 또는 수동 BAT/옵션, runtime.log의 오류 내용, Unreal 빌드 또는 Output Log의 첫 오류**를 함께 전달해 주세요. 진단은 설치 후 `check_windows.bat`으로 실행하며 결과는 같은 폴더의 `windows_check.json`에 저장됩니다. 이 진단 통과만으로 실제 게임 작동이 검증되는 것은 아닙니다.

상세한 기존 Blueprint 연결은 ZIP의 `FITTORY_INTEGRATION.md`, 모델 교체·복귀는 `Tools/FittoryAI/docs/MODEL_UPDATES.md`를 참고합니다.
