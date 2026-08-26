"""
GATE 9 — STATION OUTAGE TEST
=============================
Evaluates ST-LAF resilience when individual observatories suffer hardware / communication outages.

Test Protocol:
  1. Compute baseline ST-LAF consensus metrics with FULL network (all available stations).
  2. For each primary observatory S in {MLB, SCN, YOG, SBG}:
     - Drop station S from the dataset completely (simulating 100% outage for S).
     - Re-compute ST-LAF daily consensus and regional warning episodes on remaining network.
     - Measure percentage change in consensus alert days and total regional episodes.
  3. Verify whether degradation < 10% target threshold.

Input:
  - d:/opt/pimes/laws/audit/phase3c_laws_daily.parquet

Output:
  - d:/opt/pimes/laws/audit/phase3c_gate09_summary.json
"""

from __future__ import annotations

import json
from pathlib import Path
import pandas as pd

from gate08_stlaf import compute_stlaf_daily, extract_regional_episodes

ROOT = Path(r"d:\opt\pimes\laws")
AUDIT = ROOT / "audit"
DAILY_PARQUET = AUDIT / "phase3c_laws_daily.parquet"
OUT_SUMMARY = AUDIT / "phase3c_gate09_summary.json"

PRIMARY_STATIONS = ["MLB", "SCN", "YOG", "SBG"]


def main():
    df_daily = pd.read_parquet(DAILY_PARQUET)

    # 1. Baseline full network
    df_base_stlaf = compute_stlaf_daily(df_daily)
    base_episodes = extract_regional_episodes(df_base_stlaf)

    base_alert_days = int(df_base_stlaf["consensus_alert"].sum())
    base_ep_count = len(base_episodes)

    outage_results = {}
    max_alert_day_degradation_pct = 0.0

    # 2. Test outage for each primary station
    for station in PRIMARY_STATIONS:
        df_sub = df_daily[df_daily["station"] != station].copy()
        df_sub_stlaf = compute_stlaf_daily(df_sub)
        sub_episodes = extract_regional_episodes(df_sub_stlaf)

        sub_alert_days = int(df_sub_stlaf["consensus_alert"].sum())
        sub_ep_count = len(sub_episodes)

        delta_alert_days = sub_alert_days - base_alert_days
        pct_change_alert_days = (
            abs(delta_alert_days) / base_alert_days * 100.0 if base_alert_days > 0 else 0.0
        )

        delta_episodes = sub_ep_count - base_ep_count
        pct_change_episodes = (
            abs(delta_episodes) / base_ep_count * 100.0 if base_ep_count > 0 else 0.0
        )

        if pct_change_alert_days > max_alert_day_degradation_pct:
            max_alert_day_degradation_pct = pct_change_alert_days

        outage_results[f"outage_minus_{station}"] = {
            "dropped_station": station,
            "consensus_alert_days": sub_alert_days,
            "alert_days_change_abs": delta_alert_days,
            "alert_days_change_pct": round(pct_change_alert_days, 2),
            "regional_episodes": sub_ep_count,
            "episodes_change_abs": delta_episodes,
            "episodes_change_pct": round(pct_change_episodes, 2),
            "degradation_pass": bool(pct_change_alert_days <= 10.0),
        }

    overall_pass = all(
        res["degradation_pass"] for res in outage_results.values()
    )

    summary = {
        "gate": "GATE_09_STATION_OUTAGE_TEST",
        "baseline_full_network": {
            "consensus_alert_days": base_alert_days,
            "regional_episodes": base_ep_count,
        },
        "target_degradation_threshold_pct": 10.0,
        "max_alert_day_degradation_pct": round(max_alert_day_degradation_pct, 2),
        "outage_test_results": outage_results,
        "resilience_contract_verdict": "PASS" if overall_pass else "FAIL",
        "result": "PASS" if overall_pass else "FAIL",
    }

    OUT_SUMMARY.write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
