#!/usr/bin/env python3
"""
temporal_aggregator.py — Multi-Day Temporal Window Smoothing
============================================================
Eliminates single-day false negatives caused by slow-rising tectonic
precursors (lithospheric ULF emissions build over days before M>=6).

Features:
  - Stateful sliding-window probability buffer per station (5 days)
  - Exponential Moving Average (EMA): P_ema(t) = a*P(t) + (1-a)*P_ema(t-1)
  - Cumulative Hazard Alert Index (CHAI): alert if
        single-day spike >= tau_high (0.65)  OR
        3-day EMA           >= tau_ema (0.42)
  - evaluate_temporal_smoothing(csv_predictions): single-day vs EMA recall gain

CLI:
    python app/pipelines/temporal_aggregator.py \
        --csv artifacts/blindtest_2026_opta_fixed/predictions_2026_opta.csv

Dependencies: numpy, pandas
"""

from __future__ import annotations

import argparse
import io
import logging
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np

try:
    import pandas as pd
except ImportError:
    raise SystemExit("pandas required: pip install pandas")

# Windows cp1252 console cannot print math unicode; force UTF-8
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

# ── Logging ────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("temporal")

# ── Constants ──────────────────────────────────────────────────────────
DEFAULT_ALPHA = 0.45
DEFAULT_WINDOW = 5
DEFAULT_TAU_HIGH = 0.65
DEFAULT_TAU_EMA = 0.42
DEFAULT_TAU_CHAI = 0.35   # CHAI alert threshold (composite score)


# ── Configuration ──────────────────────────────────────────────────────
@dataclass
class TemporalConfig:
    """Sliding-window smoothing parameters."""

    alpha: float = DEFAULT_ALPHA
    window: int = DEFAULT_WINDOW
    tau_high: float = DEFAULT_TAU_HIGH
    tau_ema: float = DEFAULT_TAU_EMA
    tau_chai: float = DEFAULT_TAU_CHAI

    def __post_init__(self) -> None:
        if not (0.0 < self.alpha < 1.0):
            raise ValueError(f"alpha must be in (0,1), got {self.alpha}")
        if self.window < 1:
            raise ValueError(f"window must be >= 1, got {self.window}")


# ── Core aggregator ────────────────────────────────────────────────────
@dataclass
class StationState:
    """Stateful per-station smoothing buffer."""

    station: str
    probs: List[float] = field(default_factory=list)
    ema: float = 0.5
    alert_history: List[bool] = field(default_factory=list)

    def push(self, prob: float) -> None:
        """Append a new daily probability, maintain EMA."""
        self.probs.append(prob)
        # Keep only the last `window` samples
        if len(self.probs) > 5:  # window managed externally
            self.probs = self.probs[-5:]


class TemporalAggregator:
    """
    Stateful multi-day temporal smoothing per station.

    Maintains a 5-day probability buffer, EMA, and CHAI composite.
    """

    def __init__(self, config: TemporalConfig) -> None:
        self.cfg = config
        self._stations: Dict[str, StationState] = {}

    def _state(self, station: str) -> StationState:
        if station not in self._stations:
            self._stations[station] = StationState(station=station)
        return self._stations[station]

    def update(
        self,
        station: str,
        prob: float,
    ) -> Dict[str, float]:
        """
        Update temporal state with a new daily probability.

        Args:
            station: station code
            prob: calibrated single-day detection probability

        Returns:
            dict with keys: prob, ema, chai, alert
        """
        st = self._state(station)
        st.push(prob)

        # EMA update
        st.ema = self.cfg.alpha * prob + (1.0 - self.cfg.alpha) * st.ema

        # 3-day window average (last 3 in buffer)
        recent3 = st.probs[-3:]
        ema3 = float(np.mean(recent3)) if recent3 else st.ema

        # CHAI: composite hazard index
        chai = 0.6 * st.ema + 0.4 * ema3

        # Alert logic
        spike = prob >= self.cfg.tau_high
        ema_alert = ema3 >= self.cfg.tau_ema
        chai_alert = chai >= self.cfg.tau_chai
        alert = bool(spike or ema_alert or chai_alert)

        st.alert_history.append(alert)
        if len(st.alert_history) > self.cfg.window:
            st.alert_history = st.alert_history[-self.cfg.window:]

        return {
            "station": station,
            "prob": prob,
            "ema": st.ema,
            "ema3": ema3,
            "chai": chai,
            "spike": spike,
            "ema_alert": ema_alert,
            "chai_alert": chai_alert,
            "alert": alert,
        }


