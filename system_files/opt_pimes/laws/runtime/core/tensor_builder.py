"""
TensorBuilder — transforms PreprocessedSignal → TensorData.

Pure tensor construction.  No signal processing.
Receives already-clean PreprocessedSignal from SignalPipeline.
"""
from __future__ import annotations

from core.station_data import PreprocessedSignal, TensorData
from core.feature_metadata import FeatureMetadata


class ScalogramBuilder:
    """CWT + scalogram → numpy image."""

    def __init__(
        self,
        wavelet: str = "morlet",
        scales: tuple | None = None,
        image_size: tuple = (256, 256),
    ):
        self.wavelet = wavelet
        self.scales = scales or (1, 2, 4, 8, 16, 32, 64, 128, 256)
        self.image_size = image_size

    def build(self, h: list, d: list, z: list) -> list:
        """Build scalogram for each component.  Returns list of arrays."""
        # ponytail: implement real CWT via existing PIMES code
        # add when: existing generate_runtime_tensor available
        import numpy as np
        return [np.zeros(self.image_size, dtype=np.float32) for _ in [h, d, z]]


class TensorBuilder:
    """Build TensorData from PreprocessedSignal.

    Steps:  scalogram per channel → stack → normalize → TensorData
    """

    def __init__(
        self,
        scalogram_builder: ScalogramBuilder | None = None,
        normalization: str = "minmax",
    ):
        self._scalo = scalogram_builder or ScalogramBuilder()
        self._normalization = normalization

    def build(self, signal: PreprocessedSignal) -> TensorData:
        """Build TensorData with FeatureMetadata."""
        import numpy as np

        # Build scalograms for H, D, Z
        images = self._scalo.build(
            signal.h_signal or [], signal.d_signal or [], signal.z_signal or [],
        )

        # Stack into (3, H, W) tensor
        if images:
            stacked = np.stack(images, axis=0)
        else:
            stacked = np.zeros((3, 256, 256), dtype=np.float32)

        metadata = FeatureMetadata(
            station=signal.station_code,
            sampling_rate=signal.sampling_rate_hz,
            channels=3,
            wavelet=self._scalo.wavelet,
            scales=self._scalo.scales,
            normalization=self._normalization,
            image_size=self._scalo.image_size,
        )

        return TensorData(
            station_code=signal.station_code,
            sampling_rate=signal.sampling_rate_hz,
            channels=3,
            cwt_method=self._scalo.wavelet,
            normalization=self._normalization,
            tensor=stacked,
            tensor_dtype=str(stack.dtype) if 'stack' in dir() else "float32",
            tensor_device="cpu",
            image_size=self._scalo.image_size,
            metadata=metadata,
        )
