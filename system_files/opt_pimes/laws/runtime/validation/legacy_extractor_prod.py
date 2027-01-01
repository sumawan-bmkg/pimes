"""
LegacyExtractorProd — calls REAL legacy entry point inference.py:run_inference().

Independent path: run_inference() → generate_runtime_tensor() → RuntimePredictor → V95PimesInference.
NOT shared with new runtime code.

Only works on production server (requires read_604rcsv_new_python in intial/).
"""
from __future__ import annotations

import sys
import time
import hashlib
import importlib
from pathlib import Path
from typing import Any

import numpy as np

from .config import RUNTIME_ROOT, PROJECT_ROOT
from .legacy_extractor import ArtifactCollection


class LegacyExtractorProd:
    """Call REAL legacy run_inference() for certification.

    Lazy-imports inference.py to avoid import order issues.
    """

    def __init__(self, model=None):
        self._inf_module = None
        self._pred_cache = {}

    def _ensure_path(self):
        if str(RUNTIME_ROOT) not in sys.path:
            sys.path.insert(0, str(RUNTIME_ROOT))
        for subdir in ["core", "tensor_generation"]:
            p = str(PROJECT_ROOT / "preprocessing_bundle" / subdir)
            if p not in sys.path:
                sys.path.insert(0, p)
        initial = PROJECT_ROOT / "intial"
        if initial.exists() and str(initial) not in sys.path:
            sys.path.insert(0, str(initial))

    def run(
        self,
        checkpoint_path: str,
        year: int,
        month: int,
        day: int,
        station_code: str,
        data_root: str,
        kp_norm: float = 0.0,
        dst_norm: float = 0.0,
    ) -> ArtifactCollection:
        """Run legacy inference via run_inference().

        Intercepts intermediate artifacts from generate_runtime_tensor
        by monkey-patching at module level (unavoidable with flat functions).
        """
        t0 = time.perf_counter()
        self._ensure_path()

        if self._inf_module is None:
            import inference as inf
            self._inf_module = inf

        art = ArtifactCollection(station=station_code, date=f"{year:04d}-{month:02d}-{day:02d}")

        # Intercept: patch generate_runtime_tensor to capture artifacts
        from generate_runtime_tensor import generate_runtime_tensor as orig_gen

        captured = {}

        def intercept_gen(year, month, day, station, data_root):
            result = orig_gen(year, month, day, station, data_root)
            # generate_runtime_tensor returns (3,128,1440) np.float32 tensor
            captured["tensor"] = result
            return result

        import generate_runtime_tensor as gen_mod
        gen_mod.generate_runtime_tensor = intercept_gen

        # Run legacy inference
        try:
            metadata = self._inf_module.run_inference(
                checkpoint_path=checkpoint_path,
                year=year,
                month=month,
                day=day,
                station_code=station_code,
                data_root=data_root,
                kp_norm=kp_norm,
                dst_norm=dst_norm,
            )
        finally:
            gen_mod.generate_runtime_tensor = orig_gen

        art.tensor = captured.get("tensor")
        if art.tensor is not None:
            art.tensor_shape = art.tensor.shape
            art.tensor_dtype = str(art.tensor.dtype)

        # Extract prediction from metadata dict
        pred = metadata.get("prediction", {})
        art.detection_prob = float(pred.get("detection_prob", 0.0))
        art.detection_class = int(pred.get("detection_class", 0))
        art.azimuth_deg = float(pred.get("azimuth_deg", 0.0))
        art.azimuth_sin = float(pred.get("azimuth_sin", 0.0))
        art.azimuth_cos = float(pred.get("azimuth_cos", 0.0))
        art.gate_value = float(pred.get("gate_value", 0.0))
        art.prediction_dict = pred
        art.timing_ms = time.perf_counter() - t0

        return art
