# 스쿼트 · 점프 스쿼트 판정 다듬기 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 살짝 앉기 · 카메라 쪽으로 걷기 · 까치발이 스쿼트 / 점프 스쿼트로 세지지 않게 (진짜 동작은 그대로).

**Architecture:** 계산은 `jellygym/squat.py` (카메라 없이 테스트), `runner_pose.py` 는 값만 넘김. 무릎 각도 조건과 '발이 바닥에서 떨어짐' 조건 + 스쿼트 1번에 점프 스쿼트 1번.

**Tech Stack:** Python 3.11 (jelly) / 3.13 (컨테이너), unittest, pose_log.csv 다시 돌리기.

**Spec:** `Docs/AI_Handoff/specs/2026-12-15-squat-jump-tighten-design.md`

## Global Constraints
- 바꾸지 않는 숫자: `SQ_START 0.10` · `SQ_DOWN 0.22` · `SQ_UP 0.10` · `JS_RISE 0.08` · `JS_WINDOW 1.0` (runner, `test_old_constants_kept`)
- 새 숫자: `SQ_KNEE = 150.0` (°, 화면 무릎 두 다리 평균), `JS_FEET = 0.10` (다리 길이 비율) — `jellygym/squat.py` 한 곳
- 오블리크 · 크로스 크런치 · 런지 · 사이드 런지 · 허리 돌리기 코드는 안 건드림
- Python 3.11 문법 (`test_python311_syntax`)

## Review Focus
1. 캘리브레이션과 다른 거리에 선 판 (sw 0.66 ~ 0.85) 의 진짜 점프 스쿼트 → 세짐 (12/15 21:22 editor 판 4번) → Task 3 기록 다시 돌리기
2. 연속 점프 스쿼트 (착지 = 다음 앉기) → 매번 세짐 → Task 2 `test_second_squat_rearms`
3. 추적이 끊겼다 다시 붙음 → 반쯤 진행된 점프 스쿼트를 버림 (`jsq.reset()`) → Task 2 `test_reset_disarms`
4. 무릎이 150° 를 넘는 채로 깊이만 0.22 넘었다 일어남 → '얕음' 1번 (지금과 같은 신호) → Task 1 `test_straight_knees_fail`
5. 보스 바람 버티기 (squatdown 동안) → 무릎이 150° 아래로 굽은 뒤 시작 (조금 늦게) → Task 3 기록에서 down 시각 비교

---

### Task 1: 스쿼트 무릎 조건
**Files:** Modify `Tools/vision/jellygym/squat.py`, `Tools/vision/runner_pose.py`, `Docs/AI_Handoff/claude_tools/pose_replay.py`; Test `Tools/vision/tests/test_squat.py`, `tests/test_runner_wiring.py`; Create `Tools/vision/tests/data/squat_jump_1215.csv`
**Produces:** `SQ_KNEE: float`, `knee_angle_2d(lms, aspect: float) -> float`, `squat_step(state, depth, blocked, start, down, up, bent=True) -> (state, event)`
- [x] 테스트 먼저: `KneeAngleTest` (곧은 다리 ≈ 180, 직각 ≈ 90, 가로 비율), `SquatKneeTest` (`test_straight_knees_fail`: 깊이 0.3 · bent False → ['fail']; 나중에 bent True → ['down', 'up']; 기본값 = 지금과 같음), `RealLogSquatTest` (12/15 빌드 기록 자른 것: 진짜 4번 1회, 살짝 2번 · 걸어가기 2번 0회), 배선 (`squat_step(..., knee2d <= SQ_KNEE)` 한 번)
- [x] RED 확인 → 코드 → GREEN (전체 `python -m unittest discover -s tests`)

