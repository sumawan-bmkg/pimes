"""
Root Cause Analyzer — trace reproducibility failure to its source.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any


def analyze(
    all_runs: list[dict],
    tensor_stats: dict,
    pred_stats: dict,
    fusion_stats: dict,
) -> dict:
    """Analyze root cause of reproducibility failure."""
    causes: list[dict] = []

    # Tensor divergence
    if not tensor_stats.get("all_identical", True):
        for failure in tensor_stats.get("failures", []):
            causes.append({
                "stage": "Tensor",
                "artifact": "tensor",
                "detail": failure,
                "module": "V2TensorGenerator / CWT",
                "action": "Inspect CWT output and edge-padding consistency",
            })

    # Prediction divergence
    if not pred_stats.get("all_identical", True):
        for failure in pred_stats.get("failures", []):
            causes.append({
                "stage": "Inference",
                "artifact": "prediction",
                "detail": failure,
                "module": "PimesNet / EfficientNet",
                "action": "Check torch.no_grad() and deterministic algorithm flag",
            })

    # Fusion divergence
    if not fusion_stats.get("all_identical", True):
        for failure in fusion_stats.get("failures", []):
            causes.append({
                "stage": "Fusion",
                "artifact": "fusion",
                "detail": failure,
                "module": "FusionEngine / WeightedAverageFusion",
                "action": "Check evidence ordering and weight computation",
            })

    # Run timing variance
    if len(all_runs) >= 3:
        times = [r.get("elapsed_s", 0) for r in all_runs]
        mean_t = sum(times) / len(times)
        max_var = max((t - mean_t) ** 2 for t in times) if mean_t > 0 else 0
        if max_var > (mean_t * 0.5) ** 2:
            causes.append({
                "stage": "System",
                "artifact": "timing",
                "detail": f"High timing variance: {max_var:.2f}",
                "module": "OS scheduling / CPU throttling",
                "action": "Pin CPU affinity, disable turbo boost",
            })

    return {
        "causes": causes,
        "verdict": "PASS" if not causes else "REVIEW",
    }


def generate_report(analysis: dict) -> str:
    lines = [
        "# ROOT CAUSE REPRODUCIBILITY REPORT",
        "",
        f"**Verdict:** {analysis.get('verdict', 'PASS')}",
        "",
    ]
    if not analysis.get("causes"):
        lines.append("No reproducibility issues detected. Pipeline is deterministic.")
        lines.append("")
    else:
        lines.append("## Detected Issues")
        lines.append("")
        for c in analysis["causes"]:
            lines.extend([
                f"### {c.get('stage', '?')} / {c.get('artifact', '?')}",
                "",
                f"- Detail: {c.get('detail', '')}",
                f"- Module: {c.get('module', '')}",
                f"- Recommended action: {c.get('action', '')}",
                "",
            ])
    return "\n".join(lines)
