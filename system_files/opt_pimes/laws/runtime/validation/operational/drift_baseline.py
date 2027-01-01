"""
Drift baseline — maintain rolling baseline for operational comparison.
Output: DRIFT_BASELINE.md
"""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any


class DriftBaseline:
    """Maintain and compare against operational drift baseline."""

    def __init__(self, baseline_path: str | Path):
        self.baseline_path = Path(baseline_path)

    def load(self) -> dict | None:
        if self.baseline_path.exists():
            return json.loads(self.baseline_path.read_text(encoding="utf-8"))
        return None

    def save(self, data: dict) -> None:
        self.baseline_path.parent.mkdir(parents=True, exist_ok=True)
        self.baseline_path.write_text(
            json.dumps(data, indent=2, default=str), encoding="utf-8",
        )

    def update(self, cycle_metrics: dict) -> dict:
        """Update rolling baseline with latest metrics."""
        baseline = self.load() or {
            "created": time.time(),
            "last_updated": time.time(),
            "records": [],
            "baselines": {
                "tensor_hash": "",
                "prediction_hash": "",
                "mean_probability": 0.0,
                "std_probability": 0.0,
            },
        }
        baseline["last_updated"] = time.time()
        baseline["records"].append({
            "timestamp": time.time(),
            **cycle_metrics,
        })

        # Update rolling stats
        probs = [r.get("mean_probability", 0) for r in baseline["records"][-30:]]
        if probs:
            import numpy as np
            arr = np.array(probs)
            baseline["baselines"] = {
                "tensor_hash": cycle_metrics.get("tensor_hash", ""),
                "prediction_hash": cycle_metrics.get("prediction_hash", ""),
                "mean_probability": float(np.mean(arr)),
                "std_probability": float(np.std(arr)),
                "n_cycles": len(baseline["records"]),
            }

        self.save(baseline)
        return baseline

    def compare(self, current: dict) -> dict:
        """Compare current metrics against baseline."""
        baseline = self.load()
        if not baseline:
            return {"verdict": "NO BASELINE", "drift_detected": False}

        b = baseline.get("baselines", {})
        diff = {
            "tensor_hash_match": b.get("tensor_hash", "") == current.get("tensor_hash", ""),
            "prediction_hash_match": b.get("prediction_hash", "") == current.get("prediction_hash", ""),
            "probability_delta": abs(b.get("mean_probability", 0) - current.get("mean_probability", 0)),
        }

        drift = not (diff["tensor_hash_match"] and diff["prediction_hash_match"]) or diff["probability_delta"] > 0.01
        diff["verdict"] = "PASS" if not drift else "DRIFT DETECTED"
        diff["drift_detected"] = drift
        return diff


def generate_report(baseline_data: dict, comparison: dict | None = None) -> str:
    lines = [
        "# DRIFT BASELINE REPORT",
        "",
    ]
    if baseline_data:
        lines.extend([
            f"**Baseline records:** {len(baseline_data.get('records', []))}",
            f"**Last updated:** {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(baseline_data.get('last_updated', 0)))}",
            "",
        ])
        b = baseline_data.get("baselines", {})
        if b:
            lines.extend([
                "## Current Baseline",
                "",
                f"- Mean probability: {b.get('mean_probability', 0):.6f}",
                f"- Std probability: {b.get('std_probability', 0):.6f}",
                f"- Cycles recorded: {b.get('n_cycles', 0)}",
                "",
            ])

    if comparison:
        lines.extend([
            "## Current Comparison",
            "",
            f"- Tensor hash match: {comparison.get('tensor_hash_match', '?')}",
            f"- Prediction hash match: {comparison.get('prediction_hash_match', '?')}",
            f"- Probability delta: {comparison.get('probability_delta', 0):.6f}",
            f"- Verdict: {comparison.get('verdict', '?')}",
            "",
        ])

    return "\n".join(lines)
