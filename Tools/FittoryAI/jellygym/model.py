from pathlib import Path
import torch
from torch import nn
from .config import validate


class TemporalCNN(nn.Module):
    """Small window classifier. Every input sample is at/before the query time."""
    def __init__(self, channels, classes, hidden=48, dropout=0.15):
        super().__init__()
        self.encoder = nn.Sequential(nn.Conv1d(channels, hidden, 5, padding=2), nn.ReLU(),
                                     nn.Conv1d(hidden, hidden, 3, padding=1), nn.ReLU(),
                                     nn.Conv1d(hidden, hidden, 3, padding=1), nn.ReLU())
        self.head = nn.Sequential(nn.Dropout(dropout), nn.Linear(hidden * 2, classes))

    def forward(self, x):
        z = self.encoder(x)
        return self.head(torch.cat([z.mean(dim=-1), z[:, :, -1]], dim=1))


def build_model(config):
    return TemporalCNN(len(config["preprocess"]["joints"]) * 5, len(config["labels"]), **config["model"])


def save_checkpoint(path, model, config, metadata):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    torch.save({"format_version": 1, "state_dict": {k: v.detach().cpu() for k, v in model.state_dict().items()},
                "config": config, "metadata": metadata}, temp)
    temp.replace(path)


def load_checkpoint(path, allow_synthetic=False):
    payload = torch.load(path, map_location="cpu", weights_only=True)
    if payload.get("format_version") != 1:
        raise ValueError("Unsupported checkpoint")
    config = validate(payload["config"])
    if payload["metadata"].get("synthetic", False) and not allow_synthetic:
        raise ValueError("Synthetic smoke-test weights cannot be used as a real exercise model")
    model = build_model(config)
    model.load_state_dict(payload["state_dict"], strict=True)
    model.eval()
    return model, config, payload["metadata"]
