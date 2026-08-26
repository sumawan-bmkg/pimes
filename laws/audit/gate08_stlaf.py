"""
GATE 8 — ST-LAF (Spatial-Temporal Lithosphere Activity Field) FUSION
======================================================================
Applies multi-station spatio-temporal consensus rules to daily LAWS outputs.

Consensus Rule:
  - Regional ST-LAF Alert (Level >= 2) requires minimum 2 active stations
    reporting LAWS level >= 2 (ELEVATED or RISK) on the same calendar date.
  - If active stations >= 2, Regional ST-LAF Level = max(active_station_levels)
  - Regional Descriptive State:
      * QUIET: 0 active stations
      * ISOLATED: 1 active station (below consensus threshold)
      * EMERGING: 2 active stations
      * EXPANDING: 3 active stations
      * COHERENT: 4+ active stations

Input:
  - d:/opt/pimes/laws/audit/phase3c_laws_daily.parquet

Output:
  - d:/opt/pimes/laws/audit/phase3c_stlaf_daily.parquet
  - d:/opt/pimes/laws/audit/phase3c_stlaf_regional_episodes.parquet
  - d:/opt/pimes/laws/audit/phase3c_gate08_summary.json
"""

from __future__ import annotations

import json
from pathlib import Path
from datetime import timedelta

import numpy as np
import pandas as pd

ROOT = Path(r"d:\opt\pimes\laws")
AUDIT = ROOT / "audit"
DAILY_PARQUET = AUDIT / "phase3c_laws_daily.parquet"
OUT_STLAF_DAILY = AUDIT / "phase3c_stlaf_daily.parquet"
OUT_STLAF_EPISODES = AUDIT / "phase3c_stlaf_regional_episodes.parquet"
OUT_SUMMARY = AUDIT / "phase3c_gate08_summary.json"


def compute_stlaf_daily(df_daily: pd.DataFrame) -> pd.DataFrame:
    """Group by date and compute regional spatial consensus."""
    records = []
    
    for date, grp in df_daily.groupby("date"):
        # Stations reporting on this day
        reporting_stations = list(grp["station"].unique())
        n_reporting = len(reporting_stations)
        
        # Active stations: laws_level >= 2 (ELEVATED or RISK)
        active_grp = grp[grp["laws_level"] >= 2]
        active_stations = list(active_grp["station"].unique())
        n_active = len(active_stations)
        
        # Determine regional consensus level and state
        if n_active >= 2:
            regional_level = int(active_grp["laws_level"].max())
            regional_prob = float(active_grp["detection_prob"].max())
            if n_active == 2:
                regional_state = "EMERGING"
            elif n_active == 3:
                regional_state = "EXPANDING"
            else:
                regional_state = "COHERENT"
            consensus_alert = True
        elif n_active == 1:
            regional_level = 1  # Downgraded to LOW due to lack of spatial consensus
            regional_prob = float(active_grp["detection_prob"].max())
            regional_state = "ISOLATED"
            consensus_alert = False
        else:
            regional_level = 0
            regional_prob = float(grp["detection_prob"].max()) if n_reporting > 0 else 0.0
            regional_state = "QUIET"
            consensus_alert = False
            
        records.append({
            "date": date,
            "n_reporting_stations": n_reporting,
            "n_active_stations": n_active,
            "reporting_stations": ",".join(sorted(reporting_stations)),
            "active_stations": ",".join(sorted(active_stations)),
            "regional_level": regional_level,
            "regional_prob": regional_prob,
            "regional_state": regional_state,
            "consensus_alert": consensus_alert,
        })
        
    df_stlaf = pd.DataFrame(records).sort_values("date").reset_index(drop=True)
    return df_stlaf


def extract_regional_episodes(df_stlaf: pd.DataFrame) -> list[dict]:
    """Extract multi-station consensus regional warning episodes."""
    episodes = []
    in_ep = False
    ep_dates = []
    ep_levels = []
    ep_active_counts = []
    
    for _, row in df_stlaf.iterrows():
        if row["consensus_alert"]:
            if not in_ep:
                in_ep = True
                ep_dates = []
                ep_levels = []
                ep_active_counts = []
            ep_dates.append(row["date"])
            ep_levels.append(row["regional_level"])
            ep_active_counts.append(row["n_active_stations"])
        else:
            if in_ep:
                episodes.append({
                    "episode_start": ep_dates[0],
                    "episode_end": ep_dates[-1],
                    "duration_days": len(ep_dates),
                    "max_regional_level": int(max(ep_levels)),
                    "max_active_stations": int(max(ep_active_counts)),
                    "mean_active_stations": float(np.mean(ep_active_counts)),
                })
            in_ep = False
            
    if in_ep:
        episodes.append({
            "episode_start": ep_dates[0],
            "episode_end": ep_dates[-1],
            "duration_days": len(ep_dates),
            "max_regional_level": int(max(ep_levels)),
            "max_active_stations": int(max(ep_active_counts)),
            "mean_active_stations": float(np.mean(ep_active_counts)),
        })
        
    return episodes


def main():
    df_daily = pd.read_parquet(DAILY_PARQUET)
    df_stlaf = compute_stlaf_daily(df_daily)
    df_stlaf.to_parquet(OUT_STLAF_DAILY, index=False)
    
    episodes = extract_regional_episodes(df_stlaf)
    df_ep = pd.DataFrame(episodes)
    if not df_ep.empty:
        df_ep.to_parquet(OUT_STLAF_EPISODES, index=False)
    else:
        pd.DataFrame().to_parquet(OUT_STLAF_EPISODES)
        
    state_counts = df_stlaf["regional_state"].value_counts().to_dict()
    consensus_days = int(df_stlaf["consensus_alert"].sum())
    total_days = int(len(df_stlaf))
    
    summary = {
        "gate": "GATE_08_STLAF",
        "total_regional_days": total_days,
        "consensus_alert_days": consensus_days,
        "consensus_alert_rate": round(consensus_days / total_days, 4) if total_days > 0 else 0,
        "regional_state_distribution": state_counts,
        "total_regional_episodes": len(episodes),
        "mean_episode_duration_days": float(np.mean([e["duration_days"] for e in episodes])) if episodes else 0,
        "output_stlaf_daily": str(OUT_STLAF_DAILY),
        "output_stlaf_episodes": str(OUT_STLAF_EPISODES),
        "result": "PASS",
    }
    
    OUT_SUMMARY.write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
