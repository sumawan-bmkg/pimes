"""
Stability analysis — compare tensors, predictions, fusion across runs.
"""
from __future__ import annotations

import time
from pathlib import Path
from typing import Any

import numpy as np


def compute_tensor_stats(all_tensors: list[list], tolerance: float = 1e-12) -> dict:
    """Compare tensor arrays across runs."""
    stats = {
        "n_runs": len(all_tensors),
        "n_tensors_per_run": [],
        "rmse_max": 0.0,
        "rmse_mean": 0.0,
        "mae_max": 0.0,
        "cosine_min": 1.0,
        "max_diff": 0.0,
        "mean_diff": 0.0,
        "all_identical": True,
        "failures": [],
    }

    for i, tensors in enumerate(all_tensors):
        stats["n_tensors_per_run"].append(len(tensors))

    # Compare run 0 vs each other run
    if len(all_tensors) >= 2:
        baseline = all_tensors[0]
        for i in range(1, len(all_tensors)):
            target = all_tensors[i]
            if len(baseline) != len(target):
                stats["failures"].append(f"run {i}: tensor count mismatch")
                stats["all_identical"] = False
                continue
            for j in range(min(len(baseline), len(target))):
                a = baseline[j]
                b = target[j]
                if not hasattr(a, "tobytes") or not hasattr(b, "tobytes"):
                    stats["failures"].append(f"run {i} tensor {j}: not array")
                    continue
                if a.shape != b.shape:
                    stats["failures"].append(f"run {i} tensor {j}: shape {a.shape} vs {b.shape}")
                    continue
                diff = a.astype(np.float64) - b.astype(np.float64)
                rmse = float(np.sqrt(np.mean(diff ** 2)))
                mae = float(np.mean(np.abs(diff)))
                maxd = float(np.max(np.abs(diff)))
                cosine_n = np.dot(a.flatten(), b.flatten())
                cosine_d = np.linalg.norm(a) * np.linalg.norm(b)
                cosine = float(cosine_n / cosine_d) if cosine_d > 0 else 1.0

                stats["rmse_max"] = max(stats["rmse_max"], rmse)
                stats["mae_max"] = max(stats["mae_max"], mae)
                stats["max_diff"] = max(stats["max_diff"], maxd)
                stats["cosine_min"] = min(stats["cosine_min"], cosine)

                if rmse > tolerance:
                    stats["all_identical"] = False
                    stats["failures"].append(
                        f"run {i} tensor {j}: rmse={rmse:.2e} > {tolerance:.0e}"
                    )

    return stats


def compute_prediction_stats(all_predictions: list[list]) -> dict:
    """Compare prediction dicts across runs."""
    stats = {
        "n_runs": len(all_predictions),
        "all_identical": True,
        "probability_rmse": 0.0,
        "probability_max_delta": 0.0,
        "azimuth_rmse": 0.0,
        "azimuth_max_delta": 0.0,
        "failures": [],
    }

    if len(all_predictions) < 2:
        return stats

    baseline = all_predictions[0]
    for i in range(1, len(all_predictions)):
        target = all_predictions[i]
        if len(baseline) != len(target):
            stats["failures"].append(f"prediction count mismatch run {i}")
            stats["all_identical"] = False
            continue
        for j in range(min(len(baseline), len(target))):
            bp = baseline[j]
            tp = target[j]
            for key in ["detection_prob", "azimuth_deg", "gate_value"]:
                bv = bp.get(key, 0)
                tv = tp.get(key, 0)
                delta = abs(bv - tv)
                if delta > 1e-12:
                    stats["failures"].append(f"run {i} pred {j} {key}: {bv} vs {tv}")
                    stats["all_identical"] = False

    return stats


def compute_fusion_stats(all_fusions: list) -> dict:
    stats = {
        "n_runs": len(all_fusions),
        "all_identical": True,
        "failures": [],
    }
    if len(all_fusions) < 2:
        return stats
    baseline = _fusion_to_dict(all_fusions[0])
    for i in range(1, len(all_fusions)):
        target = _fusion_to_dict(all_fusions[i])
        for key in ["decision", "max_probability", "strategy", "stations_contributing"]:
            bv = baseline.get(key)
            tv = target.get(key)
            if bv != tv:
                stats["failures"].append(f"run {i} fusion {key}: {bv} vs {tv}")
                stats["all_identical"] = False
    return stats


def _fusion_to_dict(f: Any) -> dict:
    if hasattr(f, "__dict__"):
        return f.__dict__
    if isinstance(f, dict):
        return f
    return {}


def generate_stability_report(
    tensor_stats: dict, pred_stats: dict, fusion_stats: dict,
) -> str:
    lines = [
        "# STABILITY ANALYSIS",
        "",
        "## Tensor Stability",
        "",
        f"- All identical: {tensor_stats.get('all_identical', False)}",
        f"- RMSE max: {tensor_stats.get('rmse_max', 0):.2e}",
        f"- MAE max: {tensor_stats.get('mae_max', 0):.2e}",
        f"- Max diff: {tensor_stats.get('max_diff', 0):.2e}",
        f"- Cosine min: {tensor_stats.get('cosine_min', 1.0):.10f}",
        "",
    ]
    if tensor_stats.get("failures"):
        lines.append("### Failures")
        for f in tensor_stats["failures"]:
            lines.append(f"- {f}")
        lines.append("")

    lines.extend([
        "## Prediction Stability",
        "",
        f"- All identical: {pred_stats.get('all_identical', False)}",
        "",
    ])
    if pred_stats.get("failures"):
        lines.append("### Failures")
        for f in pred_stats["failures"]:
            lines.append(f"- {f}")
        lines.append("")

    lines.extend([
        "## Fusion Stability",
        "",
        f"- All identical: {fusion_stats.get('all_identical', False)}",
        "",
    ])
    if fusion_stats.get("failures"):
        lines.append("### Failures")
        for f in fusion_stats["failures"]:
            lines.append(f"- {f}")
        lines.append("")

    return "\n".join(lines)
