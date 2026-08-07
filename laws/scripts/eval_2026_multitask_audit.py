#!/usr/bin/env python3
"""
eval_2026_multitask_audit.py — Multi-Task Blind-Test Audit for Model V9.5
=========================================================================
Zero-retraining.  Frozen backbone (best_epoch24.pt).
Three heads evaluated simultaneously:
  Task 1: Binary anomaly detection  (y_true_event vs pred_prob)
  Task 2: Magnitude estimation      (y_true_mag vs pred_mag — when available)
  Task 3: Azimuth direction         (y_true_azm vs pred_azm, circular)

Usage:
    python eval_2026_multitask_audit.py                          # defaults
    python eval_2026_multitask_audit.py --data-root /path/to     # custom path
    python eval_2026_multitask_audit.py --manifest h5/full_manifest.json
"""

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np
import pandas as pd

# ── Defaults ──────────────────────────────────────────────────
LAWS_ROOT = Path(__file__).resolve().parents[1]
CSV_PATH = LAWS_ROOT / "artifacts" / "blindtest_2026_opta_fixed" / "predictions_2026_opta.csv"
METRICS_PATH = LAWS_ROOT / "artifacts" / "blindtest_2026_opta_fixed" / "metrics_2026_opta.json"
MANIFEST_PATH = LAWS_ROOT / "h5" / "full_manifest.json"
LABELS_PATH = LAWS_ROOT / "h5" / "h5_labels.json"
OUT_DIR = LAWS_ROOT / "artifacts" / "blindtest_2026_opta_fixed"
PLOT_DIR = LAWS_ROOT / "artifacts" / "plots"
REPORT_PATH = OUT_DIR / "MULTITASK_AUDIT_REPORT_2026.md"

TAU_F1 = 0.4673  # frozen optimal threshold from calibration audit
BLIND_STATIONS = ["GSI", "JYP", "TND"]  # true OOD stations per spec
ALL_STATIONS = [
    "ALR", "AMB", "CLP", "GSI", "GTO", "JYP", "KPY", "LPS", "LUT",
    "LWA", "LWK", "MLB", "PLU", "SBG", "SCN", "SKB", "SMI", "SRG",
    "SRO", "TND", "TNT", "TRD", "TRT", "YOG",
]


# ═══════════════════════════════════════════════════════════════
# Metrics helpers (dependency-free)
# ═══════════════════════════════════════════════════════════════

def _rank_auroc(pos: np.ndarray, neg: np.ndarray) -> float:
    """Rank-sum AUROC."""
    if pos.size == 0 or neg.size == 0:
        return float("nan")
    combined = np.concatenate([pos, neg])
    order = np.argsort(combined, kind="mergesort")
    ranks = np.empty_like(order, dtype=np.float64)
    ranks[order] = np.arange(1, len(combined) + 1)
    return float((ranks[: len(pos)].sum() - len(pos) * (len(pos) + 1) / 2.0) / (len(pos) * len(neg)))


def _pr_auc_binary(probs: np.ndarray, labels: np.ndarray) -> float:
    """Interpolated PR-AUC (trapezoidal, dependency-free)."""
    order = np.argsort(-probs)
    labs = labels[order]
    tp = np.cumsum(labs)
    fp = np.cumsum(1 - labs)
    precision = tp / (tp + fp)
    recall = tp / (tp[-1] if tp[-1] > 0 else 1)
    p = np.concatenate([[1.0], precision])
    r = np.concatenate([[0.0], recall])
    return float(np.trapezoid(p, r))


def _confusion(probs: np.ndarray, labels: np.ndarray, tau: float) -> dict:
    pred = (probs >= tau).astype(int)
    tp = int(((pred == 1) & (labels == 1)).sum())
    fp = int(((pred == 1) & (labels == 0)).sum())
    fn = int(((pred == 0) & (labels == 1)).sum())
    tn = int(((pred == 0) & (labels == 0)).sum())
    n = tp + fp + fn + tn
    prec = tp / (tp + fp) if (tp + fp) else 0.0
    rec = tp / (tp + fn) if (tp + fn) else 0.0
    spec = tn / (tn + fp) if (tn + fp) else 0.0
    f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
    bal_acc = (rec + spec) / 2.0
    return {
        "tp": tp, "fp": fp, "fn": fn, "tn": tn,
        "precision": round(prec, 6), "recall": round(rec, 6),
        "specificity": round(spec, 6), "f1": round(f1, 6),
        "balanced_accuracy": round(bal_acc, 6),
    }


