# 데스크탑 작업 환경 세팅 기록 (2026-11-10 ~ 11-11)

> 예전(Pro) 계정 Claude와 함께 데스크탑을 세팅한 기록이야. Max 계정 Claude는 이 파일을 읽고 `CLAUDE.md`, `HANDOFF.md`, `PROJECT_MAP.md` 에 필요한 내용을 반영해 줘.
> 사용자: 박권희. 한국어 반말, 한 번에 한 단계씩, 번호 매긴 자세한 설명 선호.

---

## 1. 컴퓨터 두 대

| | 노트북 (갤럭시북5) | **데스크탑 (메인, 2026-11 업그레이드)** |
|---|---|---|
| 용도 | 밖에서 작업. 앞으로는 Parsec으로 데스크탑에 원격 접속 예정 | 언리얼 작업 + 몸동작 인식 (웹캠은 데스크탑에만 있음) |
| CPU / GPU / RAM | Core Ultra 7 258V / 내장 Arc 140V / 32GB | i5-10400F / **RTX 5060 Ti 16GB** / 32GB |
| 프로젝트 경로 | `D:\UnrealProjects\Capstone1_Project` | **`C:\UnrealProjects\Capstone1_Project`** |
| 엔진 경로 | `D:\Epic Games\UE_5.8` | **`C:\Program Files\Epic Games\UE_5.8`** (5.8.4) |
| 드라이브 | C, D(SSD) | **C = SSD**(남은 공간 300GB대) / D = HDD(보관용). 그래서 전부 C에 설치함 |
| 웹캠 | 내장 카메라 | **ABKO APC900 FHD WEBCAM (USB, 본체 뒤쪽 포트)** |

- `CLAUDE.md` 의 "D에서만 작업, `C:\UnrealProjects\Capstone1_Project_C_backup` 은 열지 마" 규칙은 **노트북에만 해당**. 데스크탑은 C가 진짜 작업 폴더야.
- 두 컴퓨터를 같이 쓸 때는 **한쪽에서 push → 다른 쪽에서 pull** 을 꼭 지킬 것. 같은 파일을 양쪽에서 고치면 하나가 날아감.

## 2. 데스크탑에 설치한 것

| 프로그램 | 버전 / 위치 | 비고 |
|---|---|---|
| Windows 11 | 새로 설치 | 가게에서 부품 교체하며 설치 |
| NVIDIA 드라이버 | NVIDIA 앱으로 설치 | |
| Visual Studio Community **2026** (18.11.3) | `C:\Program Files\Microsoft Visual Studio\18\Community` | C++ 게임 개발 워크로드, MSVC 최신, Windows 11 SDK 10.0.26100, Visual Studio Tools for Unreal Engine |
| Unreal Engine **5.8.4** | `C:\Program Files\Epic Games\UE_5.8` | Epic Launcher로 설치 |
| Git for Windows 2.56.0 + Git LFS 3.8.1 | | `core.longpaths true` 설정함. user.name "박권희", user.email = GitHub 이메일 |
| Miniconda (conda 26.9.4) | **`C:\Miniconda3`** | `DefaultGame.ini` 의 `PythonExecutable=C:/Miniconda3/envs/jelly/python.exe` 때문에 이 경로 필수. 설치 시 "not writable" 오류 → 탐색기에서 `C:\Miniconda3` 폴더를 먼저 만들어 해결 |
| conda 환경 `jelly` | Python 3.11, `C:\Miniconda3\envs\jelly\python.exe` | `conda tos accept` 3개 채널(main, r, msys2) 먼저 해야 했음. 패키지: **mediapipe 1.2.2, opencv-python/opencv-contrib-python 5.0.0, python-osc 1.10.2** (노트북보다 새 버전이지만 runner_pose.py 정상 동작 확인) |
| Node.js v26.13.0 LTS (npx 11.20.0) | `C:\Program Files\nodejs` | Unreal MCP(mcp-remote)용 |
| Claude 데스크톱 앱 | | 처음엔 Pro 계정으로 로그인했음. 캡스톤은 **캡스톤 · Max** 계정으로 진행 |

## 3. 프로젝트 받기

```
cd /c/UnrealProjects
git clone -b ue58 https://github.com/kwony99/Capstone1_Project.git
cd Capstone1_Project
git lfs pull
```
- LFS 1570개, 1.25GB. clone 당시 최신 커밋 `e2dbce4 Oblique practice: bunny turns around…` (Max 계정 작업까지 포함).

