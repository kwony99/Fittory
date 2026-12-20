# 공개 스쿼트 데이터 추가 학습 — 2026-10-09

실제 학습과 가중치 저장을 완료했다. UI-PRMD 180개를 추가한 모델과, 동일한 새 구조로 REHAB24만 학습한 비교 모델을 각각 학습했다. 추가 데이터가 모든 촬영 환경의 정확도를 높이지는 않았다. 기본 웹캠 체크포인트는 기존 v6로 유지하고 새 모델을 명시적으로 선택할 수 있도록 했다.

## 실행

`jellygym_ai` 폴더에서:

```bash
# 추가 공개 데이터로 학습한 모델: 자동 스쿼트 감지 + 참고용 품질 예측
python3 start_quality_camera.py --checkpoint runs/public_squat_v1/mixed/model.pt
# 카메라 없이 저장된 가중치/화면 구성 확인
python3 start_quality_camera.py --checkpoint runs/public_squat_v1/mixed/model.pt --check
# Fittory 장면 연결에서도 같은 모델 사용 가능
python3 start_fittory.py --checkpoint runs/public_squat_v1/mixed/model.pt
```

기본 명령 `python3 start_quality_camera.py`와 `start_quality.py`의 기존 동작은 유지된다. `start_quality.py`의 저장 샘플 예측기는 기존 REHAB 모델 전용이다. 위 카메라 실행은 추가 학습을 하지 않는다. 횟수 감지 감도와 자세 CNN 가중치는 별개이며, Fittory의 기본 `observe_only`도 유지된다. 연구용 자세 예측을 게임 정답 판정으로 강제하지 않는다.

## 확보한 데이터와 출처