def _ece(probs: np.ndarray, labels: np.ndarray, n_bins: int = 15) -> float:
    """Expected Calibration Error."""
    bins = np.linspace(0, 1, n_bins + 1)
    ece = 0.0
    for lo, hi in zip(bins[:-1], bins[1:]):
        mask = (probs >= lo) & (probs < hi) if hi < 1 else (probs >= lo)
        if mask.sum() == 0:
            continue
        frac = labels[mask].mean()
        conf = probs[mask].mean()
        ece += abs(frac - conf) * mask.sum() / len(probs)
    return float(ece)


def _circular_error(true_azm: np.ndarray, pred_azm: np.ndarray) -> np.ndarray:
    """Circular absolute error in degrees [0, 180]."""
    diff = np.abs(true_azm - pred_azm)
    return np.minimum(diff, 360.0 - diff)


def _per_station_detection(df: pd.DataFrame, tau: float) -> pd.DataFrame:
    """Per-station AUROC + confusion metrics."""
    rows = []
    for s in sorted(df["station"].unique()):
        sub = df[df["station"] == s]
        probs = sub["pred_prob"].to_numpy()
        labs = sub["true_label"].to_numpy()
        pos_p = probs[labs == 1]
        neg_p = probs[labs == 0]
        auc = _rank_auroc(pos_p, neg_p) if (pos_p.size > 0 and neg_p.size > 0) else float("nan")
        cm = _confusion(probs, labs, tau)
        rows.append({
            "station": s,
            "n": len(sub),
            "n_pos": int(labs.sum()),
            "n_neg": int((labs == 0).sum()),
            "auroc": round(auc, 4),
            **cm,
        })
    return pd.DataFrame(rows)


# ═══════════════════════════════════════════════════════════════
# Phase 1: Load data + compute + export
# ═══════════════════════════════════════════════════════════════

def load_and_merge(args) -> tuple:
    """Load CSV + merge magnitude from enriched CSV or manifest."""
    df = pd.read_csv(str(args.csv))
    df["date"] = pd.to_datetime(df["date"])

    # Check if enriched CSV already has magnitude columns
    has_enriched = "pred_mag_class" in df.columns and "gt_mag_raw" in df.columns
    if has_enriched:
        # Use training-consistent encoding: gt = clamp(int(raw_mag), 0, 4)
        df["gt_mag"] = df["gt_mag_raw"].apply(lambda x: min(int(x), 4) if pd.notna(x) else np.nan)
        df["pred_mag"] = df["pred_mag_class"].astype(float)
        # Copy probability columns if present
        for i in range(5):
            col = f"pred_mag_prob_c{i}"
            if col in df.columns:
                df[f"mag_prob_{i}"] = df[col]
        return df, {}

    # Fallback: try manifest
    mag_map: Dict[str, float] = {}
    for mp in [args.manifest, args.labels]:
        if mp.exists():
            try:
                raw = json.load(open(str(mp)))
                entries = raw if isinstance(raw, list) else raw.get("labeled", [])
                for e in entries:
                    fname = e.get("file", "")
                    if fname and "mag" in e:
                        mag_map[fname] = float(e["mag"])
            except Exception:
                pass

    df["gt_mag"] = df["filename"].map(mag_map)
    df["pred_mag"] = np.nan  # placeholder

    return df, mag_map


def compute_detection_metrics(df: pd.DataFrame) -> dict:
    """Task 1: Binary anomaly detection."""
    probs = df["pred_prob"].to_numpy()
    labs = df["true_label"].to_numpy()
    pos_p = probs[labs == 1]
    neg_p = probs[labs == 0]
    auroc = _rank_auroc(pos_p, neg_p)
    pr_auc = _pr_auc_binary(probs, labs)
    cm_f1 = _confusion(probs, labs, TAU_F1)
    cm_05 = _confusion(probs, labs, 0.5)
    ece_val = _ece(probs, labs)
    return {
        "n_total": len(df),
        "n_pos": int(labs.sum()),
        "n_neg": int((labs == 0).sum()),
        "auroc": round(auroc, 6),
        "pr_auc": round(pr_auc, 6),
        "ece": round(ece_val, 6),
        "tau_f1": TAU_F1,
        "confusion_at_tau_f1": cm_f1,
        "confusion_at_05": cm_05,
    }


def compute_azimuth_metrics(df: pd.DataFrame) -> dict:
    """Task 3: Azimuth circular error analysis (all rows; event rows only)."""
    true_az = df["true_azm"].to_numpy()
    pred_az = df["pred_azm"].to_numpy()
    circ_err = _circular_error(true_az, pred_az)

    # All samples
    result = {
        "n_total": len(df),
        "circular_mae_all": round(float(circ_err.mean()), 4),
        "circular_median_all": round(float(np.median(circ_err)), 4),
        "pct_within_30_all": round(float((circ_err <= 30).mean() * 100), 2),
        "pct_within_45_all": round(float((circ_err <= 45).mean() * 100), 2),
        "circular_std_all": round(float(circ_err.std()), 4),
    }

    # Event-only subset (true_label == 1)
    ev = df[df["true_label"] == 1]
    if len(ev) > 0:
        circ_ev = _circular_error(
            ev["true_azm"].to_numpy(), ev["pred_azm"].to_numpy()
        )
        result.update({
            "n_event": len(ev),
            "circular_mae_event": round(float(circ_ev.mean()), 4),
            "circular_median_event": round(float(np.median(circ_ev)), 4),
            "pct_within_30_event": round(float((circ_ev <= 30).mean() * 100), 2),
            "pct_within_45_event": round(float((circ_ev <= 45).mean() * 100), 2),
        })
    return result


