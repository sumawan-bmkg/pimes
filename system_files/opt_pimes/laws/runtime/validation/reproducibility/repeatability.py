"""
Repeatability Runner — execute pipeline N times, collect artifacts.
"""
from __future__ import annotations

import hashlib
import random
import time
from pathlib import Path
from typing import Any

import numpy as np


class RepeatabilityRunner:
    """Run RuntimeKernel N times and collect all artifacts per run.

    Config:
        runs: total runs (including warmup)
        warmup_runs: runs excluded from analysis
        seed: base seed (incremented per run)
    """

    def __init__(self, n_runs: int = 10, warmup_runs: int = 1,
                 config_path: str = "", deterministic_mode: bool = True):
        self.n_runs = n_runs
        self.warmup_runs = warmup_runs
        self.config_path = config_path or ""
        self.deterministic_mode = deterministic_mode

        # Results storage: list of dicts
        self.runs: list[dict[str, Any]] = []

    @property
    def effective_runs(self) -> int:
        return max(0, self.n_runs - self.warmup_runs)

    def run(self) -> list[dict[str, Any]]:
        """Execute pipeline N times."""
        self.runs = []
        base_seed = int(time.time() * 1000) % 100000

        for i in range(self.n_runs):
            seed = base_seed + i

            # Set deterministic seeds
            random.seed(seed)
            try:
                np.random.seed(seed)
            except Exception:
                pass
            try:
                import torch
                torch.manual_seed(seed)
                if torch.cuda.is_available():
                    torch.cuda.manual_seed_all(seed)
            except Exception:
                pass

            run_data = self._single_run(seed, i)
            self.runs.append(run_data)

            is_warmup = i < self.warmup_runs
            tag = "WARMUP" if is_warmup else "DATA"
            yield {"run": i + 1, "tag": tag, "seed": seed, "data": run_data}

    def _single_run(self, seed: int, run_idx: int) -> dict[str, Any]:
        """Execute one pipeline run. Returns extracted artifacts."""
        import service_config as cfg
        from core.runtime_kernel import RuntimeKernel
        from core.runtime_context import RuntimeContext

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
            sr = stage.execute(ctx)
        elapsed = time.perf_counter() - t0

        # Extract artifacts
        preds_list = []
        predictions = getattr(ctx, "predictions", None) or []
        for p in predictions:
            preds_list.append({
                "station_code": getattr(p, "station_code", ""),
                "detection_prob": float(getattr(p, "detection_prob", 0)),
                "azimuth_deg": float(getattr(p, "azimuth_deg", 0)),
                "gate_value": float(getattr(p, "gate_value", 0)),
            })

        tensor_list = []
        tensor_data = getattr(ctx, "tensor_data", None) or []
        for t in tensor_data:
            if hasattr(t, "tensor") and t.tensor is not None:
                tensor_list.append(t.tensor)

        evidence_list = getattr(ctx, "evidence_list", None) or []

        fusion_result = getattr(ctx, "fusion", None)
        fusion_dict = {}
        if fusion_result:
            if hasattr(fusion_result, "result") and fusion_result.result:
                fusion_dict = fusion_result.result

        return {
            "run": run_idx,
            "seed": seed,
            "elapsed_s": elapsed,
            "predictions": preds_list,
            "tensors": tensor_list,
            "evidence": evidence_list,
            "fusion": fusion_dict,
            "n_stations": len(tensor_data) if tensor_data else 0,
        }
