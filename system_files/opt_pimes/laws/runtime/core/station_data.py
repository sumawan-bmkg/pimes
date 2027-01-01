"""
Typed data contracts — immutable, per-stage, small.

Lifecycle:
    BMKGFileReader         → RawStationData
    ValidationStage        → ValidatedStationData
    SignalPreprocessingStage → PreprocessedSignal
    TensorStage            → TensorData
    InferenceStage         → InferenceData
    FusionStage            → FusionContribution

Each contract carries only what its stage produces.
No field accumulation. No God Object.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any


# ====================================================================
# Stage 1 — BMKGFileReader output
# ====================================================================

@dataclass(frozen=True)
class RawStationData:
    """Output of BMKGFileReader.
    One per station. Immutable after creation.
    Format-agnostic: reader parses, contract carries data.
    """
    station_code: str
    file_path: Path
    file_size: int = 0
    file_date: str = ""          # YYYYMMDD
    is_compressed: bool = False
    file_exists: bool = True

    # Parsed data (reader fills these regardless of source format)
    header: tuple[str, ...] = ()
    rows: tuple[tuple[str, ...], ...] = ()
    row_count: int = 0

    # Component flags (set by reader from header)
    component_h: bool = False
    component_d: bool = False
    component_z: bool = False
    h_index: int = -1
    d_index: int = -1
    z_index: int = -1
    timestamp_index: int = 0

    # Metadata (reader extracts from header if available)
    sampling_rate_hz: float = 1.0   # Hz, from metadata or default
    station_lat: float = 0.0
    station_lon: float = 0.0
    timezone: str = "UTC"

    @property
    def has_all_components(self) -> bool:
        return self.component_h and self.component_d and self.component_z

    @property
    def expected_interval_seconds(self) -> float:
        """Expected interval in seconds based on sampling rate."""
        return 1.0 / self.sampling_rate_hz if self.sampling_rate_hz > 0 else 1.0

    @property
    def component_columns(self) -> list[str]:
        return ["H", "D", "Z"]


# ====================================================================
# Stage 2 — ValidationStage output
# ====================================================================

@dataclass(frozen=True)
class ValidationIssue:
    """Structured validation reason.  Not a raw string.

    Fields
    ------
    code : str
        TENSOR_NONE = "TENSOR-001"
        TENSOR_NAN = "TENSOR-002"
        TENSOR_INF = "TENSOR-003"
        TENSOR_SHAPE = "TENSOR-004"
        TENSOR_CHANNELS = "TENSOR-005"
        TENSOR_RANGE = "TENSOR-006"
        TENSOR_INF = "TENSOR-003"
        TENSOR_SHAPE = "TENSOR-004"
        TENSOR_CHANNELS = "TENSOR-005"
        TENSOR_RANGE = "TENSOR-006"
    severity : str
        ERROR | WARNING
    field : str
        Which field/stage the issue relates to
    message : str
        Human-readable description
    value : str
        The problematic value (stringified for JSON safety)
    """
    code: str
    severity: str   # "ERROR" | "WARNING"
    field: str
    message: str
    value: str = ""


@dataclass(frozen=True)
class ValidatedStationData:
    """Output of ValidationStage.
    Wraps RawStationData + structured validation verdict.
    """
    raw: RawStationData
    passed: bool
    issues: tuple[ValidationIssue, ...] = ()

    @property
    def station_code(self) -> str:
        return self.raw.station_code

    @property
    def errors(self) -> tuple[ValidationIssue, ...]:
        return tuple(i for i in self.issues if i.severity == "ERROR")

    @property
    def warnings(self) -> tuple[ValidationIssue, ...]:
        return tuple(i for i in self.issues if i.severity == "WARNING")


# ====================================================================
# Stage 3 — SignalPreprocessingStage output
# ====================================================================

@dataclass(frozen=True)
class PreprocessedSignal:
    """Output of SignalPreprocessingStage.
    Clean signal ready for tensor generation.
    """
    station_code: str
    timestamps: Any = None       # numpy array of datetime64 or float
    h_signal: Any = None         # numpy array, detrended + despiked
    d_signal: Any = None
    z_signal: Any = None
    sample_count: int = 0
    sampling_rate_hz: float = 1.0
    duration_seconds: float = 0.0

    # Processing metadata
    detrend_applied: bool = False
    despiked: bool = False
    pc3_filtered: bool = False
    normalized: bool = False
    normalization_method: str = ""   # e.g. "minmax", "zscore"
    resampled: bool = False
    interpolated: bool = False
    windowed: bool = False


# ====================================================================
# Stage 4 — TensorStage output
# ====================================================================

@dataclass(frozen=True)
class TensorData:
    """Output of TensorStage.  Rich metadata for debugging."""
    station_code: str

    # Time window
    window_start: str = ""
    window_end: str = ""

    # Signal metadata
    sampling_rate: float = 1.0
    channels: int = 3             # H, D, Z

    # CWT parameters
    cwt_method: str = ""          # e.g. "morlet", "shan"
    wavelet: str = ""
    scales: tuple = ()
    frequencies: tuple = ()              # frequency axis
    frequencies: tuple = ()              # frequency axis
    frequencies: tuple = ()              # frequency axis
    image_size: tuple = (256, 256)
    pipeline_version: str = ""
    pipeline_checksum: str = ""          # SHA256 of preprocessing config
    generated_at: str = ""               # ISO 8601 UTCensor

    # Normalization
    normalization: str = ""       # e.g. "minmax"

    # Tensor
    tensor: Any = None            # torch.Tensor
    tensor_dtype: str = ""
    tensor_device: str = ""
    prior_vector: Any = None
    channel_mapping: tuple = ()   # ChannelMapping entries
    metadata: Any = None          # FeatureMetadata instance

    # Timing
    preprocessing_time_ms: float = 0.0


# ====================================================================
# Stage 5 — InferenceStage output
# ====================================================================

@dataclass(frozen=True)
class InferenceData:
    """Output of InferenceStage.  One per station. Immutable."""
    station_code: str
    prediction: dict | None = None
    detection_prob: float = 0.0
    detection_class: int = 0
    azimuth_deg: float = 0.0
    gate_value: float = 0.0
    prediction_time_ms: float = 0.0
    status: str = ""             # ok / missing_data / inference_error


# ====================================================================
# Stage 6 — FusionStage output
# ====================================================================

@dataclass(frozen=True)
class FusionContribution:
    """Output of FusionStage.  One per station. Immutable."""
    station_code: str
    detection_prob: float = 0.0
    azimuth_deg: float = 0.0
    gate_value: float = 0.0
    weight: float = 1.0
    included: bool = True
    exclude_reason: str = ""