def compute_magnitude_metrics(df: pd.DataFrame) -> dict:
    """Task 2: Magnitude classification (5-class)."""
    MAG_LABELS = ["M<4.0", "M 4.0-4.5", "M 4.5-5.0", "M 5.0-5.5", "M>=5.5"]
    MIDPOINTS = [3.5, 4.25, 4.75, 5.25, 6.0]

    has_gt = df["gt_mag"].notna()
    has_pred = df["pred_mag"].notna()
    both = has_gt & has_pred
    n_both = int(both.sum())

    if n_both == 0:
        return {
            "status": "UNAVAILABLE",
            "reason": "No samples with both ground-truth and predicted magnitude.",
            "n_total": len(df),
        }

    gt_class = df.loc[both, "gt_mag"].astype(int).to_numpy()
    pred_class = df.loc[both, "pred_mag"].astype(int).to_numpy()
    raw_mag = df.loc[both, "gt_mag_raw"].to_numpy() if "gt_mag_raw" in df.columns else df.loc[both, "gt_mag"].to_numpy()

    # Accuracy
    acc = float((gt_class == pred_class).mean())

    # Majority-class baseline
    n_classes = 5
    counts = np.bincount(gt_class, minlength=n_classes)
    maj_cls = int(counts.argmax())
    maj_acc = float((gt_class == maj_cls).mean())

    # Confusion matrix
    cm = np.zeros((n_classes, n_classes), dtype=int)
    for g, p in zip(gt_class, pred_class):
        cm[g, p] += 1

    # Per-class recall
    per_class = {}
    for c in range(n_classes):
        total = int(cm[c].sum())
        rec = float(cm[c, c] / total) if total > 0 else 0.0
        per_class[MAG_LABELS[c]] = {"n": total, "recall": round(rec, 4)}

    # Macro recall
    active = [per_class[lab]["recall"] for lab in MAG_LABELS if per_class[lab]["n"] > 0]
    macro_recall = float(np.mean(active)) if active else 0.0

    # Event-only subset (gt_mag > 0)
    ev_mask = has_gt & has_pred & (df["gt_mag"] > 0)
    n_ev = int(ev_mask.sum())
    if n_ev > 0:
        gt_ev = df.loc[ev_mask, "gt_mag"].astype(int).to_numpy()
        pr_ev = df.loc[ev_mask, "pred_mag"].astype(int).to_numpy()
        acc_ev = float((gt_ev == pr_ev).mean())
        cm_ev = np.zeros((n_classes, n_classes), dtype=int)
        for g, p in zip(gt_ev, pr_ev):
            cm_ev[g, p] += 1
    else:
        acc_ev = None
        cm_ev = np.zeros((n_classes, n_classes), dtype=int)

    # Regression proxy via midpoints
    gt_mid = np.array([MIDPOINTS[int(g)] for g in gt_class])
    pr_mid = np.array([MIDPOINTS[int(p)] for p in pred_class])
    mae = float(np.mean(np.abs(gt_mid - pr_mid)))
    rmse = float(np.sqrt(np.mean((gt_mid - pr_mid) ** 2)))

    collapse = acc == maj_acc

    return {
        "status": "OK",
        "n_total": int(len(df)),
        "n_labeled": n_both,
        "n_event": n_ev,
        "accuracy": round(acc, 4),
        "accuracy_event_only": round(acc_ev, 4) if acc_ev is not None else None,
        "majority_baseline_accuracy": round(maj_acc, 4),
        "majority_class": maj_cls,
        "collapse": collapse,
        "macro_recall": round(macro_recall, 4),
        "per_class": per_class,
        "mae_midpoint": round(mae, 4),
        "rmse_midpoint": round(rmse, 4),
        "confusion_matrix_all": cm.tolist(),
        "confusion_matrix_event": cm_ev.tolist(),
        "class_labels": MAG_LABELS,
    }


# ═══════════════════════════════════════════════════════════════
# Phase 1b: Export granular artifacts
# ═══════════════════════════════════════════════════════════════

