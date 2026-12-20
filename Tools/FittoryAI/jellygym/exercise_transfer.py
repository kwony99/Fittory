"""Fine-tune the released ST-GCN++ 2D backbone on fixed participant splits.

Run: python -m jellygym.exercise_transfer --device auto
The first eight blocks and all BN running statistics stay frozen. The last two
blocks and new action/quality heads learn from train people only. No test tuning.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import time

import numpy as np
import torch
from torch import nn

from .exercise_model import CLASSES, metrics, load_training_data
from .stgcnpp import ADAPTER, FORMAT, ExerciseSTGCN, adapt_common8
from .storage import digest, write_json

PRETRAINED = "models/external/stgcnpp_ntu60_2d/pretrained.pth"
PRETRAINED_SHA = "86e1e77a7b27dd53c6ccc1600a4cc3c321ec8e04d17f25a41fbbb7896026945a"


def mirror_common8(x):
    xy = x.reshape(-1, 48, 8, 2)[:, :, [1, 0, 3, 2, 5, 4, 7, 6], :].clone()
    xy[..., 0] *= -1
    return xy.reshape(-1, 48, 16)


def load_pretrained(model, path=PRETRAINED):
    if digest(path) != PRETRAINED_SHA:
        raise ValueError("Unexpected upstream checkpoint SHA256")
    saved = torch.load(path, map_location="cpu", weights_only=True)["state_dict"]
    state = {k.removeprefix("backbone."): v for k, v in saved.items() if k.startswith("backbone.")}
    if set(saved) - {"backbone." + k for k in state} != {"cls_head.fc.weight", "cls_head.fc.bias"}:
        raise ValueError("Unexpected upstream head/configuration")
    model.backbone.load_state_dict(state, strict=True)
    return dict(sha256=PRETRAINED_SHA, loaded_backbone_entries=len(state),
                discarded_head=["cls_head.fc.weight", "cls_head.fc.bias"],
                original_classes=60, backbone_strict_load=True)


def loss_for(al, ql, a, q, w, quality_weight=1.):
    loss = (nn.functional.cross_entropy(al, a, reduction="none") * w).mean()
    mask = (a < 2) & (q >= 0)
    if mask.any():
        loss += quality_weight * (nn.functional.binary_cross_entropy_with_logits(ql[mask, a[mask]], q[mask],
                                                               reduction="none") * w[mask]).mean()
    return loss


def train(data="data_external/exercise_v1", output="runs/exercise_stgcnpp_v1", pretrained=PRETRAINED,
          epochs=30, device="auto", batch_size=32, action_priority=False):
    if not 1 <= epochs <= 500 or not 1 <= batch_size <= 128:
        raise ValueError("Invalid training limits")
    torch.manual_seed(42)
    torch.set_num_threads(4)
    rng = np.random.default_rng(42)
    if device == "auto":
        device = "cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu"
    started = time.perf_counter()
    d = load_training_data(data)
    out = Path(output)
    out.mkdir(parents=True, exist_ok=False)
    model = ExerciseSTGCN()
    provenance = load_pretrained(model, pretrained)
    original = {k: v.clone() for k, v in model.backbone.state_dict().items()}
    model.to(device).eval()
    for p in model.backbone.parameters():
        p.requires_grad_(False)
    for block in model.backbone.gcn[8:]:
        for p in block.parameters():
            p.requires_grad_(True)
    x = torch.from_numpy(d["sequences"])
    tr, va = (np.flatnonzero(d["split"] == part) for part in ("train", "val"))
    a, q = torch.tensor(d["action"], dtype=torch.long), torch.tensor(d["quality"], dtype=torch.float32)
    groups = [(str(d["dataset"][i]), str(d["person"][i]), int(a[i]), int(q[i])) for i in tr]
    counts = Counter(groups)
    w = torch.zeros(len(a))
    w[tr] = torch.tensor([1/counts[g] for g in groups])
    w[tr] /= w[tr].mean()
    quality_weight = .25 if action_priority else 1.
    if action_priority:
        # Equal action mass, then equal participant mass within each action.
        # This setting and validation objective are fixed before this run.
        groups = [(int(a[i]), str(d["person"][i])) for i in tr]
        counts = Counter(groups)
        people_per_action = Counter(g[0] for g in counts)
        w[tr] = torch.tensor([1/(counts[g]*people_per_action[g[0]]) for g in groups])
        w[tr] /= w[tr].mean()
    # Cache original and (optionally) reflected train features separately.
    # Test is processed once after checkpoint selection.
    cache = torch.empty(len(x), 256, 25, 17)
    pool = torch.empty(len(x), 256)
    mirror_cache = torch.empty_like(cache) if action_priority else None
    mirror_pool = torch.empty_like(pool) if action_priority else None
    indices = np.concatenate((tr, va))
    with torch.no_grad():
        for start in range(0, len(indices), batch_size):
            ix = indices[start:start+batch_size]
            z = model.backbone.prefix(adapt_common8(x[ix].to(device)))
            cache[ix] = z.cpu()
            pool[ix] = model.backbone.suffix(z).mean((2, 3)).cpu()
            if action_priority:
                # Reflect horizontal coordinates AND exchange left/right joints.
                # TRAIN only; validation and test remain untouched.
                train_ids = ix[d["split"][ix] == "train"]
                if len(train_ids):
                    mirrored = mirror_common8(x[train_ids]).to(device)
                    mz = model.backbone.prefix(adapt_common8(mirrored))
                    mirror_cache[train_ids] = mz.cpu()
                    mirror_pool[train_ids] = model.backbone.suffix(mz).mean((2, 3)).cpu()
            if start % (batch_size*10) == 0:
                print(f"cache {start}/{len(indices)} device={device}", flush=True)
    heads = list(model.action.parameters()) + list(model.quality.parameters())
    optimizer = torch.optim.AdamW(heads, lr=.003, weight_decay=.02)
    # Head warm-up on TRAIN only. No evaluation or selection against test.
    for _ in range(20):
        order = rng.permutation(tr)
        for start in range(0, len(order), 64):
            ix = order[start:start+64]
            z = pool[ix].clone()
            if action_priority:
                mask = rng.random(len(ix)) < .5
                z[mask] = mirror_pool[ix[mask]]
            z = nn.functional.dropout(z.to(device), .2, training=True)
            loss = loss_for(model.action(z), model.quality(z), a[ix].to(device), q[ix].to(device), w[ix].to(device), quality_weight)
            optimizer.zero_grad(); loss.backward(); optimizer.step()
    tail = [p for p in model.backbone.parameters() if p.requires_grad]
    optimizer = torch.optim.AdamW([dict(params=tail, lr=.0001), dict(params=heads, lr=.001)], weight_decay=.02)

    def predict_cached(ix):
        model.eval()
        al, ql = [], []
        with torch.no_grad():
            for start in range(0, len(ix), batch_size):
                ids = ix[start:start+batch_size]
                ap, qp = model.from_prefix(cache[ids].to(device))
                al.append(ap.cpu()); ql.append(qp.cpu())
        return torch.cat(al), torch.cat(ql)

    best, best_key, stale, history = None, (-1., -1., -float("inf")), 0, []
    for epoch in range(1, epochs+1):
        tick = time.perf_counter()
        model.train()
        # Small dataset: preserve all pretrained BN statistics in both cache
        # and trainable blocks; gamma/beta in the trainable tail still learn.
        model.backbone.eval()
        order = rng.permutation(tr)
        for start in range(0, len(order), batch_size):
            ix = order[start:start+batch_size]
            features = cache[ix].clone()
            if action_priority:
                mask = rng.random(len(ix)) < .5
                features[mask] = mirror_cache[ix[mask]]
            al, ql = model.from_prefix(features.to(device))
            loss = loss_for(al, ql, a[ix].to(device), q[ix].to(device), w[ix].to(device), quality_weight)
            optimizer.zero_grad(); loss.backward()
            nn.utils.clip_grad_norm_(tail + heads, 2.)
            optimizer.step()
        al, ql = predict_cached(va)
        val = metrics(d, va, al.softmax(1).numpy(), ql.sigmoid().numpy())
        selection = float(np.mean([val["action_macro_recall"]] +
                                 [v["balanced_accuracy"] for v in val["quality"].values()]))
        recalls = np.diag(val["confusion"])/np.sum(val["confusion"], axis=1)
        if action_priority:
            selection = float(min(recalls))
        key = (selection, val["action_macro_recall"] if action_priority else 0.,
               -float(nn.functional.cross_entropy(al, a[va])))
        history.append(dict(epoch=epoch, selection=selection, validation=val))
        print(f"epoch={epoch} selection={selection:.4f} action={val['action_accuracy']:.4f} seconds={time.perf_counter()-tick:.1f}", flush=True)
        if key > best_key:
            best = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
            best_key, best_epoch, stale = key, epoch, 0
        else:
            stale += 1
        write_json(out / "history.json", history)
        if stale >= (15 if action_priority else 10):
            break
    model.load_state_dict(best)
    model.eval()
    changes = {k: float((best["backbone."+k]-v).abs().max())
               for k, v in original.items() if v.is_floating_point()}
    assert any(v > 0 for k, v in changes.items() if k.startswith("gcn.8."))
    assert all(v == 0 for k, v in changes.items() if not k.startswith(("gcn.8.", "gcn.9.")))
    provenance.update(trainable_backbone_blocks=[8, 9], frozen_backbone_blocks=list(range(8)),
                      changed_backbone_entries=sum(v > 0 for v in changes.values()),
                      largest_backbone_weight_change=max(changes.values()))
    torch.save(dict(format=FORMAT, classes=list(CLASSES), adapter=ADAPTER, state_dict=best,
                    pretrained=provenance), out / "model.pt")
    report = dict(format=FORMAT, adapter=ADAPTER, selected_epoch=best_epoch, epochs_completed=len(history),
                  head_warmup_epochs=20, seed=42, device=device, bitwise_reproducibility_guaranteed=False,
                  action_priority=action_priority, quality_loss_weight=quality_weight,
                  augmentation="train-only horizontal reflection with left/right exchange" if action_priority else "none",
                  training_samples=len(tr), training_people=len(set(d["person"][tr])),
                  training_person_ids=sorted(set(d["person"][tr].tolist())),
                  validation_person_ids=sorted(set(d["person"][va].tolist())),
                  checkpoint_sha256=digest(out / "model.pt"), data_sha256=digest(Path(data) / "sequences.npz"),
                  pretrained=provenance, webcam_accuracy_validated=False, commercial_use_allowed=False,
                  policy=dict(action_min=.7, action_margin=.2, quality_accept=.65, quality_reject=.35),
                  selection=("validation-only minimum class recall; macro recall then action CE tie-break" if action_priority else
                             "validation-only mean(action macro recall, each domain/exercise quality balanced accuracy); action CE tie-break"),
                  test_reused_people=True, elapsed_seconds=time.perf_counter()-started,
                  limitations=["Common 8 of COCO 17 joints; arms/face masked, not reconstructed",
                               "Torso-centered 0.35 scaling differs from upstream image-coordinate normalization",
                               "One person, 100 interpolated frames; no new temporal information from resampling",
                               "NTU action pretraining does not supply exercise quality labels",
                               "Same public participant holdout reused; no webcam deployment validation"])
    predictions = []
    for part in ("val", "test"):
        ix = np.flatnonzero(d["split"] == part)
        if part == "test":
            with torch.no_grad():
                for start in range(0, len(ix), batch_size):
                    ids = ix[start:start+batch_size]
                    cache[ids] = model.backbone.prefix(adapt_common8(x[ids].to(device))).cpu()
        al, ql = predict_cached(ix)
        p, s = al.softmax(1).numpy(), ql.sigmoid().numpy()
        report[part] = metrics(d, ix, p, s)
        for i, ap, qp in zip(ix, p, s):
            predictions.append(dict(sample_id=str(d["sample_id"][i]), person=str(d["person"][i]), split=part,
                                    action=int(a[i]), quality=int(q[i]), action_scores=ap.tolist(), quality_scores=qp.tolist()))
    write_json(out / "evaluation.json", report)
    write_json(out / "predictions.json", predictions)
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data", default="data_external/exercise_v1")
    p.add_argument("--output", default="runs/exercise_stgcnpp_v1")
    p.add_argument("--pretrained", default=PRETRAINED)
    p.add_argument("--epochs", type=int, default=30)
    p.add_argument("--device", choices=("auto", "cpu", "mps", "cuda"), default="auto")
    p.add_argument("--batch-size", type=int, default=32)
    p.add_argument("--action-priority", action="store_true", help="운동 종류 균형/좌우 반전 학습 및 validation 최저 클래스 재현율 우선")
    print(json.dumps(train(**vars(p.parse_args())), indent=2))


if __name__ == "__main__":
    main()