### Task 2: 점프 스쿼트 1번만 + 발이 떨어짐
**Files:** Modify `Tools/vision/jellygym/squat.py`, `Tools/vision/runner_pose.py`; Test `tests/test_squat.py`, `tests/test_runner_wiring.py`
**Consumes:** Task 1 데이터 파일
**Produces:** `JS_FEET: float`, `JumpSquatWatch(rise, window, feet=JS_FEET)` · `.update(now, squat_down, dy, ankle_y, leg) -> bool` · `.armed(now)` · `.reset()` · `.reps`
- [x] 테스트 먼저: `JumpSquatWatchTest` (진짜 점프 1번 · 까치발 0번 · 앉은 채 걷기 0번 · 1번 뒤 계속 0번 · 다음 스쿼트에서 다시 1번 · 1초 지나면 0번 · reset), `RealLogJumpTest` (진짜 2번만, 까치발 2번 · 얕은 스쿼트+점프 · 걷기 0번), 배선
- [x] RED → 코드 → GREEN

### Task 3: 기록 전체로 확인 + 적용 + 문서
- [x] `claude_tools/squat_replay.py` 로 기록 44개: 스쿼트 192 → 184 (빠진 8개 = 무릎 153 ~ 173), 점프 스쿼트 1,196 → 57 (실제: 194 → 186, 1,196 → 57 — 아래 "결과")
- [x] PC jelly Python 3.11 로 테스트 전체 (`Saved/ClaudeSurvey/recog/ut_jelly.txt`)
- [x] 에디터 Play 한 번 (runtime.log 에 파이썬 오류 없음, 캘리브레이션 완료)
- [x] `package_build.py` 'post' · 'smoke' (빌드 폴더 Tools/vision 바뀜, 카메라 준비)
- [x] HANDOFF 75장 · CLAUDE.md · README · 커밋 명령

---

## 결과 (12/15 밤)
- 컨테이너 Python 3.13: `python -m unittest discover -s tests` 289개 OK (전 254 + 새 35)
- 기록 44개 (`squat_replay.py Saved/ClaudeSurvey/recog`): 스쿼트 1회 194 → 186 (빠진 8번 무릎 153 ~ 173°), 점프 스쿼트 1,196 → 57,
  옛 규칙 다시 돌리기 = 기록 사건 글자 1,662 / 1,672 프레임 같음, Review Focus 1 (21:22 editor 판 진짜 4번) 그대로 셈,
  Review Focus 5 ('앉음' 늦어짐) 가운데값 0초 · 90% 0.14초 · 가장 늦게 0.27초
- PC jelly Python 3.11 테스트 · 에디터 Play · 빌드 폴더 복사 결과는 HANDOFF.md 75장

## 정한 것 (Ruling)
1. Task 1: `KneeAngleTest.test_right_angle_uses_aspect` 는 틀린 테스트였음 (가로 · 세로로 꺾인 직각은 화면 비율과 상관없이 90°) →
   `test_right_angle` (90°) + `test_uses_aspect` (45° 정강이: 비율을 곱하면 135°, 안 곱하면 143.13°) 로 바꿈 — 비율 검사는 그대로 남음
2. Task 1: `tests/test_poselog.py` 의 가짜 스쿼트 (`posegen.pose`) 는 무릎이 엉덩이 ~ 발목 가운데라 앉아도 화면 163° (안 굽음) →
   새 규칙에선 '얕음' 이 됨. `frames_squat` 에 'squat' 표시 + `squat_knees` (무릎은 서 있는 높이에 남고 깊이만큼 바깥으로, 깊이 0.22 에서 114°)
   로 진짜 스쿼트처럼 — 공용 `posegen.pose` 는 안 바꿈 (런지 · 사이드 런지 테스트가 같이 씀). 틀렸을 때 비용: 없음 (곧은 무릎 스쿼트는 `SquatKneeTest` 가 봄)
3. Task 3: `squat_replay.py` 캘리브레이션 표본 시간은 마지막 ready=0 줄부터 잼 (테스트용으로 자른 기록은 캘리브레이션과 판정 구간 사이가 비어 있음).
   진짜 기록에선 같은 결과
4. Task 3: 계획에 없던 `SquatReplayToolTest` (6개, 같은 자른 기록으로 RealLog 테스트와 같은 답) + PC 테스트 도구 `claude_tools/vision_unittest.py` 추가

