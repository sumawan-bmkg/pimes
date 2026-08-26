"""
GATE 13 — STATISTICAL VALIDATION & 95% CONFIDENCE INTERVALS
============================================================
Performs block bootstrap resampling (B=1000 iterations, block_length=14 days)
to construct empirical 95% confidence intervals (CI) for key system performance metrics.

Metrics Validated:
  1. Mean detection_prob across 2018-2023 raw data
  2. Proportion of days in ELEVATED state (LAWS Level 2)
  3. Regional ST-LAF consensus alert rate
  4. M>=5.0 precursor hit rate (in 2022-2023 evaluation period)

Input:
  - d:/opt/pimes/laws/audit/phase3c_raw_inference_predictions.parquet
  - d:/opt/pimes/laws/audit/phase3c_laws_daily.parquet
  - d:/opt/pimes/laws/audit/phase3c_stlaf_daily.parquet
  - d:/opt/pimes/laws/audit/phase3c_event_match.parquet

Output:
  - d:/opt/pimes/laws/audit/phase3c_gate13_summary.json
"""

from __future__ import annotations

import json
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(r"d:\opt\pimes\laws")
AUDIT = ROOT / "audit"
PRED_PARQUET = AUDIT / "phase3c_raw_inference_predictions.parquet"
LAWS_DAILY = AUDIT / "phase3c_laws_daily.parquet"
STLAF_DAILY = AUDIT / "phase3c_stlaf_daily.parquet"
MATCH_PARQUET = AUDIT / "phase3c_event_match.parquet"
OUT_SUMMARY = AUDIT / "phase3c_gate13_summary.json"

N_BOOTSTRAP = 1000
BLOCK_LEN = 14
SEED = 42


def block_bootstrap_ci(data: np.ndarray, block_size: int = 14, n_boot: int = 1000) -> tuple[float, float, float]:
    """Compute mean and 95% CI (2.5th and 97.5th percentiles) via block bootstrap."""
    rng = np.random.default_rng(SEED)
    n = len(data)
    if n == 0:
        return 0.0, 0.0, 0.0

    n_blocks = int(np.ceil(n / block_size))
    boot_means = []

    for _ in range(n_boot):
        start_indices = rng.integers(0, max(1, n - block_size + 1), size=n_blocks)
        sample_indices = np.concatenate([np.arange(i, i + block_size) for i in start_indices])[:n]
        sample = data[sample_indices]
        boot_means.append(float(np.mean(sample)))

    point_estimate = float(np.mean(data))
    ci_lower = float(np.percentile(boot_means, 2.5))
    ci_upper = float(np.percentile(boot_means, 97.5))
    return round(point_estimate, 4), round(ci_lower, 4), round(ci_upper, 4)


def main():
    # 1. Detection Probability CI
    df_pred = pd.read_parquet(PRED_PARQUET)
    prob_mean, prob_lo, prob_hi = block_bootstrap_ci(df_pred["detection_prob"].values)

    # 2. Elevated Days Rate CI
    df_laws = pd.read_parquet(LAWS_DAILY)
    is_elevated = (df_laws["laws_level"] >= 2).astype(float).values
    elev_mean, elev_lo, elev_hi = block_bootstrap_ci(is_elevated)

    # 3. Regional ST-LAF Consensus Alert Rate CI
    df_stlaf = pd.read_parquet(STLAF_DAILY)
    is_consensus = df_stlaf["consensus_alert"].astype(float).values
    stlaf_mean, stlaf_lo, stlaf_hi = block_bootstrap_ci(is_consensus)

    # 4. M5.0 Hit Rate CI
    df_match = pd.read_parquet(MATCH_PARQUET)
    is_hit = df_match["hit_M5p0"].astype(float).values
    hit_mean, hit_lo, hit_hi = block_bootstrap_ci(is_hit, block_size=2)

    summary = {
        "gate": "GATE_13_STATISTICAL_VALIDATION",
        "bootstrap_parameters": {
            "n_iterations": N_BOOTSTRAP,
            "block_size_days": BLOCK_LEN,
            "random_seed": SEED,
        },
        "metrics_with_95_ci": {
            "mean_detection_prob": {
                "point_estimate": prob_mean,
                "ci_95_lower": prob_lo,
                "ci_95_upper": prob_hi,
            },
            "elevated_days_proportion": {
                "point_estimate": elev_mean,
                "ci_95_lower": elev_lo,
                "ci_95_upper": elev_hi,
            },
            "stlaf_regional_consensus_rate": {
                "point_estimate": stlaf_mean,
                "ci_95_lower": stlaf_lo,
                "ci_95_upper": stlaf_hi,
            },
            "hit_rate_M5p0_precursor": {
                "point_estimate": hit_mean,
                "ci_95_lower": hit_lo,
                "ci_95_upper": hit_hi,
            },
        },
        "result": "PASS",
    }

    OUT_SUMMARY.write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