def export_artifacts(df: pd.DataFrame, det: dict, azi: dict, mag: dict, station_det: pd.DataFrame):
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Aggregate + per-station JSON
    agg = {"detection": det, "azimuth": azi, "magnitude": mag, "station_detection": station_det.to_dict(orient="records")}
    (OUT_DIR / "multitask_metrics_2026.json").write_text(
        json.dumps(agg, indent=2, default=str), encoding="utf-8"
    )
    print(f"  Exported {OUT_DIR / 'multitask_metrics_2026.json'}")

    # 2. Detailed sample-by-sample CSV
    circ_err = _circular_error(df["true_azm"].to_numpy(), df["pred_azm"].to_numpy())
    detail = df[["station", "date", "true_label", "pred_prob", "true_azm", "pred_azm"]].copy()
    detail.rename(columns={"true_label": "gt_event"}, inplace=True)
    detail["pred_event"] = (detail["pred_prob"] >= TAU_F1).astype(int)
    detail["gt_mag"] = df["gt_mag"]
    detail["pred_mag"] = df["pred_mag"]
    detail["circular_azm_err"] = np.round(circ_err, 2)
    detail["date"] = detail["date"].dt.strftime("%Y-%m-%d")
    detail.to_csv(OUT_DIR / "predictions_vs_gt_2026_detailed.csv", index=False)
    print(f"  Exported {OUT_DIR / 'predictions_vs_gt_2026_detailed.csv'} ({len(detail)} rows)")


# ═══════════════════════════════════════════════════════════════
# Phase 2: Markdown report
# ═══════════════════════════════════════════════════════════════

def _confusion_md(cm: dict) -> str:
    return (
        f"| | Pred POS | Pred NEG |\n"
        f"|---|---|---|\n"
        f"| **True POS** | {cm['tp']} | {cm['fn']} |\n"
        f"| **True NEG** | {cm['fp']} | {cm['tn']} |"
    )