## 4. ⚠️ 데스크탑에서는 `.uproject` 더블클릭으로 열면 안 됨

**증상**
- `.uproject` 더블클릭 → "Select Unreal Engine Version" 창 → OK를 누르면 `.uproject` 의 `"EngineAssociation": "5.8"` 이 `"{D9007CDD-4B84-7FA4-AAB2-13ABF51F898C}"` 같은 GUID로 바뀜. 커밋하면 노트북·팀원 PC에서 프로젝트가 안 열림.
- 나중에는 "Installation Not Found — locate one manually?" 창도 뜸.

**원인**
- `C:\ProgramData\Epic\UnrealEngineLauncher\LauncherInstalled.dat` 가 `"InstallationList": []` 로 **비어 있음**.
- 런처 재시작, 라이브러리 → 5.8.4 → **검증(Verify)**, 관리자 메모장으로 직접 써 넣기 → 모두 효과 없음 (런처가 다시 비워 버림).
- 레지스트리 `HKCU\Software\Epic Games\Unreal Engine\Builds` 에도 GUID 항목이 없음. 사용자가 레지스트리 수정은 위험하다고 해서 **중단함**.
- 런처의 "프로젝트 파일이 연결되지 않음 → 지금 수정" 은 눌렀음 (윈도우 파일 연결만 바뀜).

**해결 (현재 방식)**
- 바탕화면 바로가기 **"Fittory (UE 5.8)"** 로 연다. 항목 위치:
  ```
  "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" "C:\UnrealProjects\Capstone1_Project\Capstone1_Project.uproject"
  ```
- 실수로 `.uproject` 를 더블클릭해서 버전 선택 창이나 "Installation Not Found" 창이 뜨면 **Cancel / No**.
- 혹시 `.uproject` 가 바뀌었으면 `git restore Capstone1_Project.uproject`.
- 처음 열 때 JellyGymBridge 모듈 rebuild → Yes, 셰이더 컴파일 정상 완료.

**`.vsconfig`**
- 에디터를 열 때마다 `.vsconfig` 가 수정됨으로 잡힘. **커밋하지 말고 `git restore .vsconfig`**.

## 5. 웹캠 문제와 `runner_pose.py` 수정 (커밋 `06ec052`, ue58에 push 완료)

**증상과 진단 순서**
1. "웹캠을 열 수 없습니다" → 카메라 앱도 `CameraReservedByAnotherApp`. 설정 → 카메라 미리 보기도 실패. **USB를 본체 뒤쪽 다른 포트로 옮겨서** 해결. 카메라 개인정보 설정(데스크톱 앱 허용 등)은 이미 켜져 있었음.
2. 인식은 잘 되는데 **몇 초 움직이면 runner_pose.py가 조용히 종료**. 원인: `cap.read()` 가 한 번만 실패해도 `break` 하는 코드.
3. 테스트 스크립트(`C:\UnrealProjects\cam_test.py`, 프로젝트 밖)로 1분 측정:
   - DirectShow: **214프레임 (약 3.5fps)**, 실패 0
   - MSMF: **945프레임 (약 16fps)**, 실패 0
4. runner_pose.py를 MSMF로 바꿔 보니 **열리긴 하는데 프레임을 하나도 못 받음** (원인 미확인 — `cap.set` 은 원래 코드에 없음).
5. DirectShow + **MJPG** + 640x480 → 빨라졌지만 **화면 위쪽이 노이즈로 깨짐** (`SQUAT FAIL`, `TRACK LOST` 연발).
6. DirectShow + **640x480 (MJPG 없음)** + 재시도 → **프롬프트·언리얼 Play 모두 안정적으로 동작** ✅

