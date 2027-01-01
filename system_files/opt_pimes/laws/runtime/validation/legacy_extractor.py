"""
LegacyExtractor — runs old inference path and captures all artifacts.
"""
from __future__ import annotations

import sys
import time
import hashlib
from pathlib import Path
from dataclasses import dataclass, field
from typing import Any

import numpy as np

from .config import RUNTIME_ROOT, PROJECT_ROOT


@dataclass
class ArtifactCollection:
    """All scientific artifacts from a single pipeline run."""
    station: str = ""
    date: str = ""
    scenario: str = ""
    raw_h: Any = None
    raw_d: Any = None
    raw_z: Any = None
    raw_shape: tuple = ()
    h_pc3: Any = None
    d_pc3: Any = None
    z_pc3: Any = None
    h_pooled: Any = None
    d_pooled: Any = None
    z_pooled: Any = None
    tensor: Any = None
    tensor_shape: tuple = ()
    tensor_dtype: str = ""
    detection_prob: float = 0.0
    detection_class: int = 0
    azimuth_deg: float = 0.0
    azimuth_sin: float = 0.0
    azimuth_cos: float = 0.0
    gate_value: float = 0.0
    timing_ms: float = 0.0
    prediction_dict: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        d = {}
        for k, v in self.__dict__.items():
            if isinstance(v, np.ndarray):
                d[k] = {"type": "ndarray", "shape": list(v.shape), "dtype": str(v.dtype)}
            elif isinstance(v, tuple):
                d[k] = list(v)
            else:
                d[k] = v
        return d

    def checksums(self) -> dict:
        cs = {}
        for k, v in self.__dict__.items():
            if isinstance(v, np.ndarray):
                cs[k] = hashlib.sha256(v.tobytes()).hexdigest()[:16]
            elif isinstance(v, (float, int, str)):
                cs[k] = hashlib.sha256(str(v).encode()).hexdigest()[:16]
        return cs


class LegacyExtractor:
    """Run legacy pipeline with pre-loaded numpy arrays."""

    def __init__(self, model=None):
        self._ensure_path()
        self._model = model

    def _ensure_path(self):
        if str(RUNTIME_ROOT) not in sys.path:
            sys.path.insert(0, str(RUNTIME_ROOT))
        for subdir in ["core", "tensor_generation"]:
            p = str(PROJECT_ROOT / "preprocessing_bundle" / subdir)
            if p not in sys.path:
                sys.path.insert(0, p)

    def run_from_numpy(
        self,
        station_code: str,
        raw_h: np.ndarray,
        raw_d: np.ndarray,
        raw_z: np.ndarray,
        kp_norm: float = 0.0,
        dst_norm: float = 0.0,
    ) -> ArtifactCollection:
        t0 = time.perf_counter()
        self._ensure_path()

        from signal_processing import GeomagneticSignalProcessor
        from tensor_generator import V2TensorGenerator

        art = ArtifactCollection(station=station_code)
        art.raw_h = raw_h.copy()
        art.raw_d = raw_d.copy()
        art.raw_z = raw_z.copy()
        art.raw_shape = raw_h.shape

        # 1. Signal processing
        processor = GeomagneticSignalProcessor(sampling_rate=1.0)
        r = processor.process_components(raw_h, raw_d, raw_z, apply_pc3=True)
        art.h_pc3 = r["h_pc3"].copy()
        art.d_pc3 = r["d_pc3"].copy()
        art.z_pc3 = r["z_pc3"].copy()

        # 2. Pool
        def pool(sig, ps=60):
            pl = (ps - len(sig) % ps) % ps
            return np.pad(sig, (0, pl), mode="edge").reshape(-1, ps).mean(axis=1)

        h_pool = pool(art.h_pc3)
        d_pool = pool(art.d_pc3)
        z_pool = pool(art.z_pc3)
        art.h_pooled = h_pool.copy()
        art.d_pooled = d_pool.copy()
        art.z_pooled = z_pool.copy()

        # 3. CWT tensor
        gen = V2TensorGenerator()
        h_cwt = gen.extract_cwt_tensor(h_pool)
        d_cwt = gen.extract_cwt_tensor(d_pool)
        z_cwt = gen.extract_cwt_tensor(z_pool)
        tensor = np.stack([h_cwt, d_cwt, z_cwt], axis=0).astype(np.float32)
        art.tensor = tensor.copy()
        art.tensor_shape = tensor.shape
        art.tensor_dtype = str(tensor.dtype)

        # 4. Inference (use cached model)
        import torch
        from torch_utils import prepare_cosmic_inputs

        if self._model is None:
            from load_model import load_model
            self._model = load_model(
                checkpoint_path="/opt/pimes/laws/checkpoints/v95_pimes_champion.pth",
                device="cpu",
            )

        x_img = torch.from_numpy(tensor).unsqueeze(0).float()
        x_cosmic = prepare_cosmic_inputs(kp_norm=kp_norm, dst_norm=dst_norm)
        from app.utils.prior_loader import get_prior_for_station
        sid_int, prior_vec = get_prior_for_station(station_code, device="cpu")
        sid = torch.tensor([sid_int], dtype=torch.long)
        prior = prior_vec.unsqueeze(0).float()

        pred = self._model.predict(x_img, x_cosmic, sid, prior)

        art.detection_prob = float(pred.get("detection_prob", 0.0))
        art.detection_class = int(pred.get("detection_class", 0))
        art.azimuth_deg = float(pred.get("azimuth_deg", 0.0))
        art.azimuth_sin = float(pred.get("azimuth_sin", 0.0))
        art.azimuth_cos = float(pred.get("azimuth_cos", 0.0))
        art.gate_value = float(pred.get("gate_value", 0.0))
        art.prediction_dict = {
            k: float(v) if isinstance(v, (float, int)) else v
            for k, v in pred.items()
        }
        art.timing_ms = (time.perf_counter() - t0) * 1000

        return art
