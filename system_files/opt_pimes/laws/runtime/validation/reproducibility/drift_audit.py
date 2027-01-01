"""
Drift Audit — measure drift between first and last reproducibility run.
"""
from __future__ import annotations

from typing import Any

import numpy as np


def audit_tensor_drift(run1: dict, runN: dict) -> dict:
    """Compare tensors between first and last run."""
    tensors1 = run1.get("tensors", [])
    tensorsN = runN.get("tensors", [])
    result = {"drift_detected": False, "rmse_max": 0.0, "details": []}

    if len(tensors1) != len(tensorsN):
        result["drift_detected"] = True
        result["details"].append(f"count mismatch: {len(tensors1)} vs {len(tensorsN)}")
        return result

    for i in range(min(len(tensors1), len(tensorsN))):
        a = tensors1[i]
        b = tensorsN[i]
        if not hasattr(a, "tobytes") or not hasattr(b, "tobytes"):
            continue
        diff = a.astype(np.float64) - b.astype(np.float64)
        rmse = float(np.sqrt(np.mean(diff ** 2)))
        if rmse > 1e-12:
            result["drift_detected"] = True
            result["details"].append(f"tensor[{i}] rmse={rmse:.2e}")
        result["rmse_max"] = max(result["rmse_max"], rmse)

    return result


def audit_prediction_drift(run1: dict, runN: dict) -> dict:
    preds1 = run1.get("predictions", [])
    predsN = runN.get("predictions", [])
    result = {"drift_detected": False, "delta_max": 0.0, "details": []}

    if len(preds1) != len(predsN):
        result["drift_detected"] = True
        result["details"].append(f"count mismatch: {len(preds1)} vs {len(predsN)}")

    for i in range(min(len(preds1), len(predsN))):
        for key in ["detection_prob", "azimuth_deg", "gate_value"]:
            v1 = preds1[i].get(key, 0)
            vN = predsN[i].get(key, 0)
            delta = abs(v1 - vN)
            if delta > 1e-12:
                result["drift_detected"] = True
                result["details"].append(f"pred[{i}].{key} delta={delta:.2e}")
            result["delta_max"] = max(result["delta_max"], float(delta))

    return result


def generate_drift_report(
    tensor_drift: dict, pred_drift: dict, fusion_match: bool,
) -> str:
    lines = [
        "# DRIFT AUDIT REPORT",
        "",
        "## Tensor Drift",
        "",
        f"- Drift detected: {tensor_drift.get('drift_detected', False)}",
        f"- RMSE max: {tensor_drift.get('rmse_max', 0):.2e}",
    ]
    for d in tensor_drift.get("details", []):
        lines.append(f"- {d}")

    lines.extend([
        "",
        "## Prediction Drift",
        "",
        f"- Drift detected: {pred_drift.get('drift_detected', False)}",
        f"- Delta max: {pred_drift.get('delta_max', 0):.2e}",
    ])
    for d in pred_drift.get("details", []):
        lines.append(f"- {d}")

    lines.extend([
        "",
        "## Fusion Drift",
        "",
        f"- Identical: {fusion_match}",
        "",
    ])
    return "\n".join(lines)


def generate_repeatability_statistics(all_runs: list[dict]) -> str:
    lines = [
        "# REPEATABILITY STATISTICS",
        "",
        f"**Total runs:** {len(all_runs)}",
        f"**With predictions:** {sum(1 for r in all_runs if r.get('predictions'))}",
        "",
        "## Per-run Summary",
        "",
        "| Run | Elapsed (s) | Predictions | Tensors | Fusion Decision |",
        "|-----|-------------|-------------|---------|-----------------|",
    ]
    for r in all_runs:
        fusion = r.get("fusion", {})
        fd = fusion.get("decision", "N/A") if isinstance(fusion, dict) else "N/A"
        lines.append(
            f"| {r.get('run', 0)} | {r.get('elapsed_s', 0):.2f} "
            f"| {len(r.get('predictions', []))} | {len(r.get('tensors', []))} | {fd} |"
        )

    # Aggregate statistics on probabilities
    probs = []
    for r in all_runs:
        for p in r.get("predictions", []):
            probs.append(p.get("detection_prob", 0))
    if probs:
        arr = np.array(probs)
        lines.extend([
            "",
            "## Aggregate Statistics",
            "",
            "| Metric | Value |",
            "|--------|-------|",
            f"| Mean Probability | {float(np.mean(arr)):.6f} |",
            f"| Median Probability | {float(np.median(arr)):.6f} |",
            f"| Std | {float(np.std(arr)):.6f} |",
            f"| Variance | {float(np.var(arr)):.6e} |",
            f"| Min | {float(np.min(arr)):.6f} |",
            f"| Max | {float(np.max(arr)):.6f} |",
            f"| 95th Percentile | {float(np.percentile(arr, 95)):.6f} |",
            f"| 99th Percentile | {float(np.percentile(arr, 99)):.6f} |",
            "",
        ])
    return "\n".join(lines)
