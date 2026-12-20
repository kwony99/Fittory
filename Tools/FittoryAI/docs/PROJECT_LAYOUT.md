# Fittory · 폴더와 코드 안내

실제 프로젝트 폴더는 **fittory_ai**다. 상위의 `Fittory.code-workspace`를 열면 이 폴더만 작업 공간에 나타난다. 예전 **jellygym_ai는 같은 폴더를 가리키는 호환용 심볼릭 링크**이며 복제본이 아니다. 기존 가상환경·명령의 절대 경로를 유지하려고 남겼다.

## 폴더 지도

```text
fittory_ai/
  start_evaluation.py       ← 운동 평가 실행
  start_collection.py       ← 새 동작 수집 실행
  configs/                  ← 스쿼트·제자리 런지 등 운동 설정
  data/
    collection/             ← 새로 직접 수집한 클립
    squat_clips/, clips/    ← 이전 촬영 자료 (보존)
    evaluation_sessions/    ← 평가 로그를 명시적으로 저장할 때 사용할 경로
  data_external/            ← 공개 데이터셋 원본·가공 자료
  models/                   ← 사전 학습 MediaPipe 관절 추출 모델
  runs/                     ← 학습 결과와 가중치
    exercise_v1/model.pt    ← 현재 스쿼트·런지 게임 모델
  docs/                     ← 현재 실행·수집·연동 문서
    archive/                ← 이전 README와 프로젝트 현황 기록
  unreal/JellyGymBridge/    ← Unreal 수신 플러그인 소스
  jellygym/                 ← Python 내부 구현 (기존 패키지 이름 유지)
  launchers/                ← 공통 가상환경·프로세스 실행 코드
  tests/                    ← 자동 검증
  archive/verification_*/  ← 날짜별 이전 검증 이미지·보고서
```

`data/evaluation_sessions`는 기본적으로 만들거나 저장하지 않는다. 필요할 때 `python3 start_evaluation.py --record data/evaluation_sessions --save-poses`로 기록한다. 이것은 모델 판정/관절 로그이며 사람이 검토한 학습 정답이 아니다. 수집기와 형식도 다르다.

## 개발 코드 찾기

| 영역 | 주요 코드 (`jellygym/` 내부) |
|---|---|
| 평가 루프/화면 | `exercise_runtime.py`, `exercise_ui.py` |
| 인정 횟수/안내 이벤트 | `exercise_session.py` |
| 깊이·복귀·반복 구간 | `squat_segmenter.py` — 제자리 런지에도 사용 |
| 운동 종류/자세 CNN | `exercise_model.py` |
| 수집 서버/화면 | `collector_ui.py`, `collect.html` |
| 카메라·관절·영상 저장 | `capture.py`, `camera.py`, `pose.py`, `video_writer.py` |
| 사람의 정답 검토 | `labeling.py`, `label.html`, `storage.py` |
| Unreal 통신 | `fittory_transport.py`, 프로젝트의 `unreal/` |

## 이전 이름과 실행 파일

`jellygym` Python 패키지, `jellygym-ai` 배포 이름, `JellyGymBridge` Unreal 모듈, 통신 프로토콜은 호환성을 위해 유지한다. 사용자 화면과 프로젝트 폴더 이름은 Fittory로 통일한다. 기존 원본 메타데이터·학습 가중치는 이름 변경 목적으로 다시 쓰지 않는다.

이전 실행 파일은 VS Code 탐색기에서 기본적으로 숨기고 기존 경로는 유지했다. `.vscode/settings.json`의 files.exclude를 바꾸면 다시 보인다.

| 이전 파일 | 의미 |
|---|---|
| `start_game.py` | 현재 평가 실행의 이전 이름. 계속 동작 |
| `start_capture.py` | 이전 저장 경로 `data/`로 수집. 기존 자료 확인용 |
| `start_fittory.py` | 이전 스쿼트 장면 실험, 포트 8767 |
| `start_quality_camera.py` | 이전 스쿼트 품질 실험 |
| `start_quality.py` | 저장된 데이터로 품질 예측 확인 |

`.vscode/launch.json`의 F5 메뉴는 **01 동작 평가 / 02 동작 수집**이다. 날짜별 검증 폴더는 `archive/`로 이동했다. 이전 README 전문은 `docs/archive/README_HISTORY.md`에 보존했다. 그 문서는 과거 상태를 포함하므로 현재 실행 방법은 루트 README를 따른다.
