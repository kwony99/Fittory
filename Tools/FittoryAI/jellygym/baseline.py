import numpy as np


class RuleBaseline:
    """Comparison-only rules, never annotation or posture quality scores."""
    def __init__(self, config):
        if config["exercise"] not in ("bilateral_arm_raise", "squat") or not {"ready", "raising", "holding", "lowering", "other"}.issubset(config["labels"]):
            raise ValueError("Rule baseline supports bilateral_arm_raise and squat only")
        self.config = config

    def predict(self, features):
        p, b = self.config["preprocess"], self.config["baseline"]
        z = features.T.reshape(features.shape[1], len(p["joints"]), 5)
        if self.config["exercise"] == "squat":
            return self._squat(z, p, b)
        wrists = [p["joints"].index(j) for j in (15, 16)]
        back = max(1, min(len(z)-1, round(b["lookback_seconds"] * p["fps"])))
        if not z[-1, wrists, 3].all() or not z[-1-back, wrists, 3].all():
            return "unknown"
        y = z[-1, wrists, 1]
        v = (y - z[-1-back, wrists, 1]) / (back / p["fps"])
        if abs(float(y[0] - y[1])) > b["max_asymmetry"]:
            return "other"
        if np.all(v < -b["speed_threshold"]):
            return "raising"
        if np.all(v > b["speed_threshold"]):
            return "lowering"
        if np.all(y > b["ready_wrist_y"]):
            return "ready"
        if np.all(y < b["holding_wrist_y"]):
            return "holding"
        return "other"

    def _squat(self, z, p, b):
        back = max(1, min(len(z)-1, round(b["lookback_seconds"] * p["fps"])))
        ids = [p["joints"].index(j) for j in (23, 25, 27, 24, 26, 28)]
        if not z[-1, ids, 3].all() or not z[-1-back, ids, 3].all():
            return "unknown"
        def angles(row):
            points = row[ids, :2].reshape(2, 3, 2)
            a = points[:, 0] - points[:, 1]
            c = points[:, 2] - points[:, 1]
            norms = np.linalg.norm(a, axis=1) * np.linalg.norm(c, axis=1)
            if np.any(norms < 1e-6):
                return None
            return np.degrees(np.arccos(np.clip((a*c).sum(axis=1)/norms, -1, 1)))
        now, before = angles(z[-1]), angles(z[-1-back])
        if now is None or before is None:
            return "unknown"
        speed = float(np.mean(now-before)) / (back/p["fps"])
        if abs(float(now[0]-now[1])) > b["max_asymmetry_degrees"]:
            return "other"
        if speed < -b["speed_degrees_per_s"]:
            return "lowering"
        if speed > b["speed_degrees_per_s"]:
            return "raising"
        if np.all(now >= b["ready_knee_degrees"]):
            return "ready"
        if np.all(now <= b["holding_knee_degrees"]):
            return "holding"
        return "other"
