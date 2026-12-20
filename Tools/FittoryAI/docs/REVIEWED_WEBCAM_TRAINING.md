# 웹캠 검토 자료 → 재학습 → 횟수 평가

2026-10-10. 스쿼트·제자리 런지에 필요한 수집 이후 경로를 연결했다. **촬영하거나 게임을 실행하는 것만으로 학습하지 않는다.** 모델이 낸 답을 정답으로 저장하지 않는다. 현재 보관 자료에는 사람이 검토한 스쿼트·런지 반복이 없어 실제 웹캠 자료를 추가한 재학습은 아직 실행할 수 없다.

## 팀원 Windows에서 할 일

1. 전달본 `Tools/FittoryAI/setup_windows.bat`으로 설치한다. 게임 판정 프로그램을 종료한 뒤 `collect_webcam.bat`으로 촬영 화면을 연다.
2. 스쿼트와 제자리 런지를 각각 촬영한다. 앞발을 바꿀 때는 별도 클립으로 저장한다. 처음과 끝에 준비 자세를 충분히 포함하고, 영상 확인이 필요하면 원본 영상 저장을 선택한다.
3. [수집 안내](COLLECTING_DATA.md)에 따라 반복별 **실제 운동**, 자세 정답 또는 판단 보류, 검토자, 판정 기준을 입력하고 주석을 저장한다. 같은 사람은 모든 날짜·운동에서 같은 ID를 사용한다.
4. 아래 명령으로 자료 상태와 모델을 평가한다. 새 학습은 공개 원본 데이터가 있는 개발 폴더에서 진행한다. 팀원 ZIP에는 개인 촬영물과 공개 원본 학습 데이터가 없다.

```bat
reviewed_data.bat inventory --root data/collection
reviewed_data.bat evaluate --root data/collection --checkpoint runs/exercise_v1/model.pt --output reports/webcam_cnn_01.json
reviewed_data.bat evaluate --root data/collection --checkpoint runs/exercise_stgcnpp_v1/model.pt --output reports/webcam_stgcnpp_01.json
```

Windows용 실행 코드를 제공했지만 실제 Windows 장치에서 촬영·재생을 검증한 것은 아니다. Mac 개발 폴더에서는 `reviewed_data.bat` 대신 `python3 start_reviewed_data.py`를 사용한다. 이 평가 명령은 저장 관절을 재생하며 카메라를 열지 않는다.

## 학습 자료 만들기

`configs/webcam_person_splits.example.json`을 새 파일로 복사한 뒤 실제 참가자 ID를 train/val/test에 지정한다. 예시의 p01/p02/p03은 안내용이다. 이름만 바꾸어 동일인을 다른 집합에 넣으면 안 된다. 공개 데이터의 기존 사람 분할은 그대로 유지한다.

```bash
python3 start_reviewed_data.py inventory --root data/collection
python3 start_reviewed_data.py prepare --root data/collection --splits configs/webcam_person_splits.json --output data_external/exercise_webcam_v1
```

출력은 `sequences.npz`와 `manifest.json`이다. 기본 공개 데이터 1,517개에 검토한 웹캠 반복을 합친다. `manifest.json`에 원본·주석·입력 파일의 SHA256, 사람 분할, 촬영 조건, 검토자·기준, 제외 이유를 기록한다.

- 촬영 과제 이름 대신 `annotations.repetitions[].exercise`를 사용한다.
- 자세 **판단 보류**는 운동 종류 학습에만 사용한다. 품질 -1은 자세 손실·지표에서 제외한다. ‘학습 제외’, 미완료 촬영, synthetic 표시 자료는 사용하지 않는다.
- 실제 추론과 같은 시간 보간·몸통 정규화·48시점/8관절 변환을 사용한다. 1~13초 반복, 가시성·프레임 간격 검사를 통과해야 한다.
- 분할되지 않은 참가자, 중복 ID·중복 정규화 반복, 사람 분할 충돌, NPZ/manifest 해시 불일치를 차단한다. 촬영자가 잘못 기록한 신원까지 자동 검출하는 것은 아니다.
- 기존 출력 폴더나 모델을 덮어쓰지 않는다. 라벨을 수정한 뒤에는 새 출력 이름으로 변환한다.

