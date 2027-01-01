"""
FeatureMetadata — structured metadata for tensor provenance.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class ProcessorVersion:
    """Record of one processor that ran, with version and params."""
    name: str
    version: str = ""
    params: dict = field(default_factory=dict, hash=False)


@dataclass(frozen=True)
class FeatureMetadata:
    """Immutable provenance metadata for a generated tensor."""

    station: str = ""
    window_start: str = ""
    window_end: str = ""
    window_seconds: float = 0.0
    overlap_seconds: float = 0.0
    sampling_rate: float = 1.0
    channels: int = 3
    filter_chain: tuple[str, ...] = ()
    processor_versions: tuple[ProcessorVersion, ...] = ()
    pc3_low: float = 0.0
    pc3_high: float = 0.0
    wavelet: str = ""
    scales: tuple = ()
    frequencies: tuple = ()
    normalization: str = ""
    image_size: tuple = (256, 256)
    pipeline_uuid: str = ""
    pipeline_version: str = ""
    pipeline_checksum: str = ""
    feature_checksum: str = ""
    tensor_checksum: str = ""
    generated_at: str = ""

    @property
    def processing_history(self) -> list[str]:
        return [v.name for v in self.processor_versions]

    def with_versions(self, versions: tuple[ProcessorVersion, ...]) -> FeatureMetadata:
        """Return copy with processor_versions set."""
        return FeatureMetadata(
            station=self.station,
            window_start=self.window_start,
            window_end=self.window_end,
            window_seconds=self.window_seconds,
            overlap_seconds=self.overlap_seconds,
            sampling_rate=self.sampling_rate,
            channels=self.channels,
            filter_chain=self.filter_chain,
            processor_versions=versions,
            pc3_low=self.pc3_low,
            pc3_high=self.pc3_high,
            wavelet=self.wavelet,
            scales=self.scales,
            frequencies=self.frequencies,
            normalization=self.normalization,
            image_size=self.image_size,
            pipeline_uuid=self.pipeline_uuid,
            pipeline_version=self.pipeline_version,
            pipeline_checksum=self.pipeline_checksum,
            feature_checksum=self.feature_checksum,
            tensor_checksum=self.tensor_checksum,
            generated_at=self.generated_at,
        )