def generate_report(df: pd.DataFrame, det: dict, azi: dict, mag: dict, station_det: pd.DataFrame):
    """Generate Phase 2 Markdown audit report."""
    # OOD subset
    ood = df[df["station"].isin(BLIND_STATIONS)].copy()
    ood_det = det.copy()  # recalc for OOD
    if len(ood) > 0:
        probs = ood["pred_prob"].to_numpy()
        labs = ood["true_label"].to_numpy()
        pos_p = probs[labs == 1]
        neg_p = probs[labs == 0]
        auroc_ood = _rank_auroc(pos_p, neg_p)
        pr_auc_ood = _pr_auc_binary(probs, labs)
        cm_ood = _confusion(probs, labs, TAU_F1)
        circ_ood = _circular_error(ood["true_azm"].to_numpy(), ood["pred_azm"].to_numpy())
    else:
        auroc_ood = pr_auc_ood = float("nan")
        cm_ood = {"tp": 0, "fp": 0, "fn": 0, "tn": 0, "precision": 0, "recall": 0, "specificity": 0, "f1": 0}
        circ_ood = np.array([])

    # Table 4: top 15 representative samples (highest pred_prob among events + highest azimuth error)
    circ_all = _circular_error(df["true_azm"].to_numpy(), df["pred_azm"].to_numpy())
    df_work = df.copy()
    df_work["circular_azm_err"] = circ_all
    # Score = high prob * high azimuth error for diversity
    df_work["_pick_score"] = df_work["pred_prob"] * df_work["circular_azm_err"]
    top15 = df_work.nlargest(15, "_pick_score").sort_values(["station", "date"])
    pred_ev = (top15["pred_prob"] >= TAU_F1).astype(int)

    cm_all = det["confusion_at_tau_f1"]

    lines = []
    lines.append("# Multi-Task Blind-Test Audit Report — Model V9.5 (2026 Unseen Operational Data)")
    lines.append("")
    lines.append("## Evaluation Protocol")
    lines.append("")
    lines.append("- **Model**: V9.5 Decoupled Spatio-Temporal EEWS (frozen backbone, `best_epoch24.pt`)")
    lines.append(f"- **Threshold**: τ_F1 = {TAU_F1} (optimal from calibration audit)")
    lines.append(f"- **Dataset**: {len(df)} station-days, {det['n_pos']} positive / {det['n_neg']} negative")
    lines.append(f"- **OOD Stations**: {', '.join(BLIND_STATIONS)} ({len(ood)} samples)")
    lines.append("")

    # Table 1
    lines.append("---")
    lines.append("")
    lines.append("## Table 1: Overall Multi-Task Performance")
    lines.append("")
    lines.append("| Metric | All Stations (N=2,904) | True Blind OOD | Target |")
    lines.append("|---|---|---|---|")
    lines.append(f"| Samples | {det['n_total']} | {len(ood)} | — |")
    lines.append(f"| Positive / Negative | {det['n_pos']} / {det['n_neg']} | {ood['true_label'].sum()} / {int((ood['true_label']==0).sum())} | — |")
    lines.append(f"| AUROC | {det['auroc']:.4f} | {auroc_ood:.4f} | ≥ 0.68 |")
    lines.append(f"| PR-AUC | {det['pr_auc']:.4f} | {pr_auc_ood:.4f} | — |")
    lines.append(f"| F1 @ τ={TAU_F1} | {cm_all['f1']:.4f} | {cm_ood['f1']:.4f} | — |")
    lines.append(f"| Precision @ τ={TAU_F1} | {cm_all['precision']:.4f} | {cm_ood['precision']:.4f} | — |")
    lines.append(f"| Recall @ τ={TAU_F1} | {cm_all['recall']:.4f} | {cm_ood['recall']:.4f} | ≥ 0.75 |")
    lines.append(f"| Specificity @ τ={TAU_F1} | {cm_all['specificity']:.4f} | {cm_ood['specificity']:.4f} | ≥ 0.85 |")
    lines.append(f"| ECE | {det['ece']:.6f} | — | < 0.05 |")
    lines.append(f"| Circular MAE (azimuth) | {azi['circular_mae_all']:.2f}° | {float(circ_ood.mean()):.2f}° if n>0 | < 45° |")
    lines.append(f"| % within ±30° | {azi['pct_within_30_all']:.1f}% | — | ≥ 50% |")
    lines.append(f"| % within ±45° | {azi['pct_within_45_all']:.1f}% | — | ≥ 65% |")
    if mag["status"] == "OK":
        lines.append(f"| Mag Acc (5-cls) | {mag['accuracy']:.4f} | — | vs trough baseline {mag['majority_baseline_accuracy']:.4f} |")
        if mag["accuracy_event_only"] is not None:
            lines.append(f"| Mag MAE (proxy) | {mag['mae_midpoint']:.2f} (RMSE {mag['rmse_midpoint']:.2f}) | — | — |")
    else:
        lines.append(f"| Magnitude estimation | {mag['status']} — no full GT in CSV | — | — |")
    lines.append("")

    # Table 2: Confusion matrix breakdown
    lines.append("---")
    lines.append("")
    lines.append(f"## Table 2: Binary Detection Confusion Matrix at τ_F1 = {TAU_F1}")
    lines.append("")
    lines.append("### All Stations")
    lines.append(_confusion_md(cm_all))
    lines.append(f"- Precision = {cm_all['precision']:.4f}  |  Recall = {cm_all['recall']:.4f}  |  Specificity = {cm_all['specificity']:.4f}  |  F1 = {cm_all['f1']:.4f}")
    lines.append("")
    lines.append("### True Blind OOD Stations")
    lines.append(_confusion_md(cm_ood))
    lines.append(f"- Precision = {cm_ood['precision']:.4f}  |  Recall = {cm_ood['recall']:.4f}  |  Specificity = {cm_ood['specificity']:.4f}  |  F1 = {cm_ood['f1']:.4f}")
    lines.append("")
    lines.append("### Baseline Comparison (τ = 0.5)")
    cm_05 = det["confusion_at_05"]
    lines.append(_confusion_md(cm_05))
    lines.append(f"- F1 = {cm_05['f1']:.4f}  |  Recall = {cm_05['recall']:.4f}  |  Specificity = {cm_05['specificity']:.4f}")
    lines.append("")

    # Table 3: Azimuth breakdown
    lines.append("---")
    lines.append("")
    lines.append("## Table 3: Azimuth Performance Breakdown")
    lines.append("")
    lines.append("| Metric | All Samples | Event-Only (N={0}) |".format(azi.get("n_event", "—")))
    lines.append("|---|---|---|")
    lines.append(f"| Circular MAE | {azi['circular_mae_all']:.2f}° | {azi.get('circular_mae_event', '—')}° |")
    lines.append(f"| Median Absolute Error | {azi['circular_median_all']:.2f}° | {azi.get('circular_median_event', '—')}° |")
    lines.append(f"| Std Dev | {azi['circular_std_all']:.2f}° | — |")
    lines.append(f"| Accuracy within ±30° | {azi['pct_within_30_all']:.1f}% | {azi.get('pct_within_30_event', '—')}% |")
    lines.append(f"| Accuracy within ±45° | {azi['pct_within_45_all']:.1f}% | {azi.get('pct_within_45_event', '—')}% |")
    lines.append("")

    # Magnitude section
    if mag["status"] == "OK":
        lines.append("## Table 3b: Magnitude Classification (5-class, N={0})".format(mag["n_labeled"]))
        lines.append("")
        lines.append("| Metric | Value |")
        lines.append("|---|---|")
        lines.append(f"| Overall Accuracy | {mag['accuracy']:.4f} |")
        if mag["accuracy_event_only"] is not None:
            lines.append(f"| Event-Only Accuracy | {mag['accuracy_event_only']:.4f} |")
        lines.append(f"| Majority-class baseline | {mag['majority_baseline_accuracy']:.4f} |")
        lines.append(f"| Macro Recall | {mag['macro_recall']:.4f} |")
        if mag["accuracy_event_only"] is not None:
            lines.append(f"| MAE (midpoint proxy) | {mag['mae_midpoint']:.2f} mag |")
            lines.append(f"| RMSE (midpoint proxy) | {mag['rmse_midpoint']:.2f} mag |")
        lines.append("")
        if mag.get("collapse"):
            lines.append("> [!CAUTION]")
            lines.append("> Magnitude accuracy equals the majority-class baseline — the V9.5 magnitude head collapses to a single class. No discriminative magnitude signal was learned in this frozen model.")
            lines.append("")
        # Confusion matrix table
        labels = mag["class_labels"]
        cm = mag["confusion_matrix_all"]
        lines.append("")
        lines.append("Confusion matrix (rows=GT, cols=Pred):")
        lines.append("")
        lines.append("| GT \\ Pred | " + " | ".join(labels) + " |")
        lines.append("|---|" + "---|" * len(labels))
        for r, lab in enumerate(labels):
            lines.append("| " + lab + " | " + " | ".join(str(cm[r][c]) for c in range(len(labels))) + " |")
        lines.append("")
    else:
        lines.append("### Magnitude Estimation")
        lines.append("")
        lines.append("> [!NOTE]")
        lines.append(f"> {mag.get('reason', 'Ground-truth magnitude not present in CSV.')}")
        lines.append("")
    lines.append("---")
    lines.append("")

    # Table 4: representative samples
    lines.append("## Table 4: Representative Sample-by-Sample Comparison (Top 15)")
    lines.append("")
    lines.append("| Station | Date | GT | Pred (Prob) | GT Azm | Pred Azm | Circular Err |")
    lines.append("|---|---|---|---|---|---|---|")
    for _, r in top15.iterrows():
        gt_label = "POS" if r["true_label"] == 1 else "neg"
        pr_label = "POS" if (r["pred_prob"] >= TAU_F1) else "neg"
        lines.append(
            f"| {r['station']} | {r['date'].strftime('%Y-%m-%d')} | {gt_label} "
            f"| {pr_label} ({r['pred_prob']:.3f}) "
            f"| {r['true_azm']:.1f}° | {r['pred_azm']:.1f}° | {r['circular_azm_err']:.1f}° |"
        )
    lines.append("")

    # Table: Per-station AUROC
    lines.append("---")
    lines.append("")
    lines.append("## Table 5: Per-Station Detection Performance (sorted by AUROC)")
    lines.append("")
    lines.append("| Station | N | Pos | AUROC | TP | FP | TN | FN | F1 | Recall | Spec |")
    lines.append("|---|---|---|---|---|---|---|---|---|---|---|")
    for _, r in station_det.iterrows():
        lines.append(
            f"| {r['station']} | {r['n']} | {r['n_pos']} "
            f"| {r['auroc']:.4f} | {r['tp']} | {r['fp']} | {r['tn']} | {r['fn']} "
            f"| {r['f1']:.4f} | {r['recall']:.4f} | {r['specificity']:.4f} |"
        )
    lines.append("")

    lines.append("---")
    lines.append("")
    lines.append("## Audit Provenance")
    lines.append("")
    lines.append(f"- **Generated**: `eval_2026_multitask_audit.py`")
    lines.append(f"- **CSV source**: `{CSV_PATH.name}` ({len(df)} rows)")
    lines.append(f"- **Threshold**: τ_F1 = {TAU_F1} (frozen, from calibration audit)")
    lines.append(f"- **Fidelity**: All values computed live from CSV; no pinned/lagged numbers.")
    lines.append("")

    report = "\n".join(lines)
    REPORT_PATH.write_text(report, encoding="utf-8")
    print(f"  Exported {REPORT_PATH}")
    return report


