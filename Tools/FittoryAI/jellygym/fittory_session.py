"""Scene-directed squat gameplay input. Rendering and story progression belong to UE.

Quality is an experimental per-repetition classifier. Low-pose holds are geometric
observations and explicitly NOT CNN quality assessments. Targets are game settings.
"""
import copy
import json
import math
from collections import deque
from pathlib import Path
import uuid

from .quality_camera import assess_frames
from .squat_segmenter import AutoSquat, SquatSettings


def bounded(value, low, high, name, integer=False):
    if (isinstance(value, bool) or not isinstance(value, (int, float))
            or not math.isfinite(value) or not low <= value <= high
            or (integer and type(value) is not int)):
        raise ValueError(f"Invalid {name}: expected {low}..{high}")
    return value


def load_config(path):
    config = json.loads(Path(path).read_text(encoding="utf-8"))
    if config.get("schema_version") != 1:
        raise ValueError("Unsupported Fittory config")
    q, h, t = (config[k] for k in ("quality", "hold", "tutorial"))
    if q.get("mode", "observe_only") not in ("observe_only", "gate"):
        raise ValueError("quality.mode must be observe_only or gate")
    SquatSettings.profile(config.get("sensitivity", "balanced"))
    bounded(q["reject_score"], 0, 1, "reject_score")
    bounded(q["accept_score"], 0, 1, "accept_score")
    if q["reject_score"] >= q["accept_score"]:
        raise ValueError("Quality thresholds must leave an abstention interval")
    bounded(q["coaching_after_failures"], 1, 20, "coaching_after_failures", True)
    bounded(h["exit_drop"], .1, 2, "exit_drop")
    bounded(h["enter_drop"], .1, 2, "enter_drop")
    if h["exit_drop"] >= h["enter_drop"]:
        raise ValueError("Hold exit must be below enter")
    bounded(h["max_gap_seconds"], .05, .45, "max_gap_seconds")
    bounded(t["practice_reps"], 1, 20, "practice_reps", True)
    bounded(t["practice_hold_seconds"], .5, 60, "practice_hold_seconds")
    if not config["scenes"]:
        raise ValueError("At least one scene is required")
    for key, scene in config["scenes"].items():
        if not isinstance(key, str) or not key or scene["kind"] not in ("repetitions", "hold"):
            raise ValueError("Invalid scene")
        if type(scene["tutorial"]) is not bool or not isinstance(scene["on_complete"], str):
            raise ValueError("Invalid scene settings")
        if scene["kind"] == "repetitions":
            bounded(scene["target_reps"], 1, 1000, "target_reps", True)
        else:
            bounded(scene["target_hold_seconds"], .5, 60, "target_hold_seconds")
    return config


