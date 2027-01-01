"""
Multi-machine reproducibility — compare outputs across machines.
Output: MULTI_MACHINE_REPRODUCIBILITY.md
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np


def hash_artifact(artifact: Any) -> str:
    """Deterministic hash for any artifact type."""
    h = hashlib.sha256()
    if artifact is None:
        h.update(b"\x00")
    elif hasattr(artifact, "tobytes"):
        h.update(artifact.tobytes())
    elif isinstance(artifact, (dict, list)):
        h.update(json.dumps(artifact, sort_keys=True, default=str).encode())
    else:
        h.update(str(artifact).encode())
    return h.hexdigest()[:32]


def compare_machines(
    machine_results: dict[str, dict[str, Any]],
    tolerance: float = 1e-12,
) -> dict:
    """Compare results from multiple machines.

    Args:
        machine_results: {machine_name: {tensor: [], prediction: [], fusion: {}}}
        tolerance: Numerical comparison tolerance.
    Returns:
        Comparison result dict.
    """
    machines = list(machine_results.keys())
    comparisons: list[dict] = []
    all_match = True
    tensor_match = True
    pred_match = True

    if len(machines) < 2:
        return {
            "n_machines": len(machines),
            "all_match": True,
            "comparisons": [],
            "verdict": "PASS (single machine only)",
        }

    baseline_machine = machines[0]
    baseline = machine_results[baseline_machine]

    for i in range(1, len(machines)):
        other = machine_results[machines[i]]
        comp = {"machine_a": baseline_machine, "machine_b": machines[i], "match": True, "details": []}

        # Compare tensors
        bt = baseline.get("tensors", [])
        ot = other.get("tensors", [])
        if len(bt) != len(ot):
            comp["match"] = False
            comp["details"].append(f"tensor count: {len(bt)} vs {len(ot)}")
        for j in range(min(len(bt), len(ot))):
            if hasattr(bt[j], "tobytes") and hasattr(ot[j], "tobytes"):
                diff = bt[j].astype(np.float64) - ot[j].astype(np.float64)
                rmse = float(np.sqrt(np.mean(diff ** 2)))
                if rmse > tolerance:
                    comp["match"] = False
                    tensor_match = False
                    comp["details"].append(f"tensor[{j}] rmse={rmse:.2e}")
            else:
                if hash_artifact(bt[j]) != hash_artifact(ot[j]):
                    comp["match"] = False
                    tensor_match = False
                    comp["details"].append(f"tensor[{j}] hash mismatch")

        # Compare predictions
        bp = baseline.get("predictions", [])
        op = other.get("predictions", [])
        if len(bp) != len(op):
            comp["match"] = False
            comp["details"].append(f"prediction count: {len(bp)} vs {len(op)}")
        for j in range(min(len(bp), len(op))):
            for key in ["detection_prob", "azimuth_deg", "gate_value"]:
                bv = bp[j].get(key, 0) if isinstance(bp[j], dict) else 0
                ov = op[j].get(key, 0) if isinstance(op[j], dict) else 0
                if abs(bv - ov) > tolerance:
                    comp["match"] = False
                    pred_match = False
                    comp["details"].append(f"pred[{j}].{key}: {bv} vs {ov}")

        if not comp["match"]:
            all_match = False
        comparisons.append(comp)

    return {
        "n_machines": len(machines),
        "all_match": all_match,
        "tensor_match": tensor_match,
        "prediction_match": pred_match,
        "comparisons": comparisons,
        "verdict": "PASS" if all_match else "FAIL",
    }


def generate_report(result: dict) -> str:
    lines = [
        "# MULTI-MACHINE REPRODUCIBILITY",
        "",
        f"**Verdict:** {result.get('verdict', '?')}",
        f"**Machines:** {result.get('n_machines', 0)}",
        "",
    ]
    for comp in result.get("comparisons", []):
        lines.extend([
            f"### {comp['machine_a']} vs {comp['machine_b']}",
            "",
            f"- Match: {comp['match']}",
        ])
        for d in comp.get("details", []):
            lines.append(f"- {d}")
        lines.append("")
    return "\n".join(lines)
