"""
SignalManifest — audit record for signal processing pipeline.

Separate from runtime PipelineManifest.
Contains ProcessorRecord for each processor execution.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field


@dataclass
class ProcessorRecord:
    """Audit record for one signal processor execution."""
    name: str = ""
    version: str = ""
    params: dict = field(default_factory=dict)
    duration_seconds: float = 0.0
    enabled: bool = True
    success: bool = True
    warning: str = ""


@dataclass
class SignalManifest:
    """Audit record for one signal pipeline execution."""
    processors: tuple[ProcessorRecord, ...] = ()
    started_at: str = ""
    finished_at: str = ""
    total_duration_seconds: float = 0.0
    total_processors: int = 0
    successful_processors: int = 0
    failed_processors: int = 0
    warnings: tuple[str, ...] = ()
    config_checksum: str = ""

    @staticmethod
    def compute_checksum(data: list) -> str:
        raw = json.dumps(data, sort_keys=True, default=str)
        return hashlib.sha256(raw.encode()).hexdigest()[:16]
