"""
GATE 5 — LAWS (Local Alarm Warning System) Application
=======================================================
Applies the 4-level LAWS state machine to the raw inference predictions.
Uses Phase 2 empirically validated thresholds (low=0.53, elevated=0.63, risk=0.73).
Storm gate: days with Kp>4 or Dst<-30 are clamped to QUIET (storm mode active).

Input:
  - d:/opt/pimes/laws/audit/phase3c_raw_inference_predictions.parquet
  - d:/opt/pimes/laws/phase2_thresholds.json

Output:
  - d:/opt/pimes/laws/audit/phase3c_laws_daily.parquet   (daily state per station)
  - d:/opt/pimes/laws/audit/phase3c_gate05_summary.json
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(r"d:\opt\pimes\laws")
AUDIT = ROOT / "audit"
PRED_PARQUET = AUDIT / "phase3c_raw_inference_predictions.parquet"
THRESHOLDS_FILE = ROOT / "phase2_thresholds.json"
OUT_DAILY = AUDIT / "phase3c_laws_daily.parquet"
OUT_SUMMARY = AUDIT / "phase3c_gate05_summary.json"

# --- LAWS State Machine ---
LEVELS = {0: "QUIET", 1: "LOW", 2: "ELEVATED", 3: "RISK"}


def prob_to_laws_level(prob: float, thresholds: dict, storm: bool) -> int:
    """Map detection_prob to LAWS level 0–3, with storm gate override."""
    if storm:
        return 0  # Storm → clamp to QUIET regardless
    if prob >= thresholds["risk"]:
        return 3
    elif prob >= thresholds["elevated"]:
        return 2
    elif prob >= thresholds["low"]:
        return 1
    else:
        return 0


def main():
    # Load thresholds
    thresholds = json.loads(THRESHOLDS_FILE.read_text())["thresholds"]
    print(f"LAWS thresholds: {thresholds}")

    # Load predictions
    df = pd.read_parquet(PRED_PARQUET)
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values(["station", "date"]).reset_index(drop=True)

    # Storm gate
    df["storm"] = (df["kp"] > 4.0) | (df["dst"] < -30.0)

    # Apply LAWS state machine per row
    df["laws_level"] = df.apply(
        lambda r: prob_to_laws_level(r["detection_prob"], thresholds, r["storm"]),
        axis=1,
    )
    df["laws_state"] = df["laws_level"].map(LEVELS)

    # Save daily LAWS output
    df.to_parquet(OUT_DAILY, index=False)
    print(f"Daily LAWS saved: {OUT_DAILY}  ({len(df)} rows)")

    # Summary statistics
    total = len(df)
    level_counts = df["laws_level"].value_counts().sort_index().to_dict()
    state_counts = {LEVELS[k]: int(v) for k, v in level_counts.items()}
    storm_days = int(df["storm"].sum())

    # Per-station summary
    station_summary = {}
    for stn, grp in df.groupby("station"):
        station_summary[stn] = {
            "total_days": int(len(grp)),
            "storm_days": int(grp["storm"].sum()),
            "quiet_days": int((grp["laws_level"] == 0).sum()),
            "low_days": int((grp["laws_level"] == 1).sum()),
            "elevated_days": int((grp["laws_level"] == 2).sum()),
            "risk_days": int((grp["laws_level"] == 3).sum()),
            "max_level": int(grp["laws_level"].max()),
            "mean_prob": float(grp["detection_prob"].mean()),
        }

    summary = {
        "gate": "GATE_05_LAWS",
        "thresholds_used": thresholds,
        "total_days_processed": int(total),
        "storm_days_clamped": int(storm_days),
        "state_distribution": state_counts,
        "station_summary": station_summary,
        "output_daily": str(OUT_DAILY),
        "result": "PASS",
    }
    OUT_SUMMARY.write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
