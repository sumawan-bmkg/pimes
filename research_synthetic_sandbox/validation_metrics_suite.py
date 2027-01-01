"""Statistical, physical ULF, geomagnetic invariance, and calibration metrics suite.

Runs a pure synthetic unit self-test (no DB writes) and emits JSON/CSV reports.
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path
import numpy as np
from scipy.stats import wasserstein_distance

from storm_conditioning_gate import (
    assert_not_static_cosmic_fallback,
    classify_geomag_regime,
    compute_coi_mask,
    geomagnetic_penalty_loss,
    loco_cluster_split,
)
from generative_models_skeleton import generate_physics_residual_ulf


def mmd_rbf(x: np.ndarray, y: np.ndarray, sigma: float = 1.0) -> float:
    """Biased RBF-kernel Maximum Mean Discrepancy (unit-scale feature vectors)."""
    def k(a, b):
        d2 = np.sum((a[:, None, :] - b[None, :, :]) ** 2, axis=-1)
        return np.exp(-d2 / (2.0 * sigma ** 2))
    return float(max(0.0, np.mean(k(x, x)) + np.mean(k(y, y)) - 2.0 * np.mean(k(x, y))))


def mean_acf_lag1(sig: np.ndarray) -> float:
    vals = []
    for row in sig:
        r0 = row[:-1] - np.mean(row[:-1])
        r1 = row[1:] - np.mean(row[1:])
        denom = np.linalg.norm(r0) * np.linalg.norm(r1)
        if denom > 1e-12:
            vals.append(float(np.dot(r0, r1) / denom))
    return float(np.mean(vals)) if vals else 0.0


def zh_polarization_ratio(z: np.ndarray, h: np.ndarray, d: np.ndarray) -> np.ndarray:
    horiz = np.sqrt(h ** 2 + d ** 2)
    z_rms = np.sqrt(np.mean(z ** 2, axis=1))
    h_rms = np.sqrt(np.mean(horiz ** 2, axis=1))
    return z_rms / np.maximum(h_rms, 1e-9)


def circular_error_deg(pred: float, true: float) -> float:
    diff = abs((pred - true) % 360.0)
    return min(diff, 360.0 - diff)


def axial_error_deg(pred: float, true: float) -> float:
    ec = circular_error_deg(pred, true)
    return min(ec, abs(180.0 - ec))


def resultant_length(angles_deg: np.ndarray, axial: bool = False) -> float:
    mult = 2.0 if axial else 1.0
    ang = np.radians(mult * angles_deg)
    return float(math.sqrt(np.sum(np.cos(ang)) ** 2 + np.sum(np.sin(ang)) ** 2) / max(len(ang), 1))


def pr_auc_binary(y_true: np.ndarray, y_score: np.ndarray) -> float:
    order = np.argsort(-y_score)
    yt = y_true[order]
    tp = np.cumsum(yt)
    fp = np.cumsum(1 - yt)
    prec = tp / np.maximum(tp + fp, 1)
    rec = tp / max(int(np.sum(yt)), 1)
    rec = np.concatenate(([0.0], rec))
    prec = np.concatenate(([1.0], prec))
    return float(np.trapezoid(prec, rec)) if hasattr(np, "trapezoid") else float(np.trapz(prec, rec))


def brier_and_ece(y_true: np.ndarray, y_prob: np.ndarray, n_bins: int = 5) -> tuple[float, float]:
    brier = float(np.mean((y_prob - y_true) ** 2))
    edges = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(y_true)
    for lo, hi in zip(edges[:-1], edges[1:]):
        mask = (y_prob >= lo) & (y_prob < hi if hi < 1.0 else y_prob <= hi)
        if np.any(mask):
            ece += (np.sum(mask) / n) * abs(float(np.mean(y_prob[mask])) - float(np.mean(y_true[mask])))
    return brier, float(ece)


def run_self_test(out_dir: Path) -> dict:
    rng = np.random.default_rng(2026)
    n_ev = 40
    mags = rng.uniform(4.0, 6.2, size=n_ev)
    kp = rng.uniform(0.5, 7.5, size=n_ev)
    dst = -rng.uniform(5.0, 160.0, size=n_ev)

    # 1. Verify static fallback guard catches (2.7, -12.0)
    fallback_blocked = False
    try:
        assert_not_static_cosmic_fallback([2.7] * 5, [-12.0] * 5)
    except RuntimeError:
        fallback_blocked = True
    assert fallback_blocked

    # 2. Verify active dynamic conditioning works
    assert_not_static_cosmic_fallback(kp, dst)
    decisions = [classify_geomag_regime(k, d) for k, d in zip(kp, dst)]
    counts = {r: sum(1 for x in decisions if x.regime == r) for r in ("quiet", "moderate", "storm")}
    penalties = [geomagnetic_penalty_loss(k, d) for k, d in zip(kp, dst)]
    assert all(0.0 <= p <= 1.0 for p in penalties)

    # 3. Verify COI mask & LOCO cluster-aware split
    coi_mask = compute_coi_mask(16, 128, np.linspace(10.0, 100.0, 16), dt_sec=1.0)
    tr_idx, te_idx = loco_cluster_split(["b1b078", "d3750a", "ev01", "ev02", "ev03"], ["b1b078", "d3750a"])
    assert len(tr_idx) == 3 and len(te_idx) == 2

    # 4. Generate two synthetic sets (reference vs candidate) and compute metrics
    ref = generate_physics_residual_ulf(n_ev, mags, kp, dst)
    cand = generate_physics_residual_ulf(n_ev, mags, kp, dst, cfg=type(
        "C", (), {"n_samples": 256, "dt_sec": 1.0, "ulf_band_hz": (0.01, 0.10), "zh_prior_precursor": 1.25, "zh_prior_background": 0.45, "seed": 99}
    )())
    zh_ref = zh_polarization_ratio(ref["Z"], ref["H"], ref["D"])
    zh_cand = zh_polarization_ratio(cand["Z"], cand["H"], cand["D"])
    feat_ref = np.column_stack([zh_ref, np.std(ref["H"], axis=1), np.std(ref["Z"], axis=1)])
    feat_cand = np.column_stack([zh_cand, np.std(cand["H"], axis=1), np.std(cand["Z"], axis=1)])

    y_true = ref["label_rare"]
    # Synthetic score aligned with Z/H ratio solely for metric unit-check
    y_prob = np.clip((zh_ref - 0.3) / 1.2, 0.01, 0.99)
    brier, ece = brier_and_ece(y_true, y_prob)
    pr_auc = pr_auc_binary(y_true, y_prob)

    # Storm false-alarm sensitivity demo
    bg_mask = y_true == 0
    quiet_mask = np.array([d.regime == "quiet" for d in decisions]) & bg_mask
    storm_mask = np.array([d.regime == "storm" for d in decisions]) & bg_mask
    far_quiet = float(np.mean(y_prob[quiet_mask] >= 0.65)) if np.any(quiet_mask) else None
    far_storm = float(np.mean(y_prob[storm_mask] >= 0.65)) if np.any(storm_mask) else None

    report = {
        "mode": "SYNTHETIC_UNIT_SELF_TEST_ONLY_NO_POCC_WRITES",
        "static_fallback_guard_blocked_2_7_neg12": fallback_blocked,
        "regime_counts": counts,
        "coi_valid_fraction": round(float(np.mean(coi_mask)), 4),
        "loco_split_train_test": [int(len(tr_idx)), int(len(te_idx))],
        "penalty_loss_range": [round(min(penalties), 4), round(max(penalties), 4)],
        "metrics_statistical": {
            "mmd_rbf": round(mmd_rbf(feat_ref, feat_cand), 6),
            "wasserstein_zh_ratio": round(float(wasserstein_distance(zh_ref, zh_cand)), 6),
            "acf_lag1_ref_H": round(mean_acf_lag1(ref["H"]), 4),
            "cross_corr_HD_ref_mean": round(float(np.mean([np.corrcoef(ref["H"][i], ref["D"][i])[0, 1] for i in range(n_ev)])), 4),
            "tstr_status": "PENDING_CALIBRATED_REAL_HOLDOUT",
        },
        "metrics_physical_ulf": {
            "zh_ratio_ref_median": round(float(np.median(zh_ref)), 4),
            "zh_ratio_cand_median": round(float(np.median(zh_cand)), 4),
            "axial_R_bipodal_unit": round(resultant_length(np.array([15, 195, 18, 198]), axial=True), 4),
            "circular_err_359_1": circular_error_deg(359.0, 1.0),
            "axial_err_0_180": axial_error_deg(0.0, 180.0),
        },
        "metrics_storm_invariance": {
            "false_alarm_rate_quiet_thr065": far_quiet,
            "false_alarm_rate_storm_thr065": far_storm,
        },
        "metrics_imbalance_calibration": {
            "rare_class_count": int(np.sum(y_true)),
            "pr_auc_synthetic_unit": round(pr_auc, 4),
            "brier_score_synthetic_unit": round(brier, 4),
            "ece_synthetic_unit": round(ece, 4),
        },
    }

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "evaluation_report_synthetic_unit.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    flat_rows = []
    for k, v in report.items():
        if isinstance(v, dict):
            for sk, sv in v.items():
                flat_rows.append((k, sk, str(sv)))
        else:
            flat_rows.append(("summary", k, str(v)))
    with open(out_dir / "evaluation_report_synthetic_unit.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["section", "metric", "value"])
        w.writerows(flat_rows)
    return report


if __name__ == "__main__":
    res = run_self_test(Path(__file__).resolve().parent)
    print(json.dumps(res, indent=2))
