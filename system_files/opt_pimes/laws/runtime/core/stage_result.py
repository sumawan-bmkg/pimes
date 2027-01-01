"""
StageResult — structured result returned by every pipeline stage.

Design decisions
----------------
- Exceptions stored as **strings** for JSON-serializability.
- Tracebacks captured separately for debugging.
- StageMetrics replaces free-form metadata for Prometheus integration.
- log_entries list captures per-stage INFO/WARNING/ERROR for UI monitoring.
- stage_id is UUID v4 hex for tracing and audit.
- output stores a typed StageOutput subclass per stage.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from core.stage_status import StageStatus, StageImportance, StageMetrics


@dataclass
class LogEntry:
    """Single structured log entry for UI monitoring / dashboard."""

    level: str   # "INFO", "WARNING", "ERROR"
    message: str

    @staticmethod
    def info(message: str) -> LogEntry:
        return LogEntry(level="INFO", message=message)

    @staticmethod
    def warning(message: str) -> LogEntry:
        return LogEntry(level="WARNING", message=message)

    @staticmethod
    def error(message: str) -> LogEntry:
        return LogEntry(level="ERROR", message=message)


@dataclass
class StageResult:
    """Result of one stage execution."""

    stage_id: str = field(default_factory=lambda: uuid4().hex)
    stage_name: str = ""
    stage_importance: StageImportance = StageImportance.OPTIONAL
    status: StageStatus = StageStatus.PENDING

    started_at: datetime | None = None
    finished_at: datetime | None = None
    duration_seconds: float = 0.0

    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    exception_messages: list[str] = field(default_factory=list)
    tracebacks: list[str] = field(default_factory=list)

    metrics: StageMetrics = field(default_factory=StageMetrics)
    log_entries: list[LogEntry] = field(default_factory=list)
    output: Any = None  # Typed StageOutput subclass per stage

    # ------------------------------------------------------------------
    # Convenience constructors
    # ------------------------------------------------------------------

    @classmethod
    def success(
        cls,
        stage_name: str,
        importance: StageImportance = StageImportance.OPTIONAL,
        started_at: datetime | None = None,
        finished_at: datetime | None = None,
        duration_seconds: float = 0.0,
        warnings: list[str] | None = None,
        metrics: StageMetrics | None = None,
        log_entries: list[LogEntry] | None = None,
        output: Any = None,
    ) -> StageResult:
        if started_at and finished_at and not duration_seconds:
            duration = (finished_at - started_at).total_seconds()
        else:
            duration = duration_seconds
        return cls(
            stage_name=stage_name,
            stage_importance=importance,
            status=StageStatus.SUCCESS,
            started_at=started_at,
            finished_at=finished_at,
            duration_seconds=duration,
            warnings=warnings or [],
            metrics=metrics or StageMetrics(),
            log_entries=log_entries or [],
            output=output,
        )

    @classmethod
    def failed(
        cls,
        stage_name: str,
        importance: StageImportance = StageImportance.OPTIONAL,
        started_at: datetime | None = None,
        finished_at: datetime | None = None,
        duration_seconds: float = 0.0,
        errors: list[str] | None = None,
        exception_messages: list[str] | None = None,
        tracebacks: list[str] | None = None,
        metrics: StageMetrics | None = None,
        log_entries: list[LogEntry] | None = None,
        output: Any = None,
    ) -> StageResult:
        if started_at and finished_at and not duration_seconds:
            duration = (finished_at - started_at).total_seconds()
        else:
            duration = duration_seconds
        return cls(
            stage_name=stage_name,
            stage_importance=importance,
            status=StageStatus.FAILED,
            started_at=started_at,
            finished_at=finished_at,
            duration_seconds=duration,
            errors=errors or [],
            exception_messages=exception_messages or [],
            tracebacks=tracebacks or [],
            metrics=metrics or StageMetrics(),
            log_entries=log_entries or [],
            output=output,
        )

    @classmethod
    def skipped(
        cls,
        stage_name: str,
        importance: StageImportance = StageImportance.OPTIONAL,
        reason: str = "",
    ) -> StageResult:
        return cls(
            stage_name=stage_name,
            stage_importance=importance,
            status=StageStatus.SKIPPED,
            warnings=[reason] if reason else [],
        )

    # ------------------------------------------------------------------
    # Convenience predicates
    # ------------------------------------------------------------------

    @property
    def is_success(self) -> bool:
        return self.status == StageStatus.SUCCESS

    @property
    def is_failed(self) -> bool:
        return self.status == StageStatus.FAILED

    @property
    def is_skipped(self) -> bool:
        return self.status == StageStatus.SKIPPED
