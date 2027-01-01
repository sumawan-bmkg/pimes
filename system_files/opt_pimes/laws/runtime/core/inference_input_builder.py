"""
InferenceInputBuilder — assembles complete model input from validated tensors + context.

Model LAWS input expands to multi-modal:
  image + graph + temporal + cosmic + station prior + metadata

This component builds the full input package.
Stage orchestration stays in InferenceStage.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class CosmicParams:
    """Space weather parameters for model input.

    Expandable — add fields without changing API.
    """
    kp: float = 0.0
    dst: float = 0.0
    f10_7: float = 0.0
    ae: float = 0.0
    sym_h: float = 0.0
    ap: float = 0.0
    solar_wind_speed: float = 0.0
    imf_bz: float = 0.0

    def as_tensor(self) -> tuple:
        return (self.kp, self.dst, self.f10_7, self.ae, self.sym_h, self.ap,
                self.solar_wind_speed, self.imf_bz)


@dataclass(frozen=True)
class StationPrior:
    """Prior probability and station metadata."""
    station_code: str = ""
    prior_vector: Any = None
    source: str = "default"
    generated_at: str = ""
    latitude: float = 0.0
    longitude: float = 0.0
    elevation: float = 0.0
    tectonic_zone: str = ""
    distance_to_fault_km: float = 0.0
    instrument_generation: str = ""
    noise_score: float = 0.0
    historical_anomaly_rate: float = 0.0
    station_sensitivity: float = 1.0


@dataclass
class ModelInput:
    """Complete multi-modal input package for PIMES model inference.

    Structured sections mirror future LAWS / ST-LAF input:
      - image:    (C, H, W) tensor
      - graph:    spatial / adjacency features
      - temporal: sequential / memory features
      - cosmic:   space weather parameters
      - station:  prior + metadata
      - metadata: provenance
    """
    station_code: str = ""

    # Input sections (multi-modal)
    image: Any = None              # numpy (C, H, W)
    graph_data: Any = None         # adjacency / edge features
    temporal_data: Any = None      # temporal memory / sequence features

    # Scalar inputs
    cosmic_params: CosmicParams = field(default_factory=CosmicParams)
    station_prior: StationPrior = field(default_factory=StationPrior)

    # Provenance
    metadata: dict = field(default_factory=dict)
    build_duration_ms: float = 0.0

    def to_model_dict(self) -> dict:
        """Format for model forward pass. Returns dict of tensors."""
        import numpy as np
        return {
            "image": self.image if self.image is not None else np.zeros((3, 128, 1440), dtype=np.float32),
            "cosmic": np.array(self.cosmic_params.as_tensor()[:2], dtype=np.float32),
            "prior": self.station_prior.prior_vector if self.station_prior.prior_vector is not None else np.zeros(1, dtype=np.float32),
        }


class InferenceInputBuilder:
    """Build complete ModelInput from TensorData + context.

    Can be extended without changing InferenceEngine.
    """

    def __init__(self, default_cosmic: CosmicParams | None = None):
        self._default_cosmic = default_cosmic or CosmicParams()

    def build(
        self,
        tensor: Any,
        station_code: str,
        cosmic: CosmicParams | None = None,
        prior: StationPrior | None = None,
        graph_data: Any = None,
        temporal_data: Any = None,
        extra_metadata: dict | None = None,
    ) -> ModelInput:
        """Build one ModelInput for a single station."""
        t0 = time.perf_counter()

        import numpy as np
        if hasattr(tensor, "tensor"):
            image = tensor.tensor if tensor.tensor is not None else np.zeros((3, 256, 256), dtype=np.float32)
        else:
            image = tensor if isinstance(tensor, np.ndarray) else np.zeros((3, 256, 256), dtype=np.float32)

        cos = cosmic or self._default_cosmic
        pri = prior or StationPrior(station_code=station_code)

        elapsed = (time.perf_counter() - t0) * 1000

        meta = {
            "station": station_code,
            "cosmic": str(cos.as_tensor()),
            "prior_source": pri.source,
            "image_shape": str(image.shape) if hasattr(image, "shape") else "?",
        }
        if extra_metadata:
            meta.update(extra_metadata)

        return ModelInput(
            station_code=station_code,
            image=image,
            graph_data=graph_data,
            temporal_data=temporal_data,
            cosmic_params=cos,
            station_prior=pri,
            metadata=meta,
            build_duration_ms=elapsed,
        )

    def build_batch(
        self,
        tensors: list,
        station_codes: list[str],
        cosmic: CosmicParams | None = None,
        priors: dict[str, StationPrior] | None = None,
    ) -> list[ModelInput]:
        """Build ModelInput for multiple stations."""
        return [
            self.build(tensor=t, station_code=code, cosmic=cosmic, prior=(priors or {}).get(code))
            for t, code in zip(tensors, station_codes)
        ]
