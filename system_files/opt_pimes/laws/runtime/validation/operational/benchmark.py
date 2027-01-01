"""
Benchmark — operational latency, throughput, resource usage.
Output: OPERATIONAL_BENCHMARK.md
"""
from __future__ import annotations

import time
from typing import Any


def benchmark_pipeline(n_runs: int = 3, warmup: int = 1) -> dict:
    """Benchmark pipeline timing."""
    import service_config as cfg
    from core.runtime_kernel import RuntimeKernel
    from core.runtime_context import RuntimeContext

    times: list[float] = []
    tensor_times: list[float] = []
    inf_times: list[float] = []

    for i in range(n_runs + warmup):
        k = RuntimeKernel()
        k.configuration = cfg.get_config()
        k.configuration["year"] = 2026
        k.configuration["month"] = 6
        k.configuration["day"] = 11
        k.configuration["validation"] = {"max_age_days": 366}
        k.initialize()

        runner = k._build_runner()
        ctx = RuntimeContext()
        ctx.pipeline.config = k.configuration

        t0 = time.perf_counter()
        for stage in runner._stages:
            name = type(stage).__name__
            st = time.perf_counter()
            stage.execute(ctx)
            elapsed = time.perf_counter() - st
            if "Tensor" in name:
                tensor_times.append(elapsed)
            elif "Inference" in name:
                inf_times.append(elapsed)
        times.append(time.perf_counter() - t0)

    # Skip warmup
    data_times = times[warmup:] if len(times) > warmup else times
    data_tensor = tensor_times[warmup:] if len(tensor_times) > warmup else tensor_times
    data_inf = inf_times[warmup:] if len(inf_times) > warmup else inf_times

    return {
        "n_runs": len(data_times),
        "pipeline_mean_s": sum(data_times) / len(data_times) if data_times else 0,
        "pipeline_min_s": min(data_times) if data_times else 0,
        "pipeline_max_s": max(data_times) if data_times else 0,
        "tensor_mean_s": sum(data_tensor) / len(data_tensor) if data_tensor else 0,
        "inference_mean_s": sum(data_inf) / len(data_inf) if data_inf else 0,
    }


def generate_report(bench: dict) -> str:
    lines = [
        "# OPERATIONAL BENCHMARK",
        "",
        f"**Runs:** {bench.get('n_runs', 0)}",
        "",
        "## Pipeline",
        "",
        f"| Metric | Value |",
        "|--------|-------|",
        f"| Mean | {bench.get('pipeline_mean_s', 0):.3f}s |",
        f"| Min | {bench.get('pipeline_min_s', 0):.3f}s |",
        f"| Max | {bench.get('pipeline_max_s', 0):.3f}s |",
        f"| Tensor | {bench.get('tensor_mean_s', 0):.3f}s |",
        f"| Inference | {bench.get('inference_mean_s', 0):.3f}s |",
        "",
    ]
    return "\n".join(lines)
