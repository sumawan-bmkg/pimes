"""
Hourly drift — track scientific hash per scheduler cycle.
Output: HOURLY_DRIFT_REPORT.md
"""
from __future__ import annotations

import hashlib
import json
import time
from typing import Any

import numpy as np


class HourlyDriftTracker:
    """Track scientific hash per cycle, detect drift over time."""

    def __init__(self):
        self.records: list[dict] = []

    def record(self, cycle: int, ctx: Any = None) -> dict:
        """Record one cycle's scientific hash and fingerprints."""
        from core.scientific_hash import compute_scientific_hash
        from core.pipeline_fingerprint import PipelineFingerprint

        fp = PipelineFingerprint()
        fp.station_count = 17

        rec = {
            "cycle": cycle,
            "timestamp": time.time(),
            "fingerprint": fp.compute()[:16],
            "tensor_hash": "",
            "prediction_hash": "",
        }

        if ctx:
            tensors = getattr(ctx, "tensor_data", None) or []
            predictions = getattr(ctx, "predictions", None) or []
            evidence = getattr(ctx, "evidence_list", None) or []

            rec["tensor_hash"] = hashlib.sha256(
                str([t.tensor.tobytes() if hasattr(t, "tensor") and hasattr(t.tensor, "tobytes") else str(t) for t in tensors]).encode()
            ).hexdigest()[:16]

            rec["prediction_hash"] = compute_scientific_hash(
                prediction_list=[{
                    "detection_prob": getattr(p, "detection_prob", 0),
                    "azimuth_deg": getattr(p, "azimuth_deg", 0),
                } for p in predictions],
            )[:16]

        self.records.append(rec)
        return rec

    def analyze(self) -> dict:
        """Detect drift across records."""
        if len(self.records) < 2:
            return {"verdict": "PASS (single record)", "n_records": len(self.records)}

        stable = True
        first = self.records[0]
        for r in self.records[1:]:
            if r["tensor_hash"] != first["tensor_hash"]:
                stable = False
            if r["prediction_hash"] != first["prediction_hash"]:
                stable = False
            if r["fingerprint"] != first["fingerprint"]:
                stable = False

        return {
            "verdict": "PASS" if stable else "DRIFT DETECTED",
            "n_records": len(self.records),
            "fingerprint_stable": all(r["fingerprint"] == self.records[0]["fingerprint"] for r in self.records[1:]),
            "tensor_stable": all(r["tensor_hash"] == self.records[0]["tensor_hash"] for r in self.records[1:]),
            "prediction_stable": all(r["prediction_hash"] == self.records[0]["prediction_hash"] for r in self.records[1:]),
        }


def generate_report(analysis: dict, records: list[dict]) -> str:
    lines = [
        "# HOURLY DRIFT REPORT",
        "",
        f"**Verdict:** {analysis.get('verdict', '?')}",
        f"**Records:** {analysis.get('n_records', 0)}",
        "",
        "| Cycle | Time | Fingerprint | Tensor Hash | Pred Hash | Drift |",
        "|-------|------|-------------|-------------|-----------|-------|",
    ]
    first = records[0] if records else {}
    for r in records:
        drift = "NO"
        if r.get("tensor_hash") != first.get("tensor_hash"):
            drift = "YES"
        ts = time.strftime("%H:%M", time.localtime(r.get("timestamp", 0)))
        lines.append(
            f"| {r['cycle']} | {ts} | `{r['fingerprint'][:12]}` | `{r['tensor_hash'][:12]}` | `{r['prediction_hash'][:12]}` | {drift} |"
        )
    lines.append("")
    return "\n".join(lines)