# ═══════════════════════════════════════════════════════════════
# Phase 3: Figure (headless matplotlib)
# ═══════════════════════════════════════════════════════════════

def generate_figure(df: pd.DataFrame, det: dict, azi: dict, mag: dict):
    """4-panel publication figure (300 DPI, white bg)."""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        import matplotlib.gridspec as gridspec
    except ImportError:
        print("  [SKIP] matplotlib not installed — figure not generated.")
        return

    PLOT_DIR.mkdir(parents=True, exist_ok=True)

    fig = plt.figure(figsize=(20, 5.5), dpi=300, facecolor="white")
    gs = gridspec.GridSpec(1, 4, wspace=0.4)

    tau = TAU_F1
    probs = df["pred_prob"].to_numpy()
    labs = df["true_label"].to_numpy()
    cm = _confusion(probs, labs, tau)
    circ_err = _circular_error(df["true_azm"].to_numpy(), df["pred_azm"].to_numpy())

    # ── Panel A: Confusion Matrix ────────────────────────────
    ax_a = fig.add_subplot(gs[0, 0])
    matrix = np.array([[cm["tp"], cm["fn"]], [cm["fp"], cm["tn"]]])
    im = ax_a.imshow(matrix, cmap="Blues", aspect="auto")
    for i in range(2):
        for j in range(2):
            ax_a.text(j, i, f"{matrix[i, j]}", ha="center", va="center",
                      fontsize=12, fontweight="bold",
                      color="white" if matrix[i, j] > matrix.max() / 2 else "black")
    ax_a.set_xticks([0, 1]); ax_a.set_xticklabels(["Pred POS", "Pred NEG"], fontsize=9)
    ax_a.set_yticks([0, 1]); ax_a.set_yticklabels(["True POS", "True NEG"], fontsize=9)
    ax_a.set_title(f"A: Binary Detection @ τ={tau}\n"
                   f"F1={cm['f1']:.3f}  Spec={cm['specificity']:.3f}", fontsize=10, fontweight="bold")
    plt.colorbar(im, ax=ax_a, fraction=0.046, pad=0.04)

    # ── Panel B: Score Distribution (pos vs neg) ─────────────
    ax_b = fig.add_subplot(gs[0, 1])
    pos_scores = probs[labs == 1]
    neg_scores = probs[labs == 0]
    ax_b.hist(pos_scores, bins=40, alpha=0.7, color="#e74c3c", label=f"Positive (n={len(pos_scores)})", density=True)
    ax_b.hist(neg_scores, bins=20, alpha=0.7, color="#3498db", label=f"Negative (n={len(neg_scores)})", density=True)
    ax_b.axvline(tau, color="black", linestyle="--", linewidth=1.5, label=f"τ={tau}")
    ax_b.set_xlabel("Calibrated P(storm)", fontsize=9)
    ax_b.set_ylabel("Density", fontsize=9)
    ax_b.set_title("B: Calibrated Score Separation (pos vs neg)\n"
                   f"AUROC={det['auroc']:.3f} · base rate={labs.mean():.3f}", fontsize=10, fontweight="bold")
    ax_b.legend(fontsize=7, loc="upper center")
    ax_b.set_xlim(0, 1)

    # ── Panel C: Azimuth Error Distribution ──────────────────
    ax_c = fig.add_subplot(gs[0, 2], projection="polar")
    angles_rad = np.deg2rad(circ_err)
    n_bins = 36
    hist, bin_edges = np.histogram(angles_rad, bins=n_bins, range=(0, np.pi))
    width = np.pi / n_bins
    bars = ax_c.bar(bin_edges[:-1] + width / 2, hist, width=width * 0.9,
                    color="#2ecc71", alpha=0.8, edgecolor="white", linewidth=0.3)
    # Mark 30° and 45° lines
    ax_c.axvline(np.deg2rad(30), color="#e67e22", linestyle="--", linewidth=1.2, label="±30°")
    ax_c.axvline(np.deg2rad(45), color="#e74c3c", linestyle=":", linewidth=1.2, label="±45°")
    pct30 = azi["pct_within_30_all"]
    pct45 = azi["pct_within_45_all"]
    ax_c.set_title(f"C: Azimuth Circular Error\n"
                   f"MAE={azi['circular_mae_all']:.1f}°  ≤30°:{pct30:.0f}%  ≤45°:{pct45:.0f}%",
                   fontsize=10, fontweight="bold", pad=20)
    ax_c.set_theta_direction(-1)
    ax_c.set_theta_zero_location("E")
    ax_c.set_thetagrids([0, 30, 60, 90, 120, 150, 180], labels=["0°", "30°", "60°", "90°", "120°", "150°", "180°"], fontsize=7)
    ax_c.legend(fontsize=7, loc="upper right", bbox_to_anchor=(1.3, 1.1))

    # ── Panel D: Magnitude Confusion Matrix ────────────────
    ax_d = fig.add_subplot(gs[0, 3])
    if mag["status"] == "OK":
        mag_labels_short = ["M<4", "4-4.5", "4.5-5", "5-5.5", "≥5.5"]
        mag_cm = np.array(mag["confusion_matrix_all"], dtype=int)
        mask_zero = mag_cm.sum(axis=1) == 0  # empty GT classes
        im_d = ax_d.imshow(mag_cm, cmap="Oranges", aspect="auto")
        for i in range(mag_cm.shape[0]):
            for j in range(mag_cm.shape[1]):
                if mask_zero[i]:
                    ax_d.text(j, i, "·", ha="center", va="center", fontsize=8,
                              color="#999999")
                else:
                    color = "white" if mag_cm[i, j] > mag_cm.max() / 2 else "black"
                    ax_d.text(j, i, f"{mag_cm[i, j]}", ha="center", va="center",
                            fontsize=8, fontweight="bold", color=color)
        ax_d.set_xticks(range(5)); ax_d.set_xticklabels(mag_labels_short, fontsize=8, rotation=0)
        ax_d.set_yticks(range(5)); ax_d.set_yticklabels(mag_labels_short, fontsize=8)
        ax_d.set_xlabel("Pred", fontsize=9)
        ax_d.set_ylabel("GT", fontsize=9)
        collapse = mag.get("collapse", False)
        title_d = f"D: Magnitude Confusion\nAcc={mag['accuracy']:.3f}"
        if collapse:
            title_d += f" · =baseline {mag['majority_baseline_accuracy']:.3f}"
        ax_d.set_title(title_d, fontsize=10, fontweight="bold")
        plt.colorbar(im_d, ax=ax_d, fraction=0.046, pad=0.04)
        if collapse:
            ax_d.text(0.5, -0.18, "Collapse to majority class",
                    transform=ax_d.transAxes, ha="center", va="top",
                    fontsize=9, color="#c0392b", fontstyle="italic")
    else:
        ax_d.text(0.5, 0.5, "Magnitude\nUNAVAILABLE", ha="center", va="center",
                fontsize=10, color="#7f8c8d")
        ax_d.set_title("D: Magnitude", fontsize=10, fontweight="bold")
        ax_d.axis("off")
    fig.suptitle("Figure 10: Multi-Task Performance on 2026 Unseen Operational Data (N = 2,904 station-days)",
                 fontsize=11, fontweight="bold", y=1.05)
    plt.tight_layout()
    out_path = PLOT_DIR / "fig10_2026_multitask_performance.png"
    fig.savefig(str(out_path), dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"  Exported {out_path}")


