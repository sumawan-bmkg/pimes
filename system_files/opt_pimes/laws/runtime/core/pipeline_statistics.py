"""
PipelineStatistics — performance metrics for one pipeline run.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass
class PipelineStatistics:
    """Performance stats from SignalPipeline.run().

    Populated during execution.  Serializable for Prometheus/Grafana.
    """

    total_duration_seconds: float = 0.0
    processor_times: dict[str, float] = field(default_factory=dict)
    total_processors: int = 0
    successful_processors: int = 0
    failed_processors: int = 0
    skipped_processors: int = 0
    warnings: list[str] = field(default_factory=list)
    peak_memory_mb: float = 0.0
    started_at: str = ""
    finished_at: str = ""

    def as_dict(self) -> dict:
        return {
            "total_duration": self.total_duration_seconds,
            "processor_times": self.processor_times,
            "total": self.total_processors,
            "successful": self.successful_processors,
            "failed": self.failed_processors,
            "skipped": self.skipped_processors,
            "warnings": self.warnings,
            "peak_memory_mb": self.peak_memory_mb,
        }
