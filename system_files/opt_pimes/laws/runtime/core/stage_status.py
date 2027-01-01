"""
StageStatus — enumerated stage lifecycle states.
StageImportance — how critical a stage is to pipeline success.
StageMetrics — structured metrics per stage for Prometheus and monitoring.
"""

from dataclasses import dataclass, field
from enum import Enum, auto


class StageStatus(Enum):
    """Lifecycle status of a pipeline stage."""

    PENDING = auto()
    RUNNING = auto()
    SUCCESS = auto()
    FAILED = auto()
    SKIPPED = auto()


class StageImportance(Enum):
    """How critical a stage is to the pipeline.

    CRITICAL — pipeline aborts if this stage fails.
    OPTIONAL — failure logged, pipeline continues.
    BACKGROUND — always runs, failure silently logged.
    """

    CRITICAL = auto()
    OPTIONAL = auto()
    BACKGROUND = auto()


@dataclass
class StageMetrics:
    """Structured metrics per stage execution for Prometheus and monitoring.

    These fields are designed to be directly read by Prometheus exporter
    and dashboard UI.
    """

    records_processed: int = 0
    records_success: int = 0
    records_failed: int = 0
    warnings: int = 0
    errors: int = 0
    duration_seconds: float = 0.0
    memory_peak_mb: float = 0.0
    cpu_seconds: float = 0.0
    extras: dict = field(default_factory=dict)
