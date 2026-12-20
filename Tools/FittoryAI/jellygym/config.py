import copy
import json
import math
from pathlib import Path


def validate(config):
    c = copy.deepcopy(config)
    labels = c["labels"]
    if len(labels) < 2 or len(set(labels)) != len(labels) or {"unknown", "tracking_lost", "exclude"} & set(labels):
        raise ValueError("labels must be unique training classes, without reserved labels")
    p = c["preprocess"]
    if not p["required_joints"]:
        raise ValueError("At least one required joint is needed")
    if p["version"] != "causal-shoulder-v1":
        raise ValueError("Unsupported preprocessing version")
    if not {11, 12}.issubset(p["joints"]) or not set(p["required_joints"]).issubset(p["joints"]):
        raise ValueError("Shoulders and required joints must be in joints")
    if len(set(p["joints"])) != len(p["joints"]) or any(j < 0 or j > 32 for j in p["joints"]):
        raise ValueError("Invalid joint indices")
    for k in ("fps", "window_seconds", "max_fill_seconds", "max_gap_seconds", "min_shoulder_width"):
        if not math.isfinite(p[k]) or p[k] <= 0:
            raise ValueError(f"Invalid preprocess.{k}")
    for k in ("visibility_threshold", "presence_threshold", "min_valid_fraction"):
        if not 0 <= p[k] <= 1:
            raise ValueError(f"Invalid preprocess.{k}")
    if round(p["fps"] * p["window_seconds"]) < 2:
        raise ValueError("Window needs at least three samples")
    cycle = c["counter"]["cycle"]
    if len(cycle) < 3 or cycle[0] != cycle[-1] or not set(cycle).issubset(labels):
        raise ValueError("Counter cycle must begin and end at same configured label")
    if c["counter"]["hold_label"] not in cycle:
        raise ValueError("hold_label must be in cycle")
    if len(set(cycle[:-1])) != len(cycle) - 1:
        raise ValueError("Counter cycle requires unique intermediate labels")
    optional = c["counter"].get("optional_phases", [])
    if len(set(optional)) != len(optional) or not set(optional).issubset(cycle[1:-1]):
        raise ValueError("Optional counter phases must be unique intermediate phases")
    if c["counter"]["hold_label"] in optional and c["inference"]["min_hold_seconds"] != 0:
        raise ValueError("An optional hold requires min_hold_seconds=0")
    for k in ("min_score", "min_margin"):
        if not 0 <= c["inference"][k] <= 1:
            raise ValueError(f"Invalid inference.{k}")
    for k in ("stable_seconds", "recovery_seconds", "min_hold_seconds"):
        if not math.isfinite(c["inference"][k]) or c["inference"][k] < 0:
            raise ValueError(f"Invalid inference.{k}")
    for k in ("learning_rate", "stride_seconds"):
        if not math.isfinite(c["training"][k]) or c["training"][k] <= 0:
            raise ValueError(f"Invalid training.{k}")
    for k in ("batch_size", "epochs", "patience"):
        if type(c["training"][k]) is not int or c["training"][k] <= 0:
            raise ValueError(f"Invalid training.{k}")
    if type(c["model"]["hidden"]) is not int or c["model"]["hidden"] <= 0 or not 0 <= c["model"]["dropout"] < 1:
        raise ValueError("Invalid model configuration")
    return c


def load_config(path):
    return validate(json.loads(Path(path).read_text(encoding="utf-8")))
