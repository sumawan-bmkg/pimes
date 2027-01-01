"""
DriftMonitor — compare pipeline results across time windows.

Detects drift in tensor distribution, prediction distribution,
fusion decisions, and scientific hash.
"""
from __future__ import annotations

import hashlib
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np


def _jsd(p: np.ndarray, q: np.ndarray) -> float:
    """Jensen-Shannon divergence."""
    m = 0.5 * (p + q)
    eps = 1e-12
    kl_pm = np.sum(p * np.log((p + eps) / (m + eps)))
    kl_qm = np.sum(q * np.log((q + eps) / (m + eps)))
    return float(0.5 * (kl_pm + kl_qm))


def _kl_div(p: np.ndarray, q: np.ndarray) -> float:
    eps = 1e-12
    return float(np.sum(p * np.log((p + eps) / (q + eps))))


class DriftMonitor:
    """Track drift across pipeline runs over time.

    Usage:
        monitor = DriftMonitor()
        monitor.add_snapshot("2026-06-11", predictions=[...], tensors=[...], fusion={...})
        report = monitor.generate_report()
    """

    def __init__(self):
        self.snapshots: dict[str, dict] = {}

    def add_snapshot(self, date_tag: str, **artifacts: Any) -> None:
        """Store one snapshot keyed by date."""
        self.snapshots[date_tag] = artifacts

    def compare(self, baseline_date: str, target_date: str) -> dict:
        """Compare two snapshots. Returns drift metrics."""
        base = self.snapshots.get(baseline_date, {})
        target = self.snapshots.get(target_date, {})
        result: dict = {
            "baseline": baseline_date,
            "target": target_date,
            "metrics": {},
        }

        # Prediction drift
        base_preds = base.get("predictions", [])
        target_preds = target.get("predictions", [])
        if base_preds and target_preds:
            bp = np.array([p.get("detection_prob", 0) for p in base_preds])
            tp = np.array([p.get("detection_prob", 0) for p in target_preds])
            if len(bp) == len(tp):
                bins = np.linspace(0, 1, 21)
                bp_hist = np.histogram(bp, bins=bins, density=True)[0] + 1e-12
                tp_hist = np.histogram(tp, bins=bins, density=True)[0] + 1e-12
                bp_hist /= bp_hist.sum()
                tp_hist /= tp_hist.sum()
                result["metrics"]["prediction_jsd"] = _jsd(bp_hist, tp_hist)
                result["metrics"]["prediction_kl"] = _kl_div(bp_hist, tp_hist)
                result["metrics"]["prediction_mean_delta"] = float(np.mean(bp) - np.mean(tp))
                result["metrics"]["prediction_max_delta"] = float(np.max(np.abs(bp - tp)))

        # Fusion drift
        base_fusion = base.get("fusion", {})
        target_fusion = target.get("fusion", {})
        if base_fusion and target_fusion:
            bf = base_fusion.get("max_probability", 0)
            tf = target_fusion.get("max_probability", 0)
            result["metrics"]["fusion_prob_delta"] = abs(bf - tf)

        # Scientific hash drift
        base_hash = base.get("scientific_hash", "")
        target_hash = target.get("scientific_hash", "")
        if base_hash and target_hash:
            result["metrics"]["hash_match"] = base_hash == target_hash
            result["metrics"]["hash_delta_chars"] = sum(
                1 for a, b in zip(base_hash, target_hash) if a != b
            )

        return result

    def generate_report(self) -> str:
        """Generate markdown drift report."""
        dates = sorted(self.snapshots.keys())
        lines = [
            "# DRIFT REPORT",
            "",
            f"**Generated:** {datetime.now(timezone.utc).isoformat()}",
            f"**Snapshots:** {len(dates)}",
            "",
            "## Snapshot Summary",
            "",
            "| Date | Stations | Predictions | Hash |",
            "|------|----------|-------------|------|",
        ]
        for d in dates:
            s = self.snapshots[d]
            n_preds = len(s.get("predictions", []))
            hash_val = s.get("scientific_hash", "")[:16] if s.get("scientific_hash") else "N/A"
            lines.append(f"| {d} | {s.get('n_stations', 0)} | {n_preds} | `{hash_val}` |")

        if len(dates) >= 2:
            lines.extend(["", "## Pairwise Drift", "", "| Comparison | Pred JSD | Pred KL | Fusion dP | Hash Match |"])
            for i in range(1, len(dates)):
                comp = self.compare(dates[0], dates[i])
                m = comp["metrics"]
                jsd = f"{m.get('prediction_jsd', 0):.6e}"
                kl = f"{m.get('prediction_kl', 0):.6e}"
                fdp = f"{m.get('fusion_prob_delta', 0):.6e}"
                hm = "YES" if m.get("hash_match", True) else "NO"
                lines.append(f"| {dates[0]} vs {dates[i]} | {jsd} | {kl} | {fdp} | {hm} |")

        lines.append("")
        return "\n".join(lines)
