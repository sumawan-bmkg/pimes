"""
Cold start stability — measure timing and output across cold boots.
Output: COLD_START_REPORT.md
"""
from __future__ import annotations

import hashlib
import time
from typing import Any

import numpy as np


class ColdStartProbe:
    """Measure initialization + pipeline timing for cold/warm start."""

    def __init__(self):
        self.runs: list[dict] = []

    def measure_run(self, config: dict | None = None) -> dict:
        """Execute one cold-start run and return timing."""
        import service_config as cfg
        from core.runtime_kernel import RuntimeKernel
        from core.runtime_context import RuntimeContext

        k = RuntimeKernel()
        k.configuration = cfg.get_config()
        k.configuration["year"] = 2026
        k.configuration["month"] = 6
        k.configuration["day"] = 11
        k.configuration["validation"] = {"max_age_days": 366}
        if config:
            k.configuration.update(config)

        t0 = time.perf_counter()
        k.initialize()
        t_init = time.perf_counter() - t0

        t_pipe = time.perf_counter()
        runner = k._build_runner()
        ctx = RuntimeContext()
        ctx.pipeline.config = k.configuration
        for stage in runner._stages:
            stage.execute(ctx)
        t_pipe = time.perf_counter() - t_pipe

        preds = getattr(ctx, "predictions", None) or []
        tensors = getattr(ctx, "tensor_data", None) or []

        pred_vals = [{
            "station_code": getattr(p, "station_code", ""),
            "detection_prob": getattr(p, "detection_prob", 0),
            "azimuth_deg": getattr(p, "azimuth_deg", 0),
            "gate_value": getattr(p, "gate_value", 0),
        } for p in preds]
        pred_hash = hashlib.sha256(str(pred_vals).encode()).hexdigest()[:16]
        tensor_bytes = b""
        for t in tensors:
            if hasattr(t, "tensor") and hasattr(t.tensor, "tobytes"):
                tensor_bytes += t.tensor.tobytes()
        tensor_hash = hashlib.sha256(tensor_bytes).hexdigest()[:16] if tensor_bytes else "0" * 16

        run = {
            "init_time_s": round(t_init, 3),
            "pipeline_time_s": round(t_pipe, 3),
            "total_time_s": round(t_init + t_pipe, 3),
            "n_predictions": len(preds),
            "n_tensors": len(tensors),
            "prediction_hash": pred_hash,
            "tensor_hash": tensor_hash,
        }
        self.runs.append(run)
        return run

    def analyze(self) -> dict:
        """Analyze cold start runs for timing variance and output stability."""
        if len(self.runs) < 2:
            return {"verdict": "PASS (single run)", "n_runs": len(self.runs)}

        all_pred_identical = all(
            r["prediction_hash"] == self.runs[0]["prediction_hash"]
            for r in self.runs
        )
        all_tensor_identical = all(
            r["tensor_hash"] == self.runs[0]["tensor_hash"]
            for r in self.runs
        )

        init_times = [r["init_time_s"] for r in self.runs]
        pipe_times = [r["pipeline_time_s"] for r in self.runs]

        return {
            "verdict": "PASS" if all_pred_identical and all_tensor_identical else "FAIL",
            "n_runs": len(self.runs),
            "all_predictions_match": all_pred_identical,
            "all_tensors_match": all_tensor_identical,
            "init_time_mean": np.mean(init_times),
            "init_time_std": np.std(init_times),
            "pipeline_time_mean": np.mean(pipe_times),
            "pipeline_time_std": np.std(pipe_times),
        }


def generate_report(analysis: dict, runs: list[dict]) -> str:
    lines = [
        "# COLD START REPORT",
        "",
        f"**Verdict:** {analysis.get('verdict', '?')}",
        f"**Runs:** {analysis.get('n_runs', 0)}",
        "",
        "## Timing",
        "",
        f"- Init time: {analysis.get('init_time_mean', 0):.3f}s +/- {analysis.get('init_time_std', 0):.3f}s",
        f"- Pipeline time: {analysis.get('pipeline_time_mean', 0):.3f}s +/- {analysis.get('pipeline_time_std', 0):.3f}s",
        "",
        "| Run | Init (s) | Pipeline (s) | Total (s) | Predictions | Tensor Hash | Pred Hash |",
        "|-----|----------|--------------|-----------|-------------|-------------|-----------|",
    ]
    for i, r in enumerate(runs):
        lines.append(
            f"| {i + 1} | {r['init_time_s']:.3f} | {r['pipeline_time_s']:.3f} "
            f"| {r['total_time_s']:.3f} | {r['n_predictions']} | `{r['tensor_hash'][:8]}` | `{r['prediction_hash'][:8]}` |"
        )

    lines.extend([
        "",
        "## Stability",
        "",
        f"- Predictions match: {analysis.get('all_predictions_match', False)}",
        f"- Tensors match: {analysis.get('all_tensors_match', False)}",
        "",
    ])
    return "\n".join(lines)
