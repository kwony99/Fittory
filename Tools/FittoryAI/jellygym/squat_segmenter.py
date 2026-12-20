"""Causal, rule-based repetition boundaries, separate from learned quality.

Calibrate while standing, then track hip height relative to the feet.
Game profiles suppress incidental motion; amplitude is NOT a form-quality label.
This assumes a fixed camera and one person intentionally doing squats. It is not
a trained exercise recognizer, identity tracker, or validated rep counter.
"""
from collections import deque
from dataclasses import dataclass, asdict
import math

import numpy as np


CORE = (11, 12, 23, 24, 25, 26, 27, 28)


@dataclass(frozen=True)
class SquatSettings:
    start_drop: float = .18
    minimum_drop: float = .32
    return_drop: float = .09
    start_seconds: float = .15
    bottom_seconds: float = .12
    return_seconds: float = .22
    minimum_seconds: float = .9
    cooldown_seconds: float = .40
    smoothing_seconds: float = .055

    @classmethod
    def profile(cls, name="balanced"):
        if name == "balanced":
            return cls()
        if name == "steady":
            return cls(start_drop=.23, minimum_drop=.40, bottom_seconds=.16,
                       cooldown_seconds=.5)
        if name == "sensitive":
            return cls(start_drop=.12, minimum_drop=.16, return_drop=.06,
                       start_seconds=.12, bottom_seconds=0, return_seconds=.25,
                       minimum_seconds=.7, cooldown_seconds=0, smoothing_seconds=0)
        raise ValueError("Unknown squat sensitivity: " + str(name))


def missing_joints(frame):
    """Use the same visibility gate for feedback and movement detection."""
    landmarks = frame.get("landmarks", [])
    missing = []
    for j in CORE:
        lm = landmarks[j] if len(landmarks) > j else None
        values = [lm.get(k, float("nan")) for k in
                  ("x", "y", "visibility", "presence")] if lm else []
        if (not values or not np.isfinite(values).all() or min(values[2:]) < .5
                or not 0 <= values[0] <= 1 or not 0 <= values[1] <= 1):
            missing.append(j)
    return missing


def measurements(frame):
    landmarks = frame.get("landmarks", [])
    if missing_joints(frame):
        return None
    points = {}
    for j in CORE:
        lm = landmarks[j] if len(landmarks) > j else None
        if lm is None:
            return None
        values = [lm[k] for k in ("x", "y", "visibility", "presence")]
        if (not np.isfinite(values).all() or min(values[2:]) < .5
                or not 0 <= values[0] <= 1 or not 0 <= values[1] <= 1):
            return None
        points[j] = np.asarray(values[:2], dtype=float)
    feet = (points[27]+points[28])/2
    hips = (points[23]+points[24])/2
    shoulders = (points[11]+points[12])/2
    torso = hips[1]-shoulders[1]
    if torso <= .02 or frame["width"] <= 0 or frame["height"] <= 0:
        return None
    aspect = np.array([frame["width"]/frame["height"], 1.])
    angles = []
    for hip, knee, ankle in ((23, 25, 27), (24, 26, 28)):
        a, b = (points[hip]-points[knee])*aspect, (points[ankle]-points[knee])*aspect
        norm = np.linalg.norm(a)*np.linalg.norm(b)
        if norm < 1e-8:
            return None
        angles.append(np.degrees(np.arccos(np.clip(a.dot(b)/norm, -1, 1))))
    return {"height": feet[1]-hips[1], "torso": torso, "feet": feet,
            "ankles": np.asarray([points[27], points[28]]),
            "upright": min(angles) >= 155 and feet[1]-hips[1] > .8*torso}


