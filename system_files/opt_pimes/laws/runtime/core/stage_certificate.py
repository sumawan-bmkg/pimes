"""
StageCertificate — per-stage scientific certification record.

Frozen. Immutable. One per stage per pipeline execution.
"""
from __future__ import annotations

import hashlib
import os
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4


def _git_commit() -> str:
    """Best-effort git commit hash."""
    try:
        import subprocess
        r = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            capture_output=True, text=True, timeout=5,
        )
        return r.stdout.strip() or "unknown"
    except Exception:
        return "unknown"


def _scientific_hash(*arrays: Any) -> str:
    """Deterministic SHA256 over numpy arrays or bytes."""
    h = hashlib.sha256()
    for a in arrays:
        if a is None:
            continue
        if hasattr(a, "tobytes"):
            h.update(a.tobytes())
        elif hasattr(a, "encode"):
            h.update(a.encode())
        else:
            h.update(str(a).encode())
    return h.hexdigest()


@dataclass(frozen=True)
class StageCertificate:
    """Immutable certificate for one stage execution."""

    stage_name: str = ""
    stage_uuid: str = field(default_factory=lambda: str(uuid4()))
    processor_version: str = "1.0"
    git_commit: str = field(default_factory=_git_commit)
    pipeline_uuid: str = ""

    scientific_hash: str = ""
    input_checksum: str = ""
    output_checksum: str = ""

    input_count: int = 0
    output_count: int = 0

    execution_time_ms: float = 0.0

    status: str = "PENDING"  # PASS | FAIL | SKIP | ERROR
    warnings: tuple[str, ...] = ()
    errors: tuple[str, ...] = ()

    scientific_score: float = 0.0  # 0.0 – 100.0
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict:
        return {
            "stage_name": self.stage_name,
            "stage_uuid": self.stage_uuid,
            "processor_version": self.processor_version,
            "git_commit": self.git_commit,
            "pipeline_uuid": self.pipeline_uuid,
            "scientific_hash": self.scientific_hash,
            "input_checksum": self.input_checksum,
            "output_checksum": self.output_checksum,
            "input_count": self.input_count,
            "output_count": self.output_count,
            "execution_time_ms": round(self.execution_time_ms, 2),
            "status": self.status,
            "warnings": list(self.warnings),
            "errors": list(self.errors),
            "scientific_score": round(self.scientific_score, 4),
            "timestamp": self.timestamp,
        }

    @staticmethod
    def build(
        stage_name: str,
        stage_result: Any = None,
        input_data: Any = None,
        output_data: Any = None,
        pipeline_uuid: str = "",
        processor_version: str = "1.0",
        execution_time_ms: float = 0.0,
    ) -> StageCertificate:
        """Build a certificate from stage execution artifacts."""
        # Extract status from StageResult
        status = "PASS"
        warnings: list[str] = []
        errors: list[str] = []
        input_count = 0
        output_count = 0

        if stage_result is not None:
            if hasattr(stage_result, "is_failed") and stage_result.is_failed:
                status = "FAIL"
            if hasattr(stage_result, "is_skipped") and stage_result.is_skipped:
                status = "SKIP"
            if hasattr(stage_result, "warnings") and stage_result.warnings:
                warnings = list(stage_result.warnings)
            if hasattr(stage_result, "errors") and stage_result.errors:
                errors = list(stage_result.errors)

        # Count records
        if input_data is not None:
            if hasattr(input_data, "__len__"):
                input_count = len(input_data)
            elif hasattr(input_data, "shape"):
                input_count = int(input_data.shape[0])
        if output_data is not None:
            if hasattr(output_data, "__len__"):
                output_count = len(output_data)
            elif hasattr(output_data, "shape"):
                output_count = int(output_data.shape[0])

        # Compute checksums
        input_checksum = ""
        output_checksum = ""
        if input_data is not None:
            input_checksum = _scientific_hash(input_data)[:16]
        if output_data is not None:
            output_checksum = _scientific_hash(output_data)[:16]

        # Scientific hash combines both
        scientific_hash = _scientific_hash(input_checksum + output_checksum)[:16]

        # Score
        score = 100.0 if status == "PASS" else (50.0 if status == "SKIP" else 0.0)

        return StageCertificate(
            stage_name=stage_name,
            pipeline_uuid=pipeline_uuid,
            processor_version=processor_version,
            scientific_hash=scientific_hash,
            input_checksum=input_checksum,
            output_checksum=output_checksum,
            input_count=input_count,
            output_count=output_count,
            execution_time_ms=execution_time_ms,
            status=status,
            warnings=tuple(warnings),
            errors=tuple(errors),
            scientific_score=score,
        )
