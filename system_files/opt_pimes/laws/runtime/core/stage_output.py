"""
StageOutput — typed output contracts per stage.

Every stage returns both a StageResult (for lifecycle/error tracking)
AND a typed StageOutput object (for typed data flow).

This module defines base StageOutput and concrete subclasses per domain.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any


@dataclass
class StageOutput:
    """Base class for all typed stage outputs."""
    pass


# ====================================================================
# Health
# ====================================================================

@dataclass
class HealthOutput(StageOutput):
    """Output of HealthStage."""
    runtime_version: str = ""
    model_version: str = ""
    device: str = ""
    checkpoint_ok: bool = False
    checkpoint_path: str = ""
    stations_csv_exists: bool = False
    prior_directory_exists: bool = False
    prior_file_count: int = 0
    output_directory_writable: bool = False
    report: dict | None = None


# ====================================================================
# BMKG Sync
# ====================================================================

@dataclass
class SyncOutput(StageOutput):
    """Output of BMKGSyncStage."""
    data_root: str = ""
    total_stations: int = 0
    ready_stations: list[str] = field(default_factory=list)
    missing_stations: list[str] = field(default_factory=list)
    compressed_stations: list[str] = field(default_factory=list)
    validation_errors: list[str] = field(default_factory=list)
    report: dict | None = None


# ====================================================================
# Validation
# ====================================================================

@dataclass
class ValidationOutput(StageOutput):
    """Output of ValidationStage."""
    total_validations: int = 0
    passed: int = 0
    failed: int = 0
    station_results: dict[str, bool] = field(default_factory=dict)
    errors: dict[str, list[str]] = field(default_factory=dict)


# ====================================================================
# Tensor
# ====================================================================

@dataclass
class TensorOutput(StageOutput):
    """Output of TensorStage."""
    generated: int = 0
    stations: list[str] = field(default_factory=list)
    tensor_shapes: dict[str, tuple] = field(default_factory=dict)


# ====================================================================
# Inference
# ====================================================================

@dataclass
class InferenceOutput(StageOutput):
    """Output of InferenceStage."""
    results: list[dict] = field(default_factory=list)
    total: int = 0
    success: int = 0
    missing_data: int = 0
    failed: int = 0


# ====================================================================
# Fusion
# ====================================================================

@dataclass
class FusionOutput(StageOutput):
    """Output of FusionStage."""
    decision: str = ""
    best_station: str = ""
    max_probability: float = 0.0
    mean_probability: float = 0.0
    active_stations: int = 0
    result: dict | None = None


# ====================================================================
# Alert
# ====================================================================

@dataclass
class AlertOutput(StageOutput):
    """Output of AlertStage."""
    alerts: list[dict] = field(default_factory=list)
    total: int = 0
    alert_stations: list[str] = field(default_factory=list)


# ====================================================================
# Archive
# ====================================================================

@dataclass
class ArchiveOutput(StageOutput):
    """Output of ArchiveStage."""
    path: Path | None = None
    success: bool = False
    bytes_written: int = 0


# ====================================================================
# Database
# ====================================================================

@dataclass
class DatabaseOutput(StageOutput):
    """Output of DatabaseStage."""
    batch_id: int | None = None
    predictions_written: int = 0
    success: bool = False


# ====================================================================
# Metrics / Monitor
# ====================================================================

@dataclass
class MetricsOutput(StageOutput):
    """Output of MetricsStage."""
    prometheus_text: str = ""
    counters: dict[str, int] = field(default_factory=dict)


@dataclass
class MonitorOutput(StageOutput):
    """Output of MonitorStage."""
    summary: dict | None = None