- **UI-PRMD**: deep squat(A01), 참가자 ID 10명, 올바름 90개/틀림 90개. 원본 사이트가 HTTP 403을 반환하여 [EGCN 연구진의 공개 배포본](https://github.com/bruceyo/EGCN)을 이용했다. 전체 UI-PRMD가 아닌 연구용 reduced subset의 스쿼트만 학습했다. 65,913,658바이트 ZIP의 SHA256은 `c7ee4ff0b9b3b1c1c6e6f238c4a676c8564dbed72c124a3ae17de873d1de8e9f`이다. 원 저자 서명/공식 체크섬이 아닌 이번에 기록한 바이트 무결성 값이다.
- **기존 REHAB24-6**: 참가자 9명, Camera17의 191개 반복. [원 데이터](https://zenodo.org/records/13305826)와 기존 파생 파일을 사용했다. Camera18은 기존 portrait 회전 전처리 문제가 있어 이번 비교에서 제외했다. 기존 가중치나 파생 파일을 덮어쓰지 않았다.
- **Fitness-AQA / FLEX 계열**: 접근 신청 및 승인이 필요하여 다운로드·학습하지 않았다. [Fitness-AQA 안내](https://github.com/ParitoshParmar/Fitness-AQA), [FLEX 링크가 연결되는 현재 저장소의 접근 안내](https://github.com/HaoYin116/MyoMechanix).

UI-PRMD는 [원 논문](https://doi.org/10.3390/data3010002)에서 ODC-PDDL 1.0 배포를 명시한다. EGCN 소스 문서와 BSD 라이선스도 함께 보관했다. REHAB24가 포함된 혼합 실험은 해당 데이터의 academic/non-profit non-commercial 연구 제한을 유지한다. 이 데이터 묶음으로 성별·체형 균형이 확보되었다고 주장할 근거는 없다. 메타데이터를 추측해서 만들지 않았다.

보관 위치:

- `data_external/ui_prmd_egcn/raw/ui_prmd.zip`: 받은 배포본
- `data_external/ui_prmd_egcn/source_manifest.json`: URL, 버전, 해시, 라이선스 출처
- `data_external/ui_prmd_egcn/source/`: 배포본 좌표 정의/분할 코드/라이선스와 라벨 교차 확인 기록
- `data_external/public_squat_v1/repetitions.npz`: 두 데이터의 공통 표현
- `data_external/public_squat_v1/manifest.json`: 반복별 출처, 정답, 사람 ID, 분할

배포본의 C01/C02는 올바름/틀림에 대응한다. 별도 공개 raw 파일의 `positions`/`positions_inc` 이름과 첫 프레임을 대조했고 두 클래스 모두 첫 프레임 좌표가 일치했다. 전체 시계열 일부는 처리 차이가 있어 원본과 바이트 단위로 동일하다고 주장하지 않는다. 위치를 담는 첫 3열은 **부모 관절 상대 오프셋**이다. 이를 카메라 좌표로 잘못 사용하지 않도록, 제공된 마지막 3열 `ab_x/ab_y/ab_z`를 읽고 테스트했다.

## 전처리와 모델

공통 관절은 양쪽 어깨·골반·무릎·발목 8개다. Kinect의 실제 깊이와 MediaPipe 상대 z를 같은 물리량으로 취급하지 않도록 2D 공통 표현으로 변환했다.

- UI-PRMD: 절대 3D 관절을 등방 초점거리 핀홀 가정으로 투영하고 위쪽 Y를 영상의 아래쪽 Y로 변환.
- REHAB/웹캠: 기존 12관절 전처리의 첫 8관절 xy를 사용. 기존 3D 스케일 정규화의 영향은 공통 단계에서 2D 몸통 크기로 다시 나누어 제거.
- 골반 중심 정렬, 투영된 몸통 길이로 크기 보정, 클립 전체에 일관된 좌우 방향 정렬, 48시점으로 보간.
- 입력은 48×16. 카메라 ID, 데이터셋 ID, 사람 ID, 성별을 모델 특징으로 주지 않음.
- 소형 temporal CNN, 시간 평균/최댓값/마지막 특징을 합쳐 이진 출력. 두 모델은 같은 구조·초기 시드·학습 조건을 사용.

이 변환은 센서·관절 정의·라벨 기준의 차이를 완전히 없애지 않는다. 잘못된 자세의 구체적 원인, 맨몸 스쿼트의 게임 기준, 실제 사용자 안전성은 학습/검증한 대상이 아니다.

## 학습 및 평가 규칙

사람 기준 고정 분할이며 한 사람의 반복을 다른 분할에 섞지 않았다. UI-PRMD의 180개를 모두 학습에 넣은 것은 아니다.

| 데이터 | 학습 | 검증 | 시험 |
|---|---:|---:|---:|
| REHAB24 | 5명 / 108개 | 2명 / 40개 | 2명 / 43개 |
| UI-PRMD | 6명 / 110개 | 2명 / 34개 | 2명 / 36개 |
| 합계 | **11명 / 218개** | **4명 / 74개** | **4명 / 79개** |

REHAB 사람 분할은 기존 v6와 동일하다. UI는 학습 01–06, 검증 07–08, 시험 09–10으로 성능을 보기 전에 고정했다. 데이터 출처/사람/클래스 그룹별 손실 가중치, 학습 시 작은 좌표 잡음과 크기 변화만 적용했다. 증강을 새 참여자로 세지 않는다.

모델 선택은 검증 집합의 데이터셋별 balanced accuracy 평균, 동률일 때 BCE로 결정했다. 임계값은 고정 0.5다. 시험 결과를 본 뒤 임계값이나 학습 조건을 다시 조정하지 않았다. 기존 REHAB 시험 참가자는 이전 실험에도 사용되어 완전히 새로운 외부 검증 집합은 아니다.

- 새 구조/REHAB만: 100 epoch 중 검증으로 88 epoch 가중치 선택.
- 새 구조/UI+REHAB: 95 epoch 실행, 검증으로 70 epoch 가중치 선택.

## 결과

REHAB 비교는 세 모델 모두 동일한 **Camera17 시험 43개**를 대상으로 한다. 기존 v6의 양쪽 카메라 전체 86개 성능과 섞어 비교하지 않는다.

| 모델 | REHAB 정확도 | REHAB balanced accuracy | REHAB 틀림 감지 | UI-PRMD 정확도 |
|---|---:|---:|---:|---:|
| 기존 v6 | 79.1% | 77.7% | 11/15 | 평가 안 함 |
| 새 구조, REHAB만 | **93.0%** | **91.5%** | 13/15 | 15/36 (41.7%, UI 학습 없음) |
| 새 구조, UI+REHAB | 79.1% | 83.9% | **15/15** | **33/36 (91.7%)** |

혼합 모델은 REHAB의 틀린 동작을 모두 잡았지만 올바른 동작 28개 중 **9개를 틀리다고 예측**했다. 같은 구조의 REHAB 전용 모델은 이 오판이 1개였다. UI-PRMD에서는 혼합 모델이 올바름 18개 중 17개, 틀림 18개 중 16개를 맞혔다. 소수 참가자 시험 결과이므로 보편적 정확도가 아니다.

추가 데이터는 UI 환경으로의 일반화를 높였지만 기존 도메인에서는 손해가 있었다. 기존 v6와의 차이에는 모델 구조/입력 표현/카메라 선택도 포함되므로 추가 데이터만의 효과로 설명하면 안 된다. 기본 모델은 자동 교체하지 않았고, 혼합 후보를 위 명령으로 별도 시험하도록 연결했다. 실제 웹캠 정답 데이터로 확인하기 전에는 어느 모델도 최종 게임 자세 심판으로 확정하지 않는다.

세부 수치: `runs/public_squat_v1/comparison.json`. 각 모델 폴더의 `quality_evaluation.json`, `training_history.json`, `predictions.json`에 평가·epoch·개별 예측을 기록했다. 가중치는 `mixed/model.pt`, `rehab_only/model.pt`에 있다.

## 재현

프로젝트 가상환경을 활성화한 터미널에서 실행한다. Apple Silicon의 환경이 x86으로 실행되면 명령 앞에 `/usr/bin/arch -arm64`를 붙인다. 기존 실험을 덮어쓰지 않도록 새 출력 경로가 필요하다.

```bash
python -m jellygym.public_squat download-ui
python -m jellygym.public_squat prepare --output data_external/public_squat_reproduce
python -m jellygym.public_squat train --data data_external/public_squat_reproduce --variant rehab_only --output runs/public_squat_reproduce/rehab_only
python -m jellygym.public_squat train --data data_external/public_squat_reproduce --variant mixed --output runs/public_squat_reproduce/mixed
python -m pytest tests/test_public_squat.py tests/test_quality_camera.py tests/test_squat_game_input.py tests/test_fittory.py -q
```

60개 테스트 통과. 좌표 변환, 절대/상대 위치 혼동 방지, 사람 분할 누출 차단, 실제 가중치의 오프라인/웹캠 어댑터 예측 일치, 기존 감지·통신 회귀를 확인했다. 두 실행기의 `--check`도 통과했다. 실제 사람 카메라 테스트와 Unreal 빌드는 수행하지 않았다.