**최종 코드 (runner_pose.py)**
```python
cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
if not cap.isOpened():
    print('웹캠을 열 수 없습니다')
    raise SystemExit
```
```python
        ok, frame = cap.read()
        if not ok:
            fail_count = globals().get('fail_count', 0) + 1
            globals()['fail_count'] = fail_count
            if fail_count > 60:
                print('웹캠 화면을 계속 못 받아서 종료합니다')
                break
            cv2.waitKey(30)
            continue
        globals()['fail_count'] = 0
```
- `cv2.VideoCapture(0, cv2.CAP_DSHOW)` 형태를 유지한 이유: `Tools/vision/jellygym/managed_runtime.py` (언리얼 Play 시 어댑터)가 이 호출을 가로채서 카메라를 고르기 때문. (어댑터는 MSMF를 먼저 시도함 — 언리얼 Play에서도 정상 동작 확인됨)
- 노트북 내장 카메라에서도 이 코드로 문제없을 것으로 예상 (640x480 요청 + 재시도는 안전한 변경).
- `Tools/vision/requirements-jelly.txt` (데스크탑 jelly 환경 `pip freeze`) 도 같이 커밋함.
- 좌우반전은 코드에서 `cv2.flip(frame, 1)` 로 하므로 **웹캠 설정에서 반전을 켜면 안 됨** (스트레치 좌우가 뒤집힘).
- 🆕 (2026-11-22 밤) 위 코드는 바뀜: 웹캠은 `Tools/vision/jellygym/camera.py` 가 따로 스레드에서 읽고, 화면이 1.5초 동안 안 오면 닫았다가 다시 엶 (Media Foundation ↔ DirectShow, Media Foundation은 GPU 변환 끔). 위 2번 "몇 초 움직이면 조용히 종료" 도 같은 웹캠 화면 끊김으로 보임 → HANDOFF.md 3장 "웹캠 끊김"

## 6. Unreal MCP (데스크탑)

- 언리얼 **Edit → Editor Preferences → (왼쪽 목록) General → Model Context Protocol**: Server Url Path `/mcp`, Port `8000`, **Auto Start Server 체크**, Enable Tool Search 체크. (검색 칸에 "Model Context Protocol"을 치면 결과가 안 나옴 — 왼쪽 목록에서 클릭해야 함)
- Output Log: `Starting MCP server on port 8000`, `20 toolsets discoverable via list_toolsets` 확인.
- `%APPDATA%\Claude\claude_desktop_config.json` 맨 위에 추가 (기존 `"preferences"` 는 그대로):
  ```json
  "mcpServers": {
    "unreal-mcp": {
      "command": "cmd",
      "args": ["/c", "npx", "-y", "mcp-remote", "http://127.0.0.1:8000/mcp"]
    }
  },
  ```
- Claude 설정 → 개발자에서 **unreal-mcp "실행 중"** 확인. 언리얼을 먼저 켜고 Claude 앱을 나중에 켤 것.

## 7. 그 외 이번에 있었던 일 (노트북에서)

- 팀원(맵 담당, 언리얼 초보)의 5.7 마지막 작업(`fittory-merge`)을 `ue58` 에 **충돌 없이 합침** (2026-11-08). L_Art 수정, Boolean 메시 2개, `Content/_Jelly/Props/` 에 새 소품 다수(Wall_Pipe…, Wall_Vent, gear, rabbit, Storage_Shelf… 등), `wall_panels` 텍스처 2개 수정.
- L_Art를 열면 **"Multiple directional lights are competing…"** 경고 → 팀원에게 조명 정리 부탁함 (급하지 않음).
- **L_Art는 L_JellyRoom의 서브레벨이 아님.** 팀원이 L_Art에 만들면 박권희가 L_JellyRoom으로 복사해 오는 방식.
- 팀원 가이드 문서는 예전(Pro) 계정 소유: https://claude.ai/artifact/GGGnkwotzB5upUQk86SoQr ("⭐ 5.8 가이드" 탭). 그 안의 "L_JellyRoom 열고 Levels 창에서 L_Art 선택" 설명은 틀렸을 수 있음 — 팀원이 L_Art를 어떻게 여는지 확인 후 수정 필요.

## 8. 다음 할 일

1. 이 내용을 `CLAUDE.md` / `HANDOFF.md` / `PROJECT_MAP.md` 에 반영 (특히 컴퓨터별 경로, 바로가기로 열기, `.vsconfig` restore, 웹캠 설정) → 커밋.
2. **Parsec** 설치 → 노트북에서 데스크탑 원격 접속 테스트.
3. 본 작업: **언리얼 UI(WBP_ExercisePanel "내 자세" 칸, 지금은 "카메라 준비 중")에 카메라 화면 넣기.** 파이썬이 웹캠을 쓰고 있으므로 언리얼이 웹캠을 직접 열 수 없음 → 파이썬이 영상을 언리얼로 보내는 방식. JellyGymBridge의 `FittoryCameraWidget` 재활용 검토.
4. 기존 남은 일(HANDOFF 8장): 팔 돌리기 인식(`/jelly/armcircle`), BP_Obstacle GameOver 규칙 정리(C안), 코스 끝 처리 팀원과 결정 등.