class AutoSquat:
    """Return one frames/rejection event per completed/interrupted attempt.

    All time thresholds use capture timestamps, not frame counts. Buffers are
    bounded even if a camera supplies an unexpectedly high frame rate.
    """
    def __init__(self, sensitivity="balanced", *, depth_multiplier=1.):
        if not math.isfinite(depth_multiplier) or not .5 <= depth_multiplier <= 2.:
            raise ValueError("depth_multiplier must be finite and within 0.5..2")
        self.depth_multiplier = float(depth_multiplier)
        self.sensitivity = sensitivity
        self.settings = SquatSettings.profile(sensitivity)
        self.completed = 0
        self.reset()

    def reset(self, paused=False):
        self.state = "paused" if paused else "calibrating"
        self.history = deque(maxlen=180)
        self.smooth = deque(maxlen=60)
        self.calibration = deque(maxlen=180)
        self.frames = []
        self.baseline = None
        self.last_time = self.last_valid = self.dimensions = None
        self.start_since = self.return_since = self.started = None
        self.peak = 0.
        self.phase = "down"
        self.tracking_valid = False
        self.current_drop = None
        self.previous_drop = None
        self.observation = "paused" if paused else "waiting"
        self.missing = list(CORE)
        self.calibration_progress = 0.
        self.notice = None
        self.filtered = self.filter_time = None
        self.bottom_since = None
        self.bottom_confirmed = False
        self.cooldown_until = 0.
        self.noise = 0.
        self.start_threshold = self.settings.start_drop
        self.depth_threshold = self.settings.minimum_drop*self.depth_multiplier
        self.position_since = None
        self.last_attempt = None

    def discard_motion(self):
        """Change game tasks without losing a still-visible standing reference."""
        baseline, dimensions = self.baseline, self.dimensions
        noise, start, depth = self.noise, self.start_threshold, self.depth_threshold
        self.reset()
        self.baseline, self.dimensions = baseline, dimensions
        self.noise, self.start_threshold, self.depth_threshold = noise, start, depth
        if baseline is not None:
            self.state = "ready"

    def toggle_pause(self):
        self.reset(paused=self.state != "paused")

    def _interrupt(self, reason, message):
        active = self.state == "moving"
        self.reset()
        self.observation = reason
        self.notice = message
        if active:
            return {"rejection": {"status": "unavailable", "reason": reason,
                    "message": message, "prediction": None, "model_score_correct": None}}
        return None

    def push(self, frame, *, track_only=False):
        self.tracking_valid = False
        self.current_drop = None
        if self.state == "paused":
            return None
        now = float(frame["timestamp_s"])
        if not np.isfinite(now) or (self.last_time is not None and now <= self.last_time):
            return self._interrupt("invalid_time", "시각 오류로 동작을 취소했습니다. 다시 서서 준비하세요.")
        if self.last_time is not None and now-self.last_time > .45:
            return self._interrupt("camera_gap", "영상이 끊겨 판정을 보류했습니다. 다시 서서 준비하세요.")
        dimensions = (frame["width"], frame["height"])
        if self.dimensions is not None and dimensions != self.dimensions:
            return self._interrupt("dimensions", "해상도가 바뀌었습니다. 다시 서서 준비하세요.")
        self.last_time, self.dimensions = now, dimensions
        if self.state == "moving":
            self.frames.append(frame)
            if now-self.started > 12 or len(self.frames) >= 1800:
                return self._interrupt("rep_timeout", "동작 종료를 찾지 못했습니다. 다시 서서 준비하세요.")

        m = measurements(frame)
        self.missing = missing_joints(frame)
        if m is None:
            self.observation = "missing" if self.missing else "geometry"
            self.calibration_progress = 0.
            self.calibration.clear()
            self.smooth.clear()
            self.start_since = self.return_since = self.bottom_since = None
            self.filtered = self.filter_time = None
            if self.last_valid is not None and now-self.last_valid > .35:
                return self._interrupt("visibility", "몸이 가려져 동작을 취소했습니다. 전신을 보이고 다시 서세요.")
            return None
        self.last_valid = now
        self.observation = "tracking"
        if self.baseline is not None:
            # Leaving the marked position or moving the camera invalidates the reference.
            displacement = (m["ankles"]-self.baseline["ankles"])*[dimensions[0]/dimensions[1], 1]
            if np.linalg.norm(displacement, axis=1).max()/self.baseline["torso"] > .4:
                # A single landmark spike must not erase the standing reference.
                if self.position_since is None:
                    self.position_since = now
                self.observation = "position_unstable"
                self.start_since = self.return_since = self.bottom_since = None
                if now-self.position_since >= .15:
                    return self._interrupt("position_changed", "촬영 위치가 바뀌었습니다. 카메라를 고정하고 다시 서세요.")
                return None
            self.position_since = None

        self.history.append(frame)
        while self.history and now-self.history[0]["timestamp_s"] > .6:
            self.history.popleft()

        if self.state == "calibrating":
            if not m["upright"]:
                self.observation = "stand_straight"
                self.calibration_progress = 0.
                self.calibration.clear()
                return None
            self.calibration.append((now, m))
            while self.calibration and now-self.calibration[0][0] > 1.1:
                self.calibration.popleft()
            self.observation = "hold_still"
            self.calibration_progress = min(.95, now-self.calibration[0][0])
            if len(self.calibration) < 8 or now-self.calibration[0][0] < 1.:
                return None
            torso = float(np.median([v["torso"] for _, v in self.calibration]))
            heights = [v["height"] for _, v in self.calibration]
            feet = np.asarray([v["feet"] for _, v in self.calibration])
            if np.ptp(heights)/torso > .08 or np.max(np.ptp(feet, axis=0))/torso > .08:
                self.observation = "unstable"
                self.calibration_progress = 0.
                return None
            # Robust jitter estimate from standing only; never learn depth from
            # unlabelled exercise attempts or let motion move the reference.
            median_height = float(np.median(heights))
            self.noise = float(1.4826*np.median(np.abs(np.asarray(heights)-median_height))/torso)
            self.start_threshold = max(self.settings.start_drop, 6*self.noise)
            self.depth_threshold = max(self.settings.minimum_drop, self.start_threshold+.10)
            if self.sensitivity == "sensitive":
                self.depth_threshold = max(self.settings.minimum_drop, self.start_threshold+.04)
            self.depth_threshold *= self.depth_multiplier
            self.baseline = {"height": median_height, "torso": torso,
                             "ankles": np.median([v["ankles"] for _, v in self.calibration], axis=0),
                             "feet": np.median(feet, axis=0)}
            self.state = "ready"
            self.calibration.clear()
            self.tracking_valid = True
            self.current_drop = 0.
            self.calibration_progress = 1.
            self.observation = "tracking"
            self.notice = None
            return None

        drop = (self.baseline["height"]-m["height"])/self.baseline["torso"]
        self.smooth.append((now, drop))
        while self.smooth and now-self.smooth[0][0] > .1:
            self.smooth.popleft()
        drop = float(np.median([d for _, d in self.smooth]))
        if self.filtered is None:
            self.filtered = drop
        else:
            dt = now-self.filter_time
            alpha = 1. if not self.settings.smoothing_seconds else -math.expm1(-dt/self.settings.smoothing_seconds)
            self.filtered += alpha*(drop-self.filtered)
        self.filter_time = now
        drop = float(self.filtered)
        self.tracking_valid = True
        self.current_drop = drop
        if track_only:
            if self.previous_drop is not None:
                before_t, before_drop = self.previous_drop
                speed = (drop-before_drop)/(now-before_t)
                if abs(speed) > .08:
                    self.phase = "up" if speed < 0 else "down"
            self.previous_drop = (now, drop)
            return None
        if self.state == "ready":
            if now < self.cooldown_until:
                self.start_since = None
                return None
            if drop > self.start_threshold:
                if self.start_since is None:
                    self.start_since = now
                elif now-self.start_since >= self.settings.start_seconds:
                    self.started = self.start_since
                    self.frames = list(self.history)
                    self.peak, self.phase = drop, "down"
                    self.bottom_since = None
                    self.bottom_confirmed = False
                    self.state = "moving"
            else:
                self.start_since = None
            return None

        self.peak = max(self.peak, drop)
        if self.peak-drop > .07:
            self.phase = "up"
        if drop >= self.depth_threshold:
            if self.bottom_since is None:
                self.bottom_since = now
            if now-self.bottom_since >= self.settings.bottom_seconds:
                self.bottom_confirmed = True
        else:
            self.bottom_since = None
        if drop <= self.settings.return_drop and m["upright"]:
            if self.return_since is None:
                self.return_since = now
            elif now-self.return_since >= self.settings.return_seconds:
                duration = now-self.started
                motion = {"duration_s": duration, "peak_drop": self.peak,
                          "minimum_drop": self.depth_threshold,
                          "sensitivity": self.sensitivity,
                          "bottom_confirmed": self.bottom_confirmed,
                          "is_form_assessment": False}
                accepted = self.bottom_confirmed and duration >= self.settings.minimum_seconds
                frames = self.frames
                self.frames = []
                self.history.clear()  # Never include the preceding repetition.
                self.state = "ready"
                self.start_since = self.return_since = self.started = None
                self.cooldown_until = now+self.settings.cooldown_seconds
                self.last_attempt = {**motion, "counted": accepted, "timestamp_s": now}
                if not accepted:
                    # Incidental movement is neither a form error nor a reason
                    # to force the user through calibration again.
                    return {"rejection": {"status": "unavailable", "reason": "small_motion",
                            "message": "작거나 짧은 움직임은 횟수에서 제외했어요. 준비는 유지됩니다.",
                            "prediction": None, "model_score_correct": None}, "motion": motion}
                self.completed += 1
                return {"frames": frames, "rep_number": self.completed, "motion": motion}
        else:
            self.return_since = None
        return None

    def telemetry(self):
        return {"sensitivity": self.sensitivity, "settings": asdict(self.settings),
                "depth_multiplier": self.depth_multiplier,
                "state": self.state, "observation": self.observation,
                "tracking_valid": self.tracking_valid, "drop": self.current_drop,
                "start_threshold": self.start_threshold, "minimum_drop": self.depth_threshold,
                "standing_noise": self.noise, "bottom_confirmed": self.bottom_confirmed,
                "completed": self.completed, "last_attempt": self.last_attempt}

    def status(self, korean=True):
        if korean:
            return {"paused": "자동 감지 일시정지 · Space로 다시 시작",
                    "calibrating": "전신을 보이고 똑바로 약 1초 서 있으세요 · 기준 설정 중",
                    "ready": f"자동 감지 준비 · 스쿼트를 시작하세요 · 감지 {self.completed}회",
                    "moving": "올라오는 중 · 서면 자동 판정" if self.phase == "up"
                              else "동작 감지 중 · 앉았다가 다시 서세요"}[self.state]
        return f"Auto: {self.state} | completed {self.completed} | stand still to calibrate"
