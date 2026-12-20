import csv
import random
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader
from .dataset import WindowDataset
from .model import build_model, save_checkpoint
from .metrics import classification_metrics
from .split import verify_manifest
from .storage import write_json, digest


def train(config, manifest_path, output, allow_synthetic=False):
    from .config import validate
    from .experiment import provenance
    config = validate(config)
    manifest = verify_manifest(manifest_path, config)
    synthetic = any(c.get("synthetic", False) for group in manifest["splits"].values() for c in group)
    if synthetic and not allow_synthetic:
        raise ValueError("Synthetic data requires --allow-synthetic; not a real trained model")
    flags = {bool(c.get("synthetic", False)) for group in manifest["splits"].values() for c in group}
    if len(flags) > 1:
        raise ValueError("Do not mix synthetic fixtures and real data")
    cfg = config["training"]
    if min(cfg["learning_rate"], cfg["batch_size"], cfg["epochs"], cfg["patience"], cfg["stride_seconds"]) <= 0:
        raise ValueError("Training settings must be positive")
    random.seed(cfg["seed"])
    np.random.seed(cfg["seed"])
    torch.manual_seed(cfg["seed"])
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    datasets = {name: WindowDataset(manifest, name, config) for name in ("train", "val")}
    if any(len(ds) == 0 for ds in datasets.values()):
        raise ValueError("No usable train/val windows; inspect labels, tracking, and window length")
    counts = np.array([datasets["train"].counts[label] for label in config["labels"]])
    if (counts == 0).any():
        raise ValueError(f"Training data missing classes: {datasets['train'].counts}")
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    balance = {name: {"windows": len(ds), "counts": dict(ds.counts), "skipped": dict(ds.skipped)} for name, ds in datasets.items()}
    write_json(output / "class_balance.json", balance)
    write_json(output / "config.json", config)
    write_json(output / "provenance.json", provenance(config))
    write_json(output / "split_manifest.json", manifest)
    print("Class balance:", balance, flush=True)
    model = build_model(config)
    optimizer = torch.optim.AdamW(model.parameters(), lr=cfg["learning_rate"])
    weights = torch.tensor(counts.sum() / (len(counts) * counts), dtype=torch.float32) if cfg["class_weighting"] else None
    criterion = nn.CrossEntropyLoss(weight=weights)
    loaders = {name: DataLoader(ds, batch_size=cfg["batch_size"], shuffle=name == "train", num_workers=0) for name, ds in datasets.items()}
    best, stale = -1.0, 0
    version = "jellygym-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    metadata = {**provenance(config), "model_version": version, "synthetic": synthetic, "exercise": config["exercise"],
                "split_sha256": digest(manifest_path), "split_mode": manifest["mode"], "evaluation_claim": manifest["claim"],
                "torch_version": str(torch.__version__), "device": "cpu", "selection": "validation macro-F1, no test selection"}
    with (output / "training.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["epoch", "train_loss", "val_loss", "val_macro_f1", "learning_rate"])
        writer.writeheader()
        for epoch in range(1, cfg["epochs"] + 1):
            losses, val_metrics = {}, None
            for name, loader in loaders.items():
                model.train(name == "train")
                total, seen, ys, ps = 0, 0, [], []
                with torch.set_grad_enabled(name == "train"):
                    for x, y in loader:
                        logits = model(x)
                        loss = criterion(logits, y)
                        if name == "train":
                            optimizer.zero_grad()
                            loss.backward()
                            nn.utils.clip_grad_norm_(model.parameters(), 5.0)
                            optimizer.step()
                        total += float(loss.detach()) * len(y)
                        seen += len(y)
                        ys.extend(config["labels"][i] for i in y.tolist())
                        ps.extend(config["labels"][i] for i in logits.argmax(1).tolist())
                losses[name] = total / seen
                if name == "val":
                    val_metrics = classification_metrics(ys, ps, config["labels"])
            score = val_metrics["macro_f1"]
            row = {"epoch": epoch, "train_loss": losses["train"], "val_loss": losses["val"], "val_macro_f1": score, "learning_rate": cfg["learning_rate"]}
            writer.writerow(row)
            f.flush()
            print(row, flush=True)
            if score > best + 1e-8:
                best, stale = score, 0
                save_checkpoint(output / "best.pt", model, config, {**metadata, "epoch": epoch, "best_val_macro_f1": best})
                write_json(output / "best_validation.json", val_metrics)
            else:
                stale += 1
            if stale >= cfg["patience"]:
                break
    write_json(output / "training_summary.json", {**metadata, "epochs_completed": epoch, "best_val_macro_f1": best, "stopped_early": epoch < cfg["epochs"]})
    return output / "best.pt"
