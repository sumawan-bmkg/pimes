#!/usr/bin/env python3
"""
recompute_mag_metrics.py — Fix GT magnitude class encoding to match training
=============================================================================
Training encodes y_mag = int(label_mag) raw (0,3,4,5), then CrossEntropy
clamps to [0, num_classes-1]. Effective GT class:
    0 -> 0
    3 -> 3
    4 -> 4
    5 -> 4
Model: argmax over 5 logits. Recompute metrics from enriched CSV (no re-inference).
"""

import json
from pathlib import Path
import numpy as np
import pandas as pd

CSV = Path("artifacts/blindtest_2026_opta_fixed/predictions_2026_mag_enriched.csv")
OUT_JSON = Path("artifacts/blindtest_2026_opta_fixed/multitask_mag_metrics_2026.json")

MAG_LABELS = ["M<4.0", "M 4.0-4.5", "M 4.5-5.0", "M 5.0-5.5", "M>=5.5"]
MIDPOINTS = [3.5, 4.25, 4.75, 5.25, 6.0]


def effective_gt_class(raw):
    """Match training-time encoding: y_mag = clamp(int(raw), 0, 4)."""
    if raw == 0:
        return 0
    return int(min(int(raw), 4))


def main():
    df = pd.read_csv(str(CSV))
    print(f"Loaded {len(df)} rows")

    gt_class = np.array([effective_gt_class(r) for r in df["gt_mag_raw"]])
    pred_class = df["pred_mag_class"].to_numpy()

    # Distribution
    print("\n=== GT effective class (clamped) ===")
    for c in range(5):
        n = int((gt_class == c).sum())
        print(f"  class {c} ({MAG_LABELS[c]}): {n} ({n/len(df)*100:.1f}%)")
    print("=== Pred class ===")
    for c in range(5):
        n = int((pred_class == c).sum())
        print(f"  class {c} ({MAG_LABELS[c]}): {n} ({n/len(df)*100:.1f}%)")

    # Accuracy (all)
    acc_all = float((gt_class == pred_class).mean())

    # Confusion matrix
    cm = np.zeros((5, 5), dtype=int)
    for g, p in zip(gt_class, pred_class):
        cm[g, p] += 1

    print(f"\n=== Confusion Matrix (rows=GT, cols=Pred) ===")
    print("       " + "".join(f"C{c:4d}" for c in range(5)))
    for r in range(5):
        row = f"  C{r}  " + "".join(f"{cm[r,c]:4d}" for c in range(5))
        print(row)
    print(f"\nOverall Accuracy (all): {acc_all:.4f}")

    # Per-class recall
    print("=== Per-class recall ===")
    per_class = {}
    for c in range(5):
        total = int(cm[c].sum())
        rec = (cm[c, c] / total) if total else 0.0
        per_class[c] = {"label": MAG_LABELS[c], "n": total, "recall": round(rec, 4)}
        print(f"  {MAG_LABELS[c]}: {cm[c,c]}/{total} = {rec:.4f}")

    # Majority-class baseline accuracy
    maj_cls = int(np.bincount(gt_class).argmax())
    maj_acc = float((gt_class == maj_cls).mean())
    print(f"\nMajority-class baseline (always predict class {maj_cls}): {maj_acc:.4f}")
    print(f"  -> Model acc {acc_all:.4f} vs baseline {maj_acc:.4f}")

    # Macro recall (balanced, average)
    macro_rec = float(np.mean([per_class[c]["recall"] for c in range(5) if per_class[c]["n"] > 0]))

    # Regression proxy via midpoints
    gt_mid = np.array([MIDPOINTS[g] for g in gt_class])
    pr_mid = np.array([MIDPOINTS[p] for p in pred_class])
    mae = float(np.mean(np.abs(gt_mid - pr_mid)))
    rmse = float(np.sqrt(np.mean((gt_mid - pr_mid) ** 2)))

    # Event-only (raw>0)
    ev_mask = df["gt_mag_raw"].to_numpy() > 0
    gt_ev = gt_class[ev_mask]
    pr_ev = pred_class[ev_mask]
    acc_ev = float((gt_ev == pr_ev).mean())
    print(f"\n=== Event-only (N={ev_mask.sum()}):")
    print(f"  Accuracy: {acc_ev:.4f}")
    cm_ev = np.zeros((5, 5), dtype=int)
    for g, p in zip(gt_ev, pr_ev):
        cm_ev[g, p] += 1
    print(f"  Confusion (ev):")
    for r in range(5):
        row = f"    C{r}  " + "".join(f"{cm_ev[r,c]:4d}" for c in range(5))
        print(row)

    # Summary
    summary = {
        "encoding": "training-clamped: gt = clamp(int(raw_mag), 0, 4)",
        "n_total": int(len(df)),
        "n_event": int(ev_mask.sum()),
        "gt_effective_class_distribution": {str(c): int((gt_class == c).sum()) for c in range(5)},
        "pred_class_distribution": {str(c): int((pred_class == c).sum()) for c in range(5)},
        "overall_accuracy": round(acc_all, 4),
        "event_accuracy": round(acc_ev, 4),
        "macro_recall_event_classes": round(macro_rec, 4),
        "majority_class_baseline_accuracy": round(maj_acc, 4),
        "mae_midpoint": round(mae, 4),
        "rmse_midpoint": round(rmse, 4),
        "confusion_matrix_all": cm.tolist(),
        "confusion_matrix_event": cm_ev.tolist(),
        "per_class_labels": MAG_LABELS,
        "per_class_midpoints": MIDPOINTS,
        "per_class_recall": per_class,
        "finding": "Magnitude head collapses to majority class; no discriminative magnitude signal",
    }
    with open(str(OUT_JSON), "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nSaved: {OUT_JSON}")


if __name__ == "__main__":
    main()
