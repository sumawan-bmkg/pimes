"""
RuntimeSnapshotBuilder — mutable builder for RuntimeSnapshot.

Cumulates data from all pipeline stages, then produces an immutable
RuntimeSnapshot via build().

The scheduler (or an orchestrator) calls:

    builder = RuntimeSnapshotBuilder()
    builder.set_runtime(...)
    builder.set_health(...)
    builder.set_results(...)
    snapshot = builder.build()

After build(), the builder can be reused by calling reset().
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from core.runtime_snapshot import RuntimeSnapshot


@dataclass
class RuntimeSnapshotBuilder:
    """Mutable builder that accumulates scheduler state.

    After all pipeline stages complete, call :meth:`build()` to
    produce an immutable :class:`RuntimeSnapshot`.

    The builder can be reused for the next cycle by calling
    :meth:`reset()`.
    """

    # Runtime metadata
    runtime_version: str = ""
    model_version: str = ""
    run_time: Optional[str] = None
    elapsed_seconds: float = 0.0

    # Health
    health_report: Optional[dict] = None

    # BMKG sync
    sync_report: Optional[dict] = None

    # Inference
    batch_results: Optional[list[dict]] = None

    # Fusion
    fusion_result: Optional[dict] = None

    # Alerts
    alerts: Optional[list[dict]] = None

    # Persistence
    archive_path: Optional[Path] = None
    batch_id: Optional[int] = None

    # Monitor / metrics
    monitor_summary: Optional[dict] = None
    prometheus_metrics: Optional[str] = None

    # ------------------------------------------------------------------
    # Flow-style setters (return self for chaining)
    # ------------------------------------------------------------------

    def set_runtime(
        self,
        *,
        runtime_version: str = "",
        model_version: str = "",
        run_time: Optional[str] = None,
        elapsed_seconds: float = 0.0,
    ) -> RuntimeSnapshotBuilder:
        self.runtime_version = runtime_version
        self.model_version = model_version
        self.run_time = run_time
        self.elapsed_seconds = elapsed_seconds
        return self

    def set_health(self, report: Optional[dict]) -> RuntimeSnapshotBuilder:
        self.health_report = report
        return self

    def set_sync(self, report: Optional[dict]) -> RuntimeSnapshotBuilder:
        self.sync_report = report
        return self

    def set_results(self, results: Optional[list[dict]]) -> RuntimeSnapshotBuilder:
        self.batch_results = results

        if results is not None:
            self._compute_statistics(results)

        return self

    def set_fusion(self, result: Optional[dict]) -> RuntimeSnapshotBuilder:
        self.fusion_result = result
        return self

    def set_alerts(self, alerts: Optional[list[dict]]) -> RuntimeSnapshotBuilder:
        self.alerts = alerts
        return self

    def set_persistence(
        self,
        *,
        archive_path: Optional[Path] = None,
        batch_id: Optional[int] = None,
    ) -> RuntimeSnapshotBuilder:
        self.archive_path = archive_path
        self.batch_id = batch_id
        return self

    def set_monitor(self, summary: Optional[dict]) -> RuntimeSnapshotBuilder:
        self.monitor_summary = summary
        return self

    def set_metrics(self, metrics_str: Optional[str]) -> RuntimeSnapshotBuilder:
        self.prometheus_metrics = metrics_str
        return self

    # ------------------------------------------------------------------
    # Statistics
    # ------------------------------------------------------------------
    _total: int = 0
    _success: int = 0
    _missing: int = 0
    _failed: int = 0
    _alerts_count: int = 0

    def _compute_statistics(self, results: list[dict]) -> None:
        self._total = len(results)
        self._success = sum(1 for r in results if r.get("status") == "ok")
        self._missing = sum(1 for r in results if r.get("status") == "missing_data")
        self._failed = sum(1 for r in results if r.get("status") == "inference_error")

    def _count_alerts(self) -> int:
        return len(self.alerts) if self.alerts else 0

    # ------------------------------------------------------------------
    # Build
    # ------------------------------------------------------------------

    def build(self) -> RuntimeSnapshot:
        """Freeze current builder state into an immutable snapshot.

        Returns
        -------
        RuntimeSnapshot
            Immutable snapshot of the current cycle.
        """
        return RuntimeSnapshot(
            runtime_version=self.runtime_version,
            model_version=self.model_version,
            run_time=self.run_time,
            elapsed_seconds=self.elapsed_seconds,
            health_report=self.health_report,
            sync_report=self.sync_report,
            batch_results=self.batch_results,
            fusion_result=self.fusion_result,
            alerts=self.alerts,
            archive_path=self.archive_path,
            batch_id=self.batch_id,
            monitor_summary=self.monitor_summary,
            prometheus_metrics=self.prometheus_metrics,
            total_stations=self._total,
            successful_stations=self._success,
            missing_data_stations=self._missing,
            failed_stations=self._failed,
            total_alerts=self._count_alerts(),
        )

    def reset(self) -> None:
        """Clear builder for the next scheduler cycle."""
        self.runtime_version = ""
        self.model_version = ""
        self.run_time = None
        self.elapsed_seconds = 0.0
        self.health_report = None
        self.sync_report = None
        self.batch_results = None
        self.fusion_result = None
        self.alerts = None
        self.archive_path = None
        self.batch_id = None
        self.monitor_summary = None
        self.prometheus_metrics = None
        self._total = 0
        self._success = 0
        self._missing = 0
        self._failed = 0
        self._alerts_count = 0
