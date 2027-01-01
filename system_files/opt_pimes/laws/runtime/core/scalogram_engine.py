"""
ScalogramEngine — CWT/scalogram generation for ULF geomagnetic signals.

Isolates all scientific signal-to-image transformation from stage orchestration.

Supports multiple representations:
  - CWT (Morlet, Morse, bump)
  - STFT (future)
  - S-transform (future)

Each method takes PreprocessedSignal and returns a ScalogramResult.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass(frozen=True)
class ScalogramResult:
    """Output of a single CWT/scalogram computation."""
    station_code: str
    images: tuple[Any, ...] = ()     # tuple of numpy arrays, one per channel
    method: str = ""
    wavelet: str = ""
    scales: tuple = ()
    image_size: tuple = (256, 256)
    channel_names: tuple[str, ...] = ("H", "D", "Z")
    duration_seconds: float = 0.0
    metadata: dict = field(default_factory=dict)


class ScalogramEngine:
    """CWT-based scalogram generation for ULF 3-component signals.

    Usage:
        engine = ScalogramEngine(wavelet="morlet", scales=(1, 2, 4, ...))
        result = engine.compute(signal)
    """

    def __init__(
        self,
        wavelet: str = "morlet",
        scales: tuple | None = None,
        image_size: tuple[int, int] = (256, 256),
        normalization: str = "minmax",
    ):
        self.wavelet = wavelet
        self.scales = scales or (1, 2, 4, 8, 16, 32, 64, 128, 256)
        self.image_size = image_size
        self.normalization = normalization

    def compute(
        self,
        h: list[float] | Any,
        d: list[float] | Any,
        z: list[float] | Any,
        station_code: str = "",
    ) -> ScalogramResult:
        """Compute CWT scalogram for H, D, Z components.

        Returns ScalogramResult with one image per component.
        """
        t0 = time.perf_counter()

        # ponytail: replace with real CWT implementation
        # add when: existing generate_runtime_tensor available
        # Expected: for each component, compute CWT → |CWT|² → resize → normalize
        images = tuple(
            self._placeholder_image(station_code, comp)
            for comp in ["H", "D", "Z"]
        )

        elapsed = time.perf_counter() - t0

        return ScalogramResult(
            station_code=station_code,
            images=images,
            method="cwt",
            wavelet=self.wavelet,
            scales=self.scales,
            image_size=self.image_size,
            channel_names=("H", "D", "Z"),
            duration_seconds=elapsed,
            metadata={
                "normalization": self.normalization,
                "input_length": len(h),
            },
        )

    def _placeholder_image(self, station_code: str, channel: str) -> Any:
        """Placeholder returning zero array.  Replace with real CWT."""
        import numpy as np
        return np.zeros(self.image_size, dtype=np.float32)

    def with_params(self, **kwargs) -> ScalogramEngine:
        """Return new engine with overridden parameters."""
        return ScalogramEngine(
            wavelet=kwargs.get("wavelet", self.wavelet),
            scales=kwargs.get("scales", self.scales),
            image_size=kwargs.get("image_size", self.image_size),
            normalization=kwargs.get("normalization", self.normalization),
        )