# ── Comparative evaluation ─────────────────────────────────────────────
def evaluate_temporal_smoothing(
    csv_path: Path,
    config: Optional[TemporalConfig] = None,
) -> Dict[str, float]:
    """
    Compare single-day inference vs. 3-day EMA smoothing on a predictions CSV.

    Args:
        csv_path: path to predictions CSV (columns: station, date, true_label, pred_prob)
        config: smoothing config

    Returns:
        dict: single-day and smoothed recall, specificity, net recall gain
    """
    cfg = config or TemporalConfig()
    df = pd.read_csv(csv_path)
    required = {"station", "date", "true_label", "pred_prob"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"CSV missing columns: {missing}")

    df = df.sort_values(["station", "date"]).reset_index(drop=True)

    aggregator = TemporalAggregator(cfg)
    smoothed_alerts: List[bool] = []

    for _, row in df.iterrows():
        out = aggregator.update(str(row["station"]), float(row["pred_prob"]))
        smoothed_alerts.append(bool(out["alert"]))

    y_true = df["true_label"].astype(int).values
    single_alerts = (df["pred_prob"] > cfg.tau_ema).astype(int).values
    smooth_alerts = np.array(smoothed_alerts, dtype=int)

    def recall(scores: np.ndarray, threshold: float = 0.5) -> float:
        pos = y_true == 1
        if pos.sum() == 0:
            return 0.0
        return float((scores[pos] == 1).sum() / pos.sum())

    def specificity(scores: np.ndarray) -> float:
        neg = y_true == 0
        if neg.sum() == 0:
            return 1.0
        return float((scores[neg] == 0).sum() / neg.sum())

    r_single = recall(single_alerts)
    r_smooth = recall(smooth_alerts)
    spec_single = specificity(single_alerts)
    spec_smooth = specificity(smooth_alerts)

    results = {
        "n_samples": int(len(df)),
        "n_pos": int((y_true == 1).sum()),
        "n_neg": int((y_true == 0).sum()),
        "recall_single_day": round(r_single, 4),
        "recall_ema_smoothed": round(r_smooth, 4),
        "specificity_single_day": round(spec_single, 4),
        "specificity_ema_smoothed": round(spec_smooth, 4),
        "recall_gain": round(r_smooth - r_single, 4),
    }
    logger.info("Temporal smoothing evaluation:")
    logger.info("  Single-day recall:   %.4f", r_single)
    logger.info("  EMA recall:          %.4f", r_smooth)
    logger.info("  Net recall gain:     %+.4f", r_smooth - r_single)
    logger.info("  Single-day spec:     %.4f", spec_single)
    logger.info("  EMA spec:            %.4f", spec_smooth)
    return results


# ── CLI ────────────────────────────────────────────────────────────────
def main() -> None:
    parser = argparse.ArgumentParser(
        description="Multi-day temporal smoothing for EEWS V9.5"
    )
    parser.add_argument(
        "--csv",
        type=Path,
        default=Path("artifacts/blindtest_2026_opta_fixed/predictions_2026_opta.csv"),
        help="Predictions CSV for comparative evaluation",
    )
    parser.add_argument("--alpha", type=float, default=DEFAULT_ALPHA)
    parser.add_argument("--window", type=int, default=DEFAULT_WINDOW)
    parser.add_argument("--tau-high", type=float, default=DEFAULT_TAU_HIGH)
    parser.add_argument("--tau-ema", type=float, default=DEFAULT_TAU_EMA)
    parser.add_argument("--tau-chai", type=float, default=DEFAULT_TAU_CHAI)
    args = parser.parse_args()

    cfg = TemporalConfig(
        alpha=args.alpha,
        window=args.window,
        tau_high=args.tau_high,
        tau_ema=args.tau_ema,
        tau_chai=args.tau_chai,
    )

    if not args.csv.exists():
        logger.error("CSV not found: %s", args.csv)
        sys.exit(1)

    results = evaluate_temporal_smoothing(args.csv, cfg)
    print("\n" + "=" * 60)
    print("TEMPORAL SMOOTHING — COMPARATIVE RESULT")
    print("=" * 60)
    for k, v in results.items():
        print(f"  {k:24s}: {v}")
    print("[DONE]")


if __name__ == "__main__":
    main()
