"""
ChannelStacker — stacks multi-channel scalogram images into (C, H, W) array.

TensorNormalizer — normalizes tensor values.

TensorAssembler — orchestrates stacking + normalizing + metadata.
"""
from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import Any

from core.station_data import TensorData
from core.feature_metadata import FeatureMetadata, ProcessorVersion
from core.wavelet_transform import CWTResult
from core.channel_mapping import ChannelMapping


class ChannelStacker:
    """Stack channel images into (C, H, W) numpy array."""

    def __init__(
        self,
        channel_mappings: list[ChannelMapping] | None = None,
    ):
        self._mappings = channel_mappings or [
            ChannelMapping(0, "H", "Horizontal H component"),
            ChannelMapping(1, "D", "Horizontal D component"),
            ChannelMapping(2, "Z", "Vertical Z component"),
        ]

    def stack(self, images: tuple[Any, ...]) -> tuple[Any, list[ChannelMapping]]:
        """Stack images into (C, H, W) array.  Returns (tensor, mappings)."""
        import numpy as np

        if images:
            stacked = np.stack(images, axis=0)
        else:
            stacked = np.zeros((3, 256, 256), dtype=np.float32)

        # Adjust mappings to actual number of images
        actual_mappings = list(self._mappings[:len(images)]) if images else self._mappings

        return stacked, actual_mappings

    def with_mappings(self, mappings: list[ChannelMapping]) -> ChannelStacker:
        return ChannelStacker(mappings)


class TensorNormalizer:
    """Normalize tensor values."""

    def __init__(self, method: str = "minmax"):
        self.method = method

    def normalize(self, tensor: Any) -> Any:
        if self.method == "minmax":
            return self._minmax(tensor)
        elif self.method == "zscore":
            return self._zscore(tensor)
        elif self.method == "maxabs":
            return self._maxabs(tensor)
        return tensor

    @staticmethod
    def _minmax(t: Any) -> Any:
        import numpy as np
        tmin, tmax = t.min(), t.max()
        if tmax > tmin:
            return (t - tmin) / (tmax - tmin)
        return t

    @staticmethod
    def _zscore(t: Any) -> Any:
        import numpy as np
        mean, std = t.mean(), t.std()
        if std > 0:
            return (t - mean) / std
        return t

    @staticmethod
    def _maxabs(t: Any) -> Any:
        import numpy as np
        maxabs = np.abs(t).max()
        if maxabs > 0:
            return t / maxabs
        return t


class TensorAssembler:
    """Assemble final TensorData from CWTResult + channel images.

    Orchestrates: ChannelStacker → TensorNormalizer → TensorData + FeatureMetadata.
    No scientific code. Only representation.
    """

    def __init__(
        self,
        stacker: ChannelStacker | None = None,
        normalizer: TensorNormalizer | None = None,
    ):
        self._stacker = stacker or ChannelStacker()
        self._normalizer = normalizer or TensorNormalizer()

    def assemble(
        self,
        images: tuple[Any, ...],
        cwt_result: CWTResult,
        signal: Any,
        processor_versions: tuple[ProcessorVersion, ...] = (),
        pipeline_checksum: str = "",
        normalization: str = "minmax",
    ) -> TensorData:
        """Build final TensorData with full metadata."""
        t0 = time.perf_counter()
        import numpy as np

        # Stack channels
        tensor, channel_mappings = self._stacker.stack(images)

        # Normalize
        if normalization:
            tensor = self._normalizer.normalize(tensor)

        elapsed = time.perf_counter() - t0

        metadata = FeatureMetadata(
            station=cwt_result.station_code,
            sampling_rate=cwt_result.sampling_rate_hz,
            channels=len(channel_mappings),
            filter_chain=tuple(v.name for v in processor_versions),
            processor_versions=processor_versions,
            wavelet=cwt_result.wavelet,
            scales=cwt_result.scales,
            frequencies=cwt_result.frequencies,
            normalization=normalization,
            image_size=images[0].shape if images else (256, 256),
            pipeline_checksum=pipeline_checksum,
            generated_at=datetime.now(timezone.utc).isoformat(),
        )

        return TensorData(
            station_code=cwt_result.station_code,
            tensor=tensor,
            tensor_dtype=str(tensor.dtype),
            tensor_device="cpu",
            channel_mapping=tuple(m.to_dict() for m in channel_mappings),
            metadata=metadata,
            preprocessing_time_ms=elapsed * 1000,
        )