프로젝트 가상환경에서 실제 재학습한다. Mac에서 실행 아키텍처가 맞지 않으면 `python` 대신 `/usr/bin/arch -arm64 .venv/bin/python`을 사용한다.

```bash
python -m jellygym.exercise_model train --data data_external/exercise_webcam_v1 --output runs/exercise_webcam_cnn_v1
python -m jellygym.exercise_transfer --data data_external/exercise_webcam_v1 --output runs/exercise_webcam_stgcnpp_v1 --device auto
```

두 번째 명령은 기존 외부 백본에서 새 운동 헤드와 마지막 두 블록을 학습한다. 새 출력의 `model.pt`와 `evaluation.json`을 함께 보관하고 기존 모델과 비교한다. 기본 실행 파일은 자동으로 새 모델로 바뀌지 않는다. `--action-priority`는 [실험에서 전체 성능이 하락한 선택 옵션](ACTION_V2_EXPERIMENT.md)이므로 기본 학습에 적용하지 않는다.

## 분류 정확도와 횟수 정확도를 따로 읽기

분류 평가에는 검토한 반복 구간만 사용한다. 결과의 3×4 혼동행렬은 정답 squat/lunge/other, 예측 squat/lunge/other/**unknown**이다. 게임의 신뢰도 기준을 통과하지 못하거나 입력이 불완전하면 unknown으로 남기므로 제외해서 정확도를 부풀리지 않는다.

횟수 평가에는 라벨 화면에서 다음 정답을 별도로 입력해야 한다.

- `segments`: 평가할 전체 구간의 단계 정답. 빈틈이나 exclude 구간이 있으면 평가 범위를 만들 수 없다.
- `rep_ends`: **촬영 목표 운동을 완전히 마치고 복귀한 실제 시각**. 다른 운동·부분 동작은 추가하지 않는다. 기본 게임 모드는 자세 점수를 완료 조건으로 쓰지 않는다.
- `evaluation_ranges`: 모두 검토한 구간만 지정한다. 시작과 끝은 ready 상태여야 하며 전체 클립 시작에는 약 1초 이상 준비 자세를 둔다. 가만히 있기·발 전환·다른 움직임도 빠짐없이 검토해 오인식을 측정한다.

평가기는 전체 클립을 기존 `ExerciseSession`으로 재생하고, 검토 범위 내 인정 이벤트와 정답을 ±0.8초 안에서 일대일 대응한다. 장시간 평가에서는 100회 미션 완료 상한을 넘겨 계속 재생한다. 기본 game/balanced 판정을 사용하며 별도 게임 난이도 설정에 대한 평가가 아니다.

`false_counts`는 잘못 센 횟수, `missed_counts`는 놓친 횟수다. 정답 2회에 같은 반복을 두 번 세고 다른 반복을 놓쳐도 **오인식 1·누락 1**로 표시한다. 사람이 횟수 평가 범위를 지정하지 않았다면 `not_evaluated_no_reviewed_ranges`이며 오차 0이라는 뜻이 아니다.

새로 학습한 모델은 학습/검증 참가자 ID를 기록하며 평가 시 겹치면 중단한다. 이전 모델은 이 정보가 없으므로 `participant_independence=unknown_legacy_checkpoint`로 표시한다. 저장 자료 재생 결과는 카메라 지연·Unreal FPS·실제 전시 정확도를 검증하지 않으며, 반복 수가 적거나 같은 참가자로 계속 비교하면 일반화 성능을 확정할 수 없다.

뎁스 카메라는 모델 미정으로 장치 SDK를 연결하지 않았다. 현재 학습 입력은 2D 좌표이며 depth/world 좌표는 사용하지 않는다.
