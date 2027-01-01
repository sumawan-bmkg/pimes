"""
NewExtractorProd — calls REAL new entry point RuntimeKernel.run().

Independent path: RuntimeKernel.run() → PipelineRunner → 16 stages.
NOT shared with legacy runtime code.
"""
from __future__ import annotations

import sys
import time
import hashlib
from pathlib import Path
from typing import Any

import numpy as np

from .config import RUNTIME_ROOT, PROJECT_ROOT
from .legacy_extractor import ArtifactCollection


class NewExtractorProd:
    """Call real RuntimeKernel.run() for certification.

    Captures all stage outputs from RuntimeContext after execution.
    """

    def __init__(self):
        self._kernel_module = None

    def _ensure_path(self):
        if str(RUNTIME_ROOT) not in sys.path:
            sys.path.insert(0, str(RUNTIME_ROOT))

    def run(
        self,
        checkpoint_path: str = "/opt/pimes/laws/checkpoints/v95_pimes_champion.pth",
        year: int = 2025,
        month: int = 1,
        day: int = 1,
        station_code: str = "ALR",
        data_root: str = "",
        kp_norm: float = 0.0,
        dst_norm: float = 0.0,
    ) -> ArtifactCollection:
        """Run new pipeline via RuntimeKernel.

        After run(), extracts artifacts from context for comparison.
        """
        t0 = time.perf_counter()
        self._ensure_path()

        from core.runtime_kernel import RuntimeKernel

        kernel = RuntimeKernel(
            checkpoint_path=checkpoint_path,
            year=year,
            month=month,
            day=day,
            station_codes=[station_code],
            data_root=data_root,
            kp_norm=kp_norm,
            dst_norm=dst_norm,
        )
        kernel.initialize()
        kernel.run()

        # Extract from context
        ctx = kernel.context
        art = ArtifactCollection(
            station=station_code,
            date=f"{year:04d}-{month:02d}-{day:02d}",
        )

        # Tensor from context
        if hasattr(ctx, "tensor_data") and ctx.tensor_data:
            td = ctx.tensor_data[0]
            art.tensor = td.tensor
            art.tensor_shape = td.tensor.shape
            art.tensor_dtype = td.tensor_dtype

        # Prediction from context
        if hasattr(ctx, "predictions") and ctx.predictions:
            pred = ctx.predictions[0]
            art.detection_prob = float(getattr(pred, "detection_prob", getattr(pred, "probability", 0.0)))
            art.detection_class = int(getattr(pred, "detection_class", 0))
            art.azimuth_deg = float(getattr(pred, "azimuth_deg", 0.0))
            art.azimuth_sin = float(getattr(pred, "azimuth_sin", 0.0))
            art.azimuth_cos = float(getattr(pred, "azimuth_cos", 0.0))
            art.gate_value = float(getattr(pred, "gate_value", 0.0))

        # Signal artifacts
        if hasattr(ctx, "preprocessed_signals") and ctx.preprocessed_signals:
            sig = ctx.preprocessed_signals[0]
            if sig.h_signal is not None:
                art.h_pooled = np.array(sig.h_signal)
                art.h_pc3 = np.array(sig.h_signal)  # proxy (same array in current impl)
            if sig.d_signal is not None:
                art.d_pooled = np.array(sig.d_signal)
            if sig.z_signal is not None:
                art.z_pooled = np.array(sig.z_signal)

        art.timing_ms = (time.perf_counter() - t0) * 1000
        return art
