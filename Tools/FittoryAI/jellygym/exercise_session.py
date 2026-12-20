"""Scene-directed repetitions: provisional motion, then one final model decision.

Fixed-foot squat and stationary split-stance lunge only. AutoSquat is reused as
a hip-height cycle segmenter; it never supplies the exercise/quality label.
Default game policy counts recognized complete motions; quality is advisory.
Strict policy retains the research quality gate for comparison.
"""
from collections import deque, OrderedDict
import math
import uuid

import numpy as np

from .public_squat import MP_JOINTS, common_sequence
from .squat_segmenter import AutoSquat, missing_joints

PROTOCOL = "fittory.exercise.v1"
NAMES = {"squat": "스쿼트", "lunge": "제자리 런지", "other": "다른 동작", "unknown": "확인 중", "idle": "대기"}


def frame_sequence(frames):
    """Match training geometry; interpolate real capture time, not frame number."""
    if len(frames) < 8:
        raise ValueError("too_short")
    ts = np.array([f["timestamp_s"] for f in frames], dtype=float)
    dt = np.diff(ts)
    if not np.isfinite(ts).all() or np.any(dt <= 0):
        raise ValueError("invalid_time")
    if dt.max() > .35 or (len(ts)-1)/(ts[-1]-ts[0]) < 8:
        raise ValueError("camera_gap")
    sizes = {(f["width"], f["height"]) for f in frames}
    if len(sizes) != 1:
        raise ValueError("dimensions")
    width, height = next(iter(sizes))
    if width <= 0 or height <= 0:
        raise ValueError("dimensions")
    if any(missing_joints(f) for f in frames):
        raise ValueError("visibility")
    xy = np.array([[[f["landmarks"][j]["x"]*width/height, f["landmarks"][j]["y"]]
                    for j in MP_JOINTS] for f in frames], dtype=np.float32)
    grid = np.linspace(ts[0], ts[-1], 48)
    uniform = np.stack([np.interp(grid, ts, xy[:, j, axis]) for j in range(8) for axis in range(2)], axis=1)
    return common_sequence(uniform.reshape(48, 8, 2))


def classify(prediction):
    scores = prediction["action_scores"]
    values = sorted(((float(scores[k]), k) for k in ("squat", "lunge", "other")), reverse=True)
    if not all(math.isfinite(v) and 0 <= v <= 1 for v, _ in values):
        raise ValueError("Invalid action scores")
    if abs(sum(v for v, _ in values)-1) > .001:
        raise ValueError("Action scores must sum to one")
    return values[0][1] if values[0][0] >= .7 and values[0][0]-values[1][0] >= .2 else "unknown"


def decide(prediction, expected, judging="game"):
    if judging not in ("game", "strict"):
        raise ValueError("Unknown judging policy")
    action = classify(prediction)
    if action == "unknown":
        return "uncertain", "action_uncertain", action, None
    if action != expected:
        return "wrong_exercise", "different_exercise", action, None
    score = float(prediction["quality_scores"][expected])
    if not math.isfinite(score) or not 0 <= score <= 1:
        raise ValueError("Invalid quality score")
    if judging == "game":
        return "accepted", "recognized_complete_motion", action, score
    if score >= .65:
        return "accepted", "model_accept", action, score
    if score <= .35:
        return "rejected", "model_reject", action, score
    return "uncertain", "quality_uncertain", action, score


