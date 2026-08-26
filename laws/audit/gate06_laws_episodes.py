"""
GATE 6 — LAWS EPISODES
=======================
Groups consecutive elevated LAWS windows into warning episodes per station.
An episode starts when laws_level >= 2 (ELEVATED or RISK) and ends when it drops back.

Input:
  - d:/opt/pimes/laws/audit/phase3c_laws_daily.parquet

Output:
  - d:/opt/pimes/laws/audit/phase3c_laws_episodes.parquet
  - d:/opt/pimes/laws/audit/phase3c_gate06_summary.json
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(r"d:\opt\pimes\laws")
AUDIT = ROOT / "audit"
DAILY_PARQUET = AUDIT / "phase3c_laws_daily.parquet"
OUT_EPISODES = AUDIT / "phase3c_laws_episodes.parquet"
OUT_SUMMARY = AUDIT / "phase3c_gate06_summary.json"

# Minimum consecutive days to form an episode
MIN_EPISODE_DAYS = 1
# Threshold level to start an episode
EPISODE_LEVEL_THRESHOLD = 2  # ELEVATED or above


def extract_episodes(df_station: pd.DataFrame, station: str) -> list[dict]:
    """Extract episodes from daily LAWS output for one station."""
    df_station = df_station.sort_values("date").reset_index(drop=True)
    episodes = []
    in_episode = False
    ep_start = None
    ep_dates = []
    ep_probs = []
    ep_levels = []

    for _, row in df_station.iterrows():
        lvl = row["laws_level"]
        if lvl >= EPISODE_LEVEL_THRESHOLD:
            if not in_episode:
                in_episode = True
                ep_start = row["date"]
                ep_dates = []
                ep_probs = []
                ep_levels = []
            ep_dates.append(row["date"])
            ep_probs.append(row["detection_prob"])
            ep_levels.append(lvl)
        else:
            if in_episode and len(ep_dates) >= MIN_EPISODE_DAYS:
                episodes.append({
                    "station": station,
                    "episode_start": ep_start,
                    "episode_end": ep_dates[-1],
                    "duration_days": len(ep_dates),
                    "max_level": int(max(ep_levels)),
                    "max_prob": float(max(ep_probs)),
                    "mean_prob": float(np.mean(ep_probs)),
                    "episode_dates": [d.strftime("%Y-%m-%d") for d in ep_dates],
                })
            in_episode = False
            ep_dates = []

    # Close any open episode at end of series
    if in_episode and len(ep_dates) >= MIN_EPISODE_DAYS:
        episodes.append({
            "station": station,
            "episode_start": ep_start,
            "episode_end": ep_dates[-1],
            "duration_days": len(ep_dates),
            "max_level": int(max(ep_levels)),
            "max_prob": float(max(ep_probs)),
            "mean_prob": float(np.mean(ep_probs)),
            "episode_dates": [d.strftime("%Y-%m-%d") for d in ep_dates],
        })
    return episodes


def main():
    df = pd.read_parquet(DAILY_PARQUET)
    df["date"] = pd.to_datetime(df["date"])

    all_episodes = []
    for station, grp in df.groupby("station"):
        eps = extract_episodes(grp.copy(), station)
        all_episodes.extend(eps)
        print(f"  {station}: {len(eps)} episodes")

    # Build dataframe (without episode_dates list column for parquet compat)
    df_ep = pd.DataFrame([
        {k: v for k, v in ep.items() if k != "episode_dates"}
        for ep in all_episodes
    ])

    if not df_ep.empty:
        df_ep["episode_start"] = pd.to_datetime(df_ep["episode_start"])
        df_ep["episode_end"] = pd.to_datetime(df_ep["episode_end"])
        df_ep = df_ep.sort_values(["episode_start", "station"]).reset_index(drop=True)
        df_ep.to_parquet(OUT_EPISODES, index=False)
    else:
        pd.DataFrame().to_parquet(OUT_EPISODES)

    print(f"\nTotal episodes: {len(all_episodes)}")
    print(f"Saved: {OUT_EPISODES}")

    # Summary
    if len(all_episodes) > 0:
        max_dur = max(e["duration_days"] for e in all_episodes)
        mean_dur = float(np.mean([e["duration_days"] for e in all_episodes]))
        level_3_eps = [e for e in all_episodes if e["max_level"] >= 3]
        level_2_eps = [e for e in all_episodes if e["max_level"] == 2]
    else:
        max_dur = 0
        mean_dur = 0.0
        level_3_eps = []
        level_2_eps = []

    summary = {
        "gate": "GATE_06_LAWS_EPISODES",
        "total_episodes": len(all_episodes),
        "elevated_episodes": len(level_2_eps),
        "risk_episodes": len(level_3_eps),
        "max_duration_days": int(max_dur),
        "mean_duration_days": float(mean_dur),
        "output_episodes": str(OUT_EPISODES),
        "result": "PASS",
    }
    OUT_SUMMARY.write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
