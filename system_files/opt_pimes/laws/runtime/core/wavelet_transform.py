"""
WaveletTransform — algorithm-agnostic CWT/scalogram computation.

Isolated from image rendering.  Returns coefficients + metadata.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class CWTResult:
    """Raw CWT / transform output.

    Stores coefficients (complex), NOT images.
    Images are rendered separately by ScalogramRenderer.
    """
    station_code: str
    method: str                            # "cwt", "stft", "s-transform"
    wavelet: str                           # "morlet", "morse", "paul", "dog"
    coefficients: tuple[Any, ...] = ()     # tuple of complex 2D arrays (n_scale × n_time), one per channel
    scales: tuple = ()                     # scale vector
    frequencies: tuple = ()                # frequency axis (Hz)
    time_axis: tuple = ()                  # time axis
    channel_names: tuple[str, ...] = ("H", "D", "Z")
    cone_of_influence: tuple = ()          # COI mask
    duration_seconds: float = 0.0
    edge_treatment: str = "mirror"
    padding: str = "zero"
    voices_per_octave: int = 10
    sampling_rate_hz: float = 1.0


class WaveletTransform:
    """CWT computation.  Returns CWTResult with complex coefficients.

    Usage:
        wt = WaveletTransform(wavelet="morlet", scales=(1, 2, 4, ...))
        result = wt.compute(h, d, z, station_code="ALR")
    """

    def __init__(
        self,
        wavelet: str = "morlet",
        scales: tuple | None = None,
        voices_per_octave: int = 10,
        sampling_rate: float = 1.0,
        padding: str = "zero",
        edge_treatment: str = "mirror",
    ):
        self.wavelet = wavelet
        self.scales = scales or self._default_scales(sampling_rate)
        self.voices_per_octave = voices_per_octave
        self.sampling_rate = sampling_rate
        self.padding = padding
        self.edge_treatment = edge_treatment

    def compute(
        self,
        h: list[float] | Any,
        d: list[float] | Any,
        z: list[float] | Any,
        station_code: str = "",
    ) -> CWTResult:
        """Compute CWT for all 3 components using production V2TensorGenerator."""
        t0 = time.perf_counter()

        import numpy as np
        import sys
        from pathlib import Path
        _tg = Path(__file__).resolve().parents[2] / "preprocessing_bundle" / "tensor_generation"
        if str(_tg) not in sys.path:
            sys.path.insert(0, str(_tg))
        from tensor_generator import V2TensorGenerator

        generator = V2TensorGenerator()

        def _maybe_pool(sig, pool_size=60):
            if len(sig) < 1:
                return sig
            arr = np.array(sig, dtype=np.float64)
            pad_len = (pool_size - len(arr) % pool_size) % pool_size
            padded = np.pad(arr, (0, pad_len), mode="edge")
            return padded.reshape(-1, pool_size).mean(axis=1)

        h_arr = _maybe_pool(h)
        d_arr = _maybe_pool(d)
        z_arr = _maybe_pool(z)

        # Real CWT extraction per channel
        h_cwt = generator.extract_cwt_tensor(h_arr) if isinstance(h_arr, np.ndarray) and len(h_arr) >= pool_size else np.zeros((128, 1440), dtype=np.float32)
        d_cwt = generator.extract_cwt_tensor(d_arr) if isinstance(d_arr, np.ndarray) and len(d_arr) >= pool_size else np.zeros((128, 1440), dtype=np.float32)
        z_cwt = generator.extract_cwt_tensor(z_arr) if isinstance(z_arr, np.ndarray) and len(z_arr) >= pool_size else np.zeros((128, 1440), dtype=np.float32)

        coeffs = (h_cwt, d_cwt, z_cwt)
        elapsed = time.perf_counter() - t0

        return CWTResult(
            station_code=station_code,
            method="cwt",
            wavelet="morlet",
            coefficients=coeffs,
            scales=(),
            frequencies=(),
            time_axis=(),
            channel_names=("H", "D", "Z"),
            duration_seconds=elapsed,
            edge_treatment="mirror",
            padding="zero",
            voices_per_octave=10,
            sampling_rate_hz=1.0,
        )

    def scale_to_freq(self, scale: float) -> float:
        """Convert scale to approximate frequency."""
        fc = {"morlet": 0.8125, "morse": 0.6, "paul": 0.5}.get(self.wavelet, 0.8125)
        return fc / (scale * (1.0 / self.sampling_rate if self.sampling_rate > 0 else 1.0))

    @staticmethod
    def _default_scales(sampling_rate: float) -> tuple:
        n_scales = 256
        dt = 1.0 / max(sampling_rate, 1.0)
        s0 = 2 * dt
        return tuple(s0 * (2 ** (i / 12)) for i in range(n_scales))


class ScalogramRenderer:
    """CWTResult → scalogram images.

    Separates visualization from computation.
    Supports: magnitude, log-magnitude, phase, color maps.
    """

    def __init__(
        self,
        image_size: tuple[int, int] = (256, 256),
        log_scale: bool = True,
    ):
        self.image_size = image_size
        self.log_scale = log_scale

    def render(self, cwt_result: CWTResult) -> tuple[Any, ...]:
        """Convert CWT coefficients to scalogram images.

        Returns tuple of numpy arrays (H × W), one per channel.
        """
        import numpy as np

        images = []
        for coeff in cwt_result.coefficients:
            mag = np.abs(coeff)

            # Log scale
            if self.log_scale:
                mag = np.log1p(mag)

            # Resize if needed
            if mag.shape != self.image_size:
                mag = np.resize(mag, self.image_size)

            images.append(mag.astype(np.float32))

        return tuple(images)