class ExerciseSession:
    def __init__(self, predictor, exercise="squat", target=5, sensitivity="balanced", judging="game",
                 squat_depth_multiplier=1.1, start_paused=False):
        if not math.isfinite(squat_depth_multiplier) or not .5 <= squat_depth_multiplier <= 2.:
            raise ValueError("Invalid squat depth multiplier")
        self.squat_depth_multiplier = float(squat_depth_multiplier)
        if judging not in ("game", "strict"):
            raise ValueError("Unknown judging policy")
        self.judging = judging
        self.predictor = predictor
        self.sensitivity = sensitivity
        self.events = deque(maxlen=64)
        self.event_sequence = 0
        self.requests = OrderedDict()
        self.last_ack = None
        self.last_time = None
        self._scene(exercise, target)
        if start_paused:
            self.stage = "paused"
            self.scene_requested = False
            self.detector.reset(paused=True)

    def _scene(self, exercise, target):
        if exercise not in ("squat", "lunge") or type(target) is not int or not 1 <= target <= 100:
            raise ValueError("운동은 squat/lunge, 목표는 1~100 정수여야 합니다.")
        self.exercise, self.target = exercise, target
        self.mission_id = uuid.uuid4().hex
        self.detector = AutoSquat(self.sensitivity,
                                  depth_multiplier=self.squat_depth_multiplier if exercise == "squat" else 1.)
        self.stage = "active"
        self.scene_requested = True
        self.attempted = self.accepted = self.rejected = self.uncertain = self.wrong = 0
        self.quality = None
        self.recognized = "idle"
        self.preview_prediction = None
        self.preview_at = -float("inf")
        self.feedback_until = -1.
        self.feedback = self.preparation()

    def preparation(self):
        return ("발을 앞뒤로 놓고 두 다리를 편 채 1초간 준비하세요. 양쪽 다리가 보이게 서세요."
                if self.exercise == "lunge" else "전신이 보이게 서서 1초간 준비하세요.")

    def event(self, kind, now, **fields):
        self.event_sequence += 1
        self.events.append(dict(type=kind, sequence=self.event_sequence,
                                event_id=f"{self.mission_id}:{self.event_sequence}", mission_id=self.mission_id,
                                timestamp_s=now, **fields))

    def command(self, command, now):
        rid = command.get("request_id")
        if not isinstance(rid, str) or not 1 <= len(rid) <= 128:
            return dict(ok=False, error="request_id required")
        if rid in self.requests:
            self.last_ack = self.requests[rid]
            return self.last_ack
        try:
            action = command.get("action")
            if action != "set_scene" and command.get("mission_id") != self.mission_id:
                raise ValueError("이전 미션의 명령입니다.")
            if action == "set_scene":
                self._scene(command.get("scene_id"), command.get("target_reps", self.target))
            elif action == "leave_scene":
                self.stage = "paused"
                self.scene_requested = False
                self.detector.reset(paused=True)
            elif action == "pause":
                if self.stage == "complete":
                    raise ValueError("완료한 미션입니다. restart로 새 미션을 시작하세요.")
                self.stage = "paused"
                self.detector.reset(paused=True)
            elif action in ("resume", "recalibrate"):
                if self.stage == "complete":
                    raise ValueError("완료한 미션입니다. restart로 새 미션을 시작하세요.")
                self.stage = "active"
                self.scene_requested = True
                self.detector.reset()
            elif action == "restart":
                self._scene(self.exercise, self.target)
            else:
                raise ValueError("지원하지 않는 명령입니다.")
            self.preview_prediction = None
            self.recognized = "idle"
            self.preview_at = -float("inf")
            self.feedback_until = -1.
            self.feedback = self.preparation()
            self.event("control_applied", now, action=action)
            ack = dict(request_id=rid, ok=True, mission_id=self.mission_id)
        except (ValueError, TypeError) as exc:
            ack = dict(request_id=rid, ok=False, error=str(exc), mission_id=self.mission_id)
        self.requests[rid] = self.last_ack = ack
        while len(self.requests) > 128:
            self.requests.popitem(last=False)
        return ack

    def _finish(self, event, now):
        self.attempted += 1
        try:
            frames = event["frames"]
            duration = frames[-1]["timestamp_s"]-frames[0]["timestamp_s"]
            if not 1 <= duration <= 13:
                raise ValueError("duration")
            prediction = self.predictor.predict(frame_sequence(frames))
            decision, reason, action, score = decide(prediction, self.exercise, self.judging)
        except ValueError as exc:
            prediction = None
            decision, reason, action, score = "uncertain", str(exc), "unknown", None
        self.recognized = action
        self.quality = dict(decision=decision, reason=reason, recognized_exercise=action,
                            model_score_correct=score, assessed_at_s=now,
                            action_scores=prediction["action_scores"] if prediction else None,
                            research_only=True, webcam_accuracy_validated=False,
                            lunge_variant_validated=False if self.exercise == "lunge" else None,
                            error_type=None, attempt=self.attempted,
                            judging=self.judging, quality_affects_acceptance=self.judging == "strict",
                            quality_hint=("reference_difference" if score is not None and score <= .35
                                          else "uncertain" if score is not None and score < .65 else "none"),
                            acceptance_basis="recognized_complete_motion" if self.judging == "game" else "experimental_model")
        if decision == "accepted":
            self.accepted += 1
            self.feedback = f"{NAMES[self.exercise]} 1회 인정 · {self.accepted}/{self.target}회"
            if self.judging == "game" and score is not None and score < .65:
                self.feedback += " · 자세 예측은 참고로만 표시합니다."
        elif decision == "rejected":
            self.rejected += 1
            self.feedback = "모델 기준 미충족 · 횟수에 넣지 않았어요. 오류 원인은 아직 구분하지 못합니다."
        elif decision == "wrong_exercise":
            self.wrong += 1
            self.feedback = f"{NAMES[action]}으로 인식했어요. 지금은 {NAMES[self.exercise]} 차례입니다."
        else:
            self.uncertain += 1
            self.feedback = "판정 보류 · 실패로 세지 않았어요. 전신이 보이게 다시 시도하세요."
        self.feedback_until = now+2.5
        self.event("repetition_assessed", now, decision=decision, reason=reason,
                   feedback_code={"accepted": "accepted", "rejected": "retry_form_reference",
                                  "wrong_exercise": "wrong_exercise", "uncertain": "retry_uncertain"}[decision],
                   message=self.feedback,
                   expected_exercise=self.exercise, recognized_exercise=action,
                   attempt=self.attempted, accepted_repetitions=self.accepted,
                   model_score_correct=score, judging=self.judging,
                   quality_affects_acceptance=self.judging == "strict")
        if decision == "accepted":
            self.event("repetition_accepted", now, exercise=self.exercise,
                       accepted_repetitions=self.accepted, acceptance_basis=self.quality["acceptance_basis"])
            if self.accepted >= self.target:
                self.stage = "complete"
                self.feedback = "목표 완료 · 다음 운동을 선택하거나 R로 다시 시작하세요."
                self.event("mission_completed", now, exercise=self.exercise,
                           acceptance_basis=self.quality["acceptance_basis"])

    def step(self, frame):
        now = float(frame["timestamp_s"])
        if not math.isfinite(now) or now < 0 or (self.last_time is not None and now <= self.last_time):
            self.detector.reset()
            raise ValueError("Capture timestamps must increase")
        self.last_time = now
        if self.stage == "active":
            event = self.detector.push(frame)
            if event and "frames" in event:
                self._finish(event, now)
            elif event:
                reason = event["rejection"]["reason"]
                motion = event.get("motion", {})
                too_shallow = (reason == "small_motion"
                               and motion.get("peak_drop", 0.) < motion.get("minimum_drop", self.detector.depth_threshold))
                self.feedback = ("깊이 기준에 못 미쳐 제외했어요. 편한 범위에서 조금 더 내려갔다 올라오세요." if too_shallow
                                 else "동작이 너무 짧아 제외했어요. 천천히 내려갔다 올라오세요." if reason == "small_motion"
                                 else "추적이 끊겨 동작을 취소했어요. 발을 고정하고 다시 준비하세요.")
                self.feedback_until = now+2
                self.event("movement_ignored" if reason == "small_motion" else "assessment_unavailable", now,
                           reason=reason, decision="ignored" if reason == "small_motion" else "unavailable",
                           feedback_code="retry_depth" if too_shallow else "retry_tempo" if reason == "small_motion" else "tracking_interrupted",
                           message=self.feedback, expected_exercise=self.exercise,
                           recognized_exercise="unknown", accepted_repetitions=self.accepted,
                           attempt=self.attempted)
            # Partial-window classification is informational, NEVER a reward/quality decision.
            if self.detector.state == "moving" and self.detector.tracking_valid and now-self.preview_at >= .25:
                frames = [f for f in self.detector.frames if now-f["timestamp_s"] <= 3.]
                if len(frames) >= 8 and now-frames[0]["timestamp_s"] >= .8:
                    try:
                        self.preview_prediction = self.predictor.predict(frame_sequence(frames))
                        self.recognized = classify(self.preview_prediction)
                    except ValueError:
                        self.preview_prediction = None
                        self.recognized = "unknown"
                    self.preview_at = now
            elif self.detector.state != "moving":
                self.preview_prediction = None
            if not self.detector.tracking_valid:
                self.recognized = "unknown"
                self.preview_prediction = None
            if now > self.feedback_until:
                if self.detector.state == "calibrating":
                    self.feedback = self.preparation() if not self.detector.missing else "어깨·골반·무릎·발목이 모두 보이게 서 주세요."
                elif not self.detector.tracking_valid:
                    self.feedback = "전신과 발 위치를 확인하고 있어요. 카메라를 고정해 주세요."
                elif self.detector.state == "moving":
                    self.feedback = "올라오는 중 · 준비 자세로 돌아오면 판정합니다." if self.detector.phase == "up" else "내려가는 중 · 발을 고정하고 올라오세요."
                else:
                    self.recognized = "idle"
                    self.feedback = ("준비 완료 · 발을 고정하고 두 무릎을 굽혀 내려갔다 올라오세요."
                                     if self.exercise == "lunge" else "준비 완료 · 스쿼트를 시작하세요.")
        elif self.stage == "paused":
            self.feedback = "일시정지 · 다시 시작을 누르세요."
        d = self.detector
        valid = bool(d.tracking_valid and self.stage == "active")
        phase = ("paused" if self.stage == "paused" else "complete" if self.stage == "complete"
                 else "calibrating" if d.state == "calibrating" else "tracking_lost" if not valid
                 else "ascending" if d.state == "moving" and d.phase == "up"
                 else "bottom" if d.state == "moving" and d.bottom_confirmed
                 else "descending" if d.state == "moving" else "ready")
        return dict(timestamp_s=now, scene_id=self.exercise, mission_id=self.mission_id, stage=self.stage,
                    exercise=self.exercise, expected_exercise=self.exercise, recognized_exercise=self.recognized,
                    recognition_provisional=True, task_kind="repetitions", phase=phase,
                    tracking_valid=valid, input_enabled=valid, show_demo=False,
                    low_pose=bool(valid and d.state == "moving" and d.bottom_confirmed
                                  and (d.current_drop or 0) >= d.depth_threshold),
                    hold_seconds=0., crouch_amount=float(np.clip((d.current_drop or 0)/.6, 0, 1)) if valid else None,
                    minimum_drop=d.depth_threshold, depth_multiplier=d.depth_multiplier,
                    depth_progress=float(np.clip((d.current_drop or 0)/d.depth_threshold, 0, 1)) if valid else None,
                    depth_reached=bool(valid and d.state == "moving" and d.bottom_confirmed),
                    progress=self.accepted/self.target, target_repetitions=self.target,
                    attempted_repetitions=self.attempted, accepted_repetitions=self.accepted,
                    rejected_repetitions=self.rejected, uncertain_repetitions=self.uncertain,
                    wrong_exercise_repetitions=self.wrong, quality=self.quality, feedback=self.feedback,
                    quality_mode="advisory" if self.judging == "game" else "experimental_gate",
                    judging=self.judging, webcam_accuracy_validated=False,
                    events=list(self.events), last_event_sequence=self.event_sequence, last_ack=self.last_ack,
                    calibration_progress=d.calibration_progress, storage="memory_only",
                    model_version=getattr(self.predictor, "format", "fittory-exercise-v1"))