# ═══════════════════════════════════════════════════════════════
# Main
# ═══════════════════════════════════════════════════════════════

def main():
    parser = argparse.ArgumentParser(description="Multi-Task Blind-Test Audit V9.5")
    parser.add_argument("--csv", type=Path, default=CSV_PATH)
    parser.add_argument("--manifest", type=Path, default=MANIFEST_PATH)
    parser.add_argument("--labels", type=Path, default=LABELS_PATH)
    args = parser.parse_args()

    print("=" * 60)
    print("  Multi-Task Blind-Test Audit — Model V9.5")
    print("=" * 60)

    # Phase 1: Load + compute
    print("\n[Phase 1] Loading data...")
    df, mag_map = load_and_merge(args)
    print(f"  Loaded {len(df)} rows from {args.csv}")
    print(f"  Magnitude labels merged: {len(mag_map)} entries")

    print("\n[Phase 1] Computing detection metrics...")
    det = compute_detection_metrics(df)
    print(f"  AUROC = {det['auroc']:.4f}  |  F1@τ = {det['confusion_at_tau_f1']['f1']:.4f}")

    print("\n[Phase 1] Computing azimuth metrics...")
    azi = compute_azimuth_metrics(df)
    print(f"  Circular MAE = {azi['circular_mae_all']:.2f}°  |  ≤30° = {azi['pct_within_30_all']:.1f}%")

    print("\n[Phase 1] Computing magnitude metrics...")
    mag = compute_magnitude_metrics(df)
    print(f"  Status: {mag['status']}")

    print("\n[Phase 1] Computing per-station metrics...")
    station_det = _per_station_detection(df, TAU_F1)
    print(f"  {len(station_det)} stations computed")

    # Phase 1b: Export
    print("\n[Phase 1b] Exporting artifacts...")
    export_artifacts(df, det, azi, mag, station_det)

    # Phase 2: Report
    print("\n[Phase 2] Generating Markdown report...")
    report = generate_report(df, det, azi, mag, station_det)

    # Phase 3: Figure
    print("\n[Phase 3] Generating figure...")
    generate_figure(df, det, azi, mag)

    print("\n" + "=" * 60)
    print("  AUDIT COMPLETE")
    print("=" * 60)
    print(f"  Metrics JSON : {OUT_DIR / 'multitask_metrics_2026.json'}")
    print(f"  Detail CSV   : {OUT_DIR / 'predictions_vs_gt_2026_detailed.csv'}")
    print(f"  Report MD    : {REPORT_PATH}")
    print(f"  Figure PNG   : {PLOT_DIR / 'fig10_2026_multitask_performance.png'}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
