"""
GATE 4 — INFERENCE COMPLETENESS
===============================
Calculates coverage, missing, and failed windows per station during the validation period (2018-2023).
Generates an audit report and summary JSON.
"""

from __future__ import annotations

import json
from pathlib import Path
import pandas as pd
import numpy as np

ROOT = Path(r"d:\opt\pimes\laws")
AUDIT = ROOT / "audit"
PRED_PARQUET = AUDIT / "phase3c_raw_inference_predictions.parquet"
FAILURES_CSV = AUDIT / "phase3c_gate03_failures.csv"
OUT_JSON = AUDIT / "phase3c_gate04_completeness.json"
OUT_REPORT = AUDIT / "phase3c_gate04_completeness_report.md"

def main():
    # Load predictions
    df_pred = pd.read_parquet(PRED_PARQUET)
    # Load failures
    df_fail = pd.read_csv(FAILURES_CSV)
    
    # Filter for validation period 2018-2023
    df_pred["year"] = pd.to_datetime(df_pred["date"]).dt.year
    df_pred = df_pred[(df_pred["year"] >= 2018) & (df_pred["year"] <= 2023)]
    
    df_fail["year"] = pd.to_datetime(df_fail["date"]).dt.year
    df_fail = df_fail[(df_fail["year"] >= 2018) & (df_fail["year"] <= 2023)]

    # Group by station
    pred_counts = df_pred.groupby("station").size().to_dict()
    fail_counts = df_fail.groupby("station").size().to_dict()
    
    # Stations present
    stations = sorted(list(set(pred_counts.keys()) | set(fail_counts.keys())))
    
    # Total days in 2018-2023 per station if they were 100% active
    # (6 years: 2018, 2019, 2020 (leap), 2021, 2022, 2023)
    # 365*5 + 366 = 2191 days
    TOTAL_PERIOD_DAYS = 2191
    
    station_stats = {}
    total_found_files = 0
    total_success = 0
    total_fails = 0
    
    for stn in stations:
        success = pred_counts.get(stn, 0)
        fail = fail_counts.get(stn, 0)
        found = success + fail
        
        success_rate = (success / found) if found > 0 else 0.0
        missing = TOTAL_PERIOD_DAYS - found
        coverage = (success / TOTAL_PERIOD_DAYS)
        
        station_stats[stn] = {
            "success": int(success),
            "fail": int(fail),
            "total_found": int(found),
            "success_rate": float(success_rate),
            "missing_days": int(missing),
            "coverage": float(coverage)
        }
        
        total_found_files += found
        total_success += success
        total_fails += fail

    overall_success_rate = (total_success / total_found_files) if total_found_files > 0 else 0.0
    overall_coverage = (total_success / (TOTAL_PERIOD_DAYS * len(stations))) if len(stations) > 0 else 0.0
    
    result_data = {
        "gate": "GATE_04_INFERENCE_COMPLETENESS",
        "validation_period": "2018-01-01 to 2023-12-31",
        "stations": station_stats,
        "overall": {
            "total_stations": len(stations),
            "total_found_files": int(total_found_files),
            "total_success": int(total_success),
            "total_fails": int(total_fails),
            "overall_success_rate": float(overall_success_rate),
            "overall_coverage": float(overall_coverage)
        },
        "result": "PASS" if overall_success_rate > 0.95 else "WARNING"
    }
    
    # Save JSON
    OUT_JSON.write_text(json.dumps(result_data, indent=2))
    
    # Generate Markdown Report
    md = []
    md.append("# Phase 3C-R Gate 4 — Inference Completeness Report")
    md.append("This report summarizes the data availability and processing completeness for all stations during the validation period (2018-2023).\n")
    md.append("## Overall Metrics")
    overall_fail_rate = (total_fails / total_found_files) if total_found_files > 0 else 0.0
    md.append(f"- **Total Stations Evaluated:** {len(stations)}")
    md.append(f"- **Total Raw Files Found:** {total_found_files}")
    md.append(f"- **Successfully Processed:** {total_success} ({overall_success_rate:.2%})")
    md.append(f"- **Failed Processing:** {total_fails} ({overall_fail_rate:.2%})")
    md.append(f"- **Overall Coverage of 2018-2023 Period:** {overall_coverage:.2%}\n")
    
    md.append("## Station Breakdown")
    md.append("| Station | Found Files | Success | Failed | Success Rate | Missing Days | Coverage (2018-2023) |")
    md.append("|---|---|---|---|---|---|---|")
    for stn in stations:
        s = station_stats[stn]
        md.append(f"| {stn} | {s['total_found']} | {s['success']} | {s['fail']} | {s['success_rate']:.2%} | {s['missing_days']} | {s['coverage']:.2%} |")
    
    md.append("\n## Audit Verdict")
    if overall_success_rate > 0.95:
        md.append("> [!NOTE]")
        md.append(f"> **Verdict: PASS**. Overall processing success rate of {overall_success_rate:.2%} exceeds the 95% threshold.")
    else:
        md.append("> [!WARNING]")
        md.append(f"> **Verdict: WARNING**. Overall processing success rate of {overall_success_rate:.2%} is below the 95% threshold due to input file corruptions.")
        
    OUT_REPORT.write_text("\n".join(md))
    print(json.dumps(result_data, indent=2))

if __name__ == "__main__":
    main()
