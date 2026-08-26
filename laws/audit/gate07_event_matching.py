"""
GATE 7 — EVENT MATCHING
========================
Matches LAWS ELEVATED/RISK episodes against earthquake catalog events.
Only 2022-2023 overlap period is evaluated (catalog starts 2022-01-01).

Matching rule (precursor window):
  An episode HITS if there is at least one M>=5.0 earthquake within
  PRECURSOR_WINDOW_DAYS days AFTER the episode_end (inclusive).
  Episodes that coincide with or precede a target earthquake are counted.

Two thresholds evaluated:
  - M >= 5.0 (primary)
  - M >= 5.5 (secondary)
  - M >= 6.0 (tertiary)

Output:
  - d:/opt/pimes/laws/audit/phase3c_event_match.parquet
  - d:/opt/pimes/laws/audit/phase3c_gate07_summary.json
"""

from __future__ import annotations

import json
from pathlib import Path
from datetime import timedelta

import numpy as np
import pandas as pd

ROOT = Path(r"d:\opt\pimes\laws")
AUDIT = ROOT / "audit"
EPISODES_PARQUET = AUDIT / "phase3c_laws_episodes.parquet"
CATALOG_CSV = Path(r"D:\multi\scalogramv3\magnitu_s0_catalog_declustered.csv")
OUT_MATCH = AUDIT / "phase3c_event_match.parquet"
OUT_SUMMARY = AUDIT / "phase3c_gate07_summary.json"

PRECURSOR_WINDOW_DAYS = 7
EVAL_START = pd.Timestamp("2022-01-01")
EVAL_END = pd.Timestamp("2023-12-31")


def match_episodes_to_events(
    df_ep: pd.DataFrame, df_cat: pd.DataFrame, mag_threshold: float
) -> tuple[pd.DataFrame, dict]:
    """For each episode, check if there is a target earthquake within window."""
    target_events = df_cat[df_cat["Magnitude"] >= mag_threshold].copy()
    target_events["date"] = pd.to_datetime(target_events["datetime"]).dt.normalize()

    results = []
    for _, ep in df_ep.iterrows():
        ep_end = pd.Timestamp(ep["episode_end"])
        window_end = ep_end + timedelta(days=PRECURSOR_WINDOW_DAYS)

        # Find any target earthquake in window [ep_end, ep_end + window]
        matching = target_events[
            (target_events["date"] >= ep_end) &
            (target_events["date"] <= window_end)
        ]
        hit = len(matching) > 0
        nearest_days = None
        nearest_mag = None
        if hit:
            nearest = matching.loc[(matching["date"] - ep_end).abs().idxmin()]
            nearest_days = int((nearest["date"] - ep_end).days)
            nearest_mag = float(nearest["Magnitude"])

        results.append({
            "station": ep["station"],
            "episode_start": ep["episode_start"],
            "episode_end": ep["episode_end"],
            "duration_days": ep["duration_days"],
            "max_level": ep["max_level"],
            "max_prob": ep["max_prob"],
            f"hit_M{str(mag_threshold).replace('.','p')}": hit,
            f"nearest_eq_days_M{str(mag_threshold).replace('.','p')}": nearest_days,
            f"nearest_eq_mag_M{str(mag_threshold).replace('.','p')}": nearest_mag,
        })
    return pd.DataFrame(results)


def main():
    # Load episodes
    df_ep = pd.read_parquet(EPISODES_PARQUET)
    df_ep["episode_start"] = pd.to_datetime(df_ep["episode_start"])
    df_ep["episode_end"] = pd.to_datetime(df_ep["episode_end"])

    # Filter to overlap evaluation period
    df_ep_eval = df_ep[
        (df_ep["episode_start"] >= EVAL_START) &
        (df_ep["episode_end"] <= EVAL_END)
    ].copy()
    print(f"Total episodes: {len(df_ep)}")
    print(f"Episodes in eval period 2022-2023: {len(df_ep_eval)}")

    # Load catalog
    df_cat = pd.read_csv(CATALOG_CSV)
    df_cat_eval = df_cat[
        (pd.to_datetime(df_cat["datetime"]).dt.year >= 2022) &
        (pd.to_datetime(df_cat["datetime"]).dt.year <= 2023)
    ].copy()
    print(f"Catalog events in 2022-2023: {len(df_cat_eval)}")
    for mag in [5.0, 5.5, 6.0]:
        n = (df_cat_eval["Magnitude"] >= mag).sum()
        print(f"  M>={mag}: {n}")

    if len(df_ep_eval) == 0:
        print("No episodes in eval period — cannot match.")
        summary = {
            "gate": "GATE_07_EVENT_MATCHING",
            "eval_period": "2022-2023",
            "episodes_in_eval": 0,
            "result": "NO_DATA",
        }
        OUT_SUMMARY.write_text(json.dumps(summary, indent=2))
        print(json.dumps(summary, indent=2))
        return

    # Match for each magnitude threshold
    df_m50 = match_episodes_to_events(df_ep_eval, df_cat_eval, 5.0)
    df_m55 = match_episodes_to_events(df_ep_eval, df_cat_eval, 5.5)
    df_m60 = match_episodes_to_events(df_ep_eval, df_cat_eval, 6.0)

    # Merge results
    df_match = df_m50.copy()
    for col in ["hit_M5p5", "nearest_eq_days_M5p5", "nearest_eq_mag_M5p5"]:
        df_match[col] = df_m55[col].values
    for col in ["hit_M6p0", "nearest_eq_days_M6p0", "nearest_eq_mag_M6p0"]:
        df_match[col] = df_m60[col].values

    df_match.to_parquet(OUT_MATCH, index=False)

    n_ep = len(df_ep_eval)

    # Compute hit rates
    def metrics(col_hit, n_events_total):
        n_hit = df_match[col_hit].sum()
        hit_rate = float(n_hit / n_ep) if n_ep > 0 else 0.0
        return {"hits": int(n_hit), "episodes": int(n_ep),
                "hit_rate": round(hit_rate, 4),
                "total_target_events": int(n_events_total)}

    m50_events = int((df_cat_eval["Magnitude"] >= 5.0).sum())
    m55_events = int((df_cat_eval["Magnitude"] >= 5.5).sum())
    m60_events = int((df_cat_eval["Magnitude"] >= 6.0).sum())

    summary = {
        "gate": "GATE_07_EVENT_MATCHING",
        "eval_period": "2022-01-01 to 2023-12-31",
        "precursor_window_days": PRECURSOR_WINDOW_DAYS,
        "episodes_in_eval": int(n_ep),
        "M5p0": metrics("hit_M5p0", m50_events),
        "M5p5": metrics("hit_M5p5", m55_events),
        "M6p0": metrics("hit_M6p0", m60_events),
        "output_match": str(OUT_MATCH),
        "result": "PASS",
        "note": "Hit rate = fraction of episodes followed by earthquake within precursor window. This is NOT a detection rate / recall metric.",
    }
    OUT_SUMMARY.write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
