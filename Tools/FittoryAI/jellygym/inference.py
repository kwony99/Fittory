from time import perf_counter
import torch
from .model import load_checkpoint
from .preprocess import CausalPreprocessor
from .postprocess import DecisionFilter
from .baseline import RuleBaseline


class Recognizer:
    """push(frame) returns a JSON-serializable result, independent of camera or game."""
    def __init__(self, checkpoint=None, *, baseline_config=None, allow_synthetic=False):
        torch.set_num_threads(1)
        if checkpoint is not None:
            self.model, self.config, self.metadata = load_checkpoint(checkpoint, allow_synthetic)
            self.baseline = None
        elif baseline_config is not None:
            self.model, self.config = None, baseline_config
            self.baseline = RuleBaseline(baseline_config)
            self.metadata = {"model_version": "rule-baseline-v1", "synthetic": False}
        else:
            raise ValueError("Provide checkpoint or baseline_config")
        self.preprocessor = CausalPreprocessor(self.config["preprocess"])
        self.filter = DecisionFilter(self.config)

    def push(self, frame):
        start = perf_counter()
        window = self.preprocessor.push(frame)
        raw_phase, score, scores, model_ms = "unknown", None, None, None
        if window.tracking_valid and window.ready:
            begin = perf_counter()
            if self.model is not None:
                x = torch.from_numpy(window.features).unsqueeze(0)
                with torch.inference_mode():
                    probs = self.model(x).softmax(dim=1)[0].tolist()
                model_ms = (perf_counter() - begin) * 1000
                scores = dict(zip(self.config["labels"], probs))
                order = sorted(range(len(probs)), key=lambda i: probs[i], reverse=True)
                score = float(probs[order[0]])
                cfg = self.config["inference"]
                if score >= cfg["min_score"] and score - probs[order[1]] >= cfg["min_margin"]:
                    raw_phase = self.config["labels"][order[0]]
            else:
                raw_phase = self.baseline.predict(window.features)
                model_ms = (perf_counter() - begin) * 1000
        phase, state = self.filter.update(frame["timestamp_s"], window.tracking_valid, window.ready, raw_phase)
        counter = self.filter.counter
        return {"schema_version": 1, "timestamp_s": float(frame["timestamp_s"]),
                "tracking_valid": window.tracking_valid, "tracking_state": state,
                "exercise": self.config["exercise"], "phase": phase, "raw_phase": raw_phase,
                "model_score": score, "class_scores": scores,
                "hold_seconds": round(counter.hold_seconds, 6), "repetitions": counter.repetitions,
                "model_version": self.metadata["model_version"], "synthetic_model": self.metadata.get("synthetic", False),
                "window_valid_fraction": window.valid_fraction,
                "model_inference_ms": model_ms, "recognizer_ms": (perf_counter() - start) * 1000}