class FittorySession:
    def __init__(self, config, predictor, orientation="front"):
        self.config, self.predictor, self.orientation = copy.deepcopy(config), predictor, orientation
        self.detector = AutoSquat(config.get("sensitivity", "balanced"))
        self.learned = set()  # Tutorial memory lasts one Python session, not saved user identity.
        self.events = deque(maxlen=64)
        self.event_seq = 0
        self.scene_id = self.mission_id = ""
        self.scene = None
        self.stage = "idle"
        self.previous_stage = "idle"
        self.accepted = self.attempted = self.practice = self.failures = 0
        self.hold_seconds = 0.
        self.low = False
        self.last_hold_t = None
        self.last_frame_t = None
        self.quality = {"status": "not_assessed", "reason": "no_completed_repetition"}
        self.feedback = "Unreal에서 장면을 시작하세요."
        self.await_standing = True
        self.commands = {}  # Bounded idempotency/ack history.
        self.last_ack = None

    def event(self, kind, now, **details):
        self.event_seq += 1
        self.events.append({"sequence": self.event_seq, "type": kind, "timestamp_s": now,
                            "mission_id": self.mission_id, "scene_id": self.scene_id, **details})

    def clear_hold(self):
        self.hold_seconds, self.last_hold_t, self.low = 0., None, False

    def command(self, command, now):
        """Applied on the camera thread. Retries with the same ID never restart a task."""
        request_id = command.get("request_id")
        if not isinstance(request_id, str) or not 1 <= len(request_id) <= 128:
            raise ValueError("request_id is required")
        if request_id in self.commands:
            self.last_ack = self.commands[request_id]
            return self.last_ack
        try:
            action = command.get("action")
            if action != "set_scene" and command.get("mission_id") != self.mission_id:
                raise ValueError("Command belongs to another mission")
            if action == "set_scene":
                scene_id = command.get("scene_id")
                if scene_id not in self.config["scenes"]:
                    raise ValueError("Unknown scene_id")
                scene = copy.deepcopy(self.config["scenes"][scene_id])
                if "target_reps" in command:
                    if scene["kind"] != "repetitions": raise ValueError("Not a repetition scene")
                    scene["target_reps"] = bounded(command["target_reps"], 1, 1000, "target_reps", True)
                if "target_hold_seconds" in command:
                    if scene["kind"] != "hold": raise ValueError("Not a hold scene")
                    scene["target_hold_seconds"] = bounded(command["target_hold_seconds"], .5, 60, "target_hold_seconds")
                self.scene_id, self.scene, self.mission_id = scene_id, scene, uuid.uuid4().hex
                self.accepted = self.attempted = self.practice = self.failures = 0
                self.clear_hold()
                self.detector.discard_motion()
                self.await_standing = scene["kind"] == "repetitions"
                self.quality = {"status": "not_assessed", "reason": "new_scene"}
                self.stage = "show_demo" if scene["tutorial"] and scene["kind"] not in self.learned else "active"
                self.feedback = "버니의 시범을 확인하세요." if self.stage == "show_demo" else "운동을 시작하세요."
                self.event("scene_started", now)
                if self.stage == "show_demo": self.event("demo_requested", now, reason="first_encounter")
            elif action == "demo_finished" and self.stage in ("show_demo", "coaching"):
                self.stage, self.practice = "practice", 0
                self.clear_hold()
                self.detector.discard_motion()
                self.await_standing = True
                self.feedback = "똑바로 선 뒤 시범 동작을 따라 해 보세요."
            elif action == "pause" and self.stage != "paused":
                self.previous_stage, self.stage = self.stage, "paused"
                self.detector.reset(paused=True)
                self.clear_hold()
                self.feedback = "일시정지"
            elif action == "resume" and self.stage == "paused":
                self.stage = self.previous_stage
                self.detector.reset()
                self.clear_hold()
                self.feedback = "전신을 보이고 다시 서서 준비하세요."
            elif action == "recalibrate":
                self.detector.reset(paused=self.stage == "paused")
                self.clear_hold()
                self.feedback = "카메라를 고정하고 똑바로 서서 기준을 설정하세요."
            else:
                raise ValueError("Command is not valid in the current stage")
            ack = {"request_id": request_id, "ok": True, "mission_id": self.mission_id}
        except (ValueError, TypeError) as exc:
            ack = {"request_id": request_id, "ok": False, "error": str(exc), "mission_id": self.mission_id}
        self.commands[request_id] = self.last_ack = ack
        if len(self.commands) > 256:
            del self.commands[next(iter(self.commands))]
        return ack

    def _success(self, now):
        if self.stage == "practice":
            self.practice += 1
            required = self.config["tutorial"]["practice_reps"] if self.scene["kind"] == "repetitions" else 1
            if self.practice < required:
                return
            self.learned.add(self.scene["kind"])
            self.stage = "active"
            self.failures = 0
            self.clear_hold()
            self.detector.discard_motion()
            self.await_standing = True
            self.feedback = "연습 완료. 다시 서서 본 미션을 시작하세요."
            self.event("tutorial_completed", now)
            return
        if self.scene["kind"] == "repetitions":
            self.accepted += 1
        self.event("progress", now, accepted_repetitions=self.accepted)
        if self.scene["kind"] == "hold" or self.accepted >= self.scene["target_reps"]:
            self.stage = "complete"
            self.feedback = "미션 완료 · 게임 연출을 기다리세요."
            self.event("mission_completed", now, action=self.scene["on_complete"],
                       acceptance_basis=("observed_low_pose" if self.scene["kind"] == "hold" else
                                         "observed_movement" if self.config["quality"].get("mode", "observe_only") == "observe_only"
                                         else "experimental_model"))

    def _repetition(self, event, now):
        if "rejection" in event:
            self.quality = event["rejection"]
            self.feedback = self.quality["message"]
            self.event("movement_ignored" if self.quality["reason"] == "small_motion" else "assessment_unavailable",
                       now, reason=self.quality["reason"])
            return
        self.attempted += 1
        result = assess_frames(event["frames"], self.predictor, self.orientation)
        self.quality = {**result, "assessed_at_s": now, "webcam_accuracy_validated": False}
        self.event("repetition_detected", now, rep_number=event["rep_number"],
                   motion=event.get("motion", {}), is_form_assessment=False)
        if self.config["quality"].get("mode", "observe_only") == "observe_only":
            self.quality["decision"] = "observed_only"
            self.failures = 0
            self.feedback = "스쿼트 입력 확인 · 자세 예측은 참고용입니다."
            self._success(now)
            return
        if result["status"] != "predicted":
            self.feedback = result["message"]
            self.event("assessment_unavailable", now, reason=result["reason"])
            return
        score = result["model_score_correct"]
        q = self.config["quality"]
        if score >= q["accept_score"]:
            self.quality["decision"] = "accepted"
            self.failures = 0
            self.feedback = "스쿼트 입력 인정 (실험용 모델)"
            self.event("repetition_assessed", now, decision="accepted", model_score=score)
            self._success(now)
        elif score <= q["reject_score"]:
            self.quality["decision"] = "rejected"
            self.failures += 1
            self.feedback = "모델이 이번 동작을 인정하지 않았어요. 시범과 비교해 다시 해 보세요."
            self.event("repetition_assessed", now, decision="rejected", model_score=score)
            if self.failures >= q["coaching_after_failures"]:
                self.stage = "coaching"
                self.practice = 0
                self.detector.discard_motion()
                self.event("demo_requested", now, reason="repeated_model_rejection")
        else:
            self.quality["decision"] = "uncertain"
            self.feedback = "판정이 애매해요. 같은 동작을 다시 촬영해 주세요."
            self.event("assessment_unavailable", now, reason="uncertain_model_output")

    def step(self, frame):
        now = frame["timestamp_s"]
        runnable = self.stage in ("practice", "active")
        hold_task = bool(self.scene and self.scene["kind"] == "hold")
        event = self.detector.push(frame, track_only=not runnable or hold_task or self.await_standing)
        valid, drop = self.detector.tracking_valid, self.detector.current_drop
        gap = None if self.last_frame_t is None else now-self.last_frame_t
        self.last_frame_t = now
        if runnable and not valid:
            if self.low or self.hold_seconds:
                self.event("hold_interrupted", now, reason="tracking_unavailable")
            self.clear_hold()
        if runnable and valid and self.await_standing and drop <= .06:
            self.await_standing = False
        if runnable and event is not None and not hold_task:
            self._repetition(event, now)
        if runnable and valid and hold_task and not self.await_standing:
            h = self.config["hold"]
            if gap is not None and (gap <= 0 or gap > h["max_gap_seconds"]):
                if self.low: self.event("hold_interrupted", now, reason="frame_gap")
                self.clear_hold()
            low = drop >= (h["exit_drop"] if self.low else h["enter_drop"])
            if low:
                if self.last_hold_t is not None:
                    self.hold_seconds += now-self.last_hold_t
                self.low, self.last_hold_t = True, now
                target = self.config["tutorial"]["practice_hold_seconds"] if self.stage == "practice" else self.scene["target_hold_seconds"]
                if self.hold_seconds >= target:
                    self.hold_seconds = target
                    self._success(now)
            else:
                if self.low: self.event("hold_interrupted", now, reason="stood_up")
                self.clear_hold()
        # Re-read after tutorial completion/discard or interruption.
        valid, drop = self.detector.tracking_valid, self.detector.current_drop
        phase = "unknown"
        if valid:
            phase = "standing" if drop <= .06 else "low" if drop >= self.config["hold"]["enter_drop"] else (
                "rising" if self.detector.phase == "up" else "lowering")
        target = 0.
        progress = 0.
        if self.scene:
            if hold_task:
                target = self.config["tutorial"]["practice_hold_seconds"] if self.stage == "practice" else self.scene["target_hold_seconds"]
                progress = min(1., self.hold_seconds/target)
            else:
                target = self.config["tutorial"]["practice_reps"] if self.stage == "practice" else self.scene["target_reps"]
                progress = min(1., (self.practice if self.stage == "practice" else self.accepted)/target)
        if self.stage == "complete": progress = 1.
        message = self.feedback
        if self.stage in ("active", "practice"):
            if not valid: message = "전신을 보이고 똑바로 서서 준비하세요."
            elif self.await_standing: message = "다시 똑바로 서서 준비하세요."
            elif hold_task: message = "낮은 자세를 유지하세요." if self.low else "몸을 낮춰 유지 동작을 시작하세요."
        return {"timestamp_s": now, "scene_id": self.scene_id, "mission_id": self.mission_id,
                "stage": self.stage, "exercise": "squat", "task_kind": self.scene["kind"] if self.scene else "none",
                "tracking_valid": valid, "phase": phase,
                "input_enabled": valid and self.stage in ("active", "practice") and not self.await_standing,
                "crouch_amount": min(1., max(0., drop/.6)) if valid else None,
                "low_pose": valid and (self.low if hold_task else drop >= self.config["hold"]["enter_drop"]),
                "hold_seconds": self.hold_seconds if valid else 0.,
                "accepted_repetitions": self.accepted, "attempted_repetitions": self.attempted,
                "practice_repetitions": self.practice, "target": target, "progress": progress,
                "feedback": message, "quality": copy.deepcopy(self.quality),
                "quality_mode": self.config["quality"].get("mode", "observe_only"),
                "motion": self.detector.telemetry(),
                "quality_validated": False, "hold_is_quality_assessment": False,
                "show_demo": self.stage in ("show_demo", "coaching"),
                "tutorial_memory": "this_python_session_only",
                "last_event_sequence": self.event_seq, "events": list(self.events), "last_ack": self.last_ack}
