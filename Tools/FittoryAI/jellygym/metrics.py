import numpy as np


def classification_metrics(truth, predictions, labels):
    if len(truth) != len(predictions):
        raise ValueError("Truth/prediction length mismatch")
    columns = labels + ["unknown", "tracking_lost"]
    cm = np.zeros((len(labels), len(columns)), dtype=int)
    for y, p in zip(truth, predictions):
        cm[labels.index(y), columns.index(p)] += 1
    per_class = {}
    for i, label in enumerate(labels):
        tp, support = int(cm[i, i]), int(cm[i].sum())
        predicted = int(cm[:, i].sum())
        precision = tp / predicted if predicted else 0.0
        recall = tp / support if support else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        per_class[label] = {"precision": precision, "recall": recall, "f1": f1, "support": support}
    return {"per_class": per_class, "macro_f1": float(np.mean([m["f1"] for m in per_class.values()])),
            "confusion_matrix": cm.tolist(), "rows_truth": labels, "columns_prediction": columns,
            "samples": len(truth), "missing_truth_classes": [l for l in labels if per_class[l]["support"] == 0],
            "unknown_rate": float(cm[:, -2].sum()/cm.sum()) if cm.sum() else None,
            "tracking_lost_rate": float(cm[:, -1].sum()/cm.sum()) if cm.sum() else None,
            "abstention_rate": float(cm[:, -2:].sum() / cm.sum()) if cm.sum() else None}


def timing_summary(values):
    return {"n": len(values), "mean_ms": float(np.mean(values)) if values else None,
            "p50_ms": float(np.percentile(values, 50)) if values else None,
            "p95_ms": float(np.percentile(values, 95)) if values else None}
