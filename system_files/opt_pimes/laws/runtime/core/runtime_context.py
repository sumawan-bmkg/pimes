"""
RuntimeContext — per-cycle state container.

Delegates to RuntimeState sub-containers to prevent God Object.

Usage
-----
    ctx = RuntimeContext()
    ctx.pipeline.logger = logging.getLogger(...)
    ctx.health.report = run_health_check(...)
    ctx.inference.results = [...]
    ctx.snapshot = builder.build()
"""

from __future__ import annotations

from dataclasses import dataclass, field

from core.runtime_snapshot import RuntimeSnapshot
from core.runtime_state import (
    HealthState,
    SyncState,
    InferenceState,
    FusionState,
    AlertState,
    PersistenceState,
    MonitorState,
    MetricsState,
    PipelineState,
)
from core.stage_result import StageResult


@dataclass
class RuntimeContext:
    """Per-cycle state container with domain-specific sub-states.

    Fields
    ------
    pipeline : PipelineState   lifecycle metadata, config, logger, snapshot
    health : HealthState       health check results
    sync : SyncState           BMKG sync results
    inference : InferenceState batch inference results
    fusion : FusionState       fusion decision
    alert : AlertState         alerts
    persistence : PersistenceState  archive path, batch_id
    monitor : MonitorState     monitor summary
    metrics : MetricsState     prometheus metrics
    """

    pipeline: PipelineState = field(default_factory=PipelineState)
    health: HealthState = field(default_factory=HealthState)
    sync: SyncState = field(default_factory=SyncState)
    inference: InferenceState = field(default_factory=InferenceState)
    fusion: FusionState = field(default_factory=FusionState)
    alert: AlertState = field(default_factory=AlertState)
    persistence: PersistenceState = field(default_factory=PersistenceState)
    monitor: MonitorState = field(default_factory=MonitorState)
    metrics: MetricsState = field(default_factory=MetricsState)

    # ------------------------------------------------------------------
    # Convenience properties (compatibility layer)
    # ------------------------------------------------------------------

    @property
    def config(self):
        return self.pipeline.config

    @config.setter
    def config(self, value):
        self.pipeline.config = value

    @property
    def logger(self):
        return self.pipeline.logger

    @logger.setter
    def logger(self, value):
        self.pipeline.logger = value

    @property
    def started_at(self):
        return self.pipeline.started_at

    @property
    def snapshot(self):
        return self.pipeline.snapshot

    @snapshot.setter
    def snapshot(self, value):
        self.pipeline.snapshot = value

    @property
    def stage_results(self):
        return self.pipeline.stage_results

    # ------------------------------------------------------------------
    # Backward-compat aliases (old flat fields → sub-states)
    # ------------------------------------------------------------------

    # health report   →  ctx.health.report
    @property
    def health_report(self) -> dict | None:
        return self.health.report

    @health_report.setter
    def health_report(self, value: dict | None):
        self.health.report = value

    # sync report  →  ctx.sync.report
    @property
    def sync_report(self) -> dict | None:
        return self.sync.report

    @sync_report.setter
    def sync_report(self, value: dict | None):
        self.sync.report = value

    # batch results  →  ctx.inference.results
    @property
    def batch_results(self) -> list | None:
        return self.inference.results

    @batch_results.setter
    def batch_results(self, value: list | None):
        self.inference.results = value

    # fusion result  →  ctx.fusion.result
    @property
    def fusion_result(self) -> dict | None:
        return self.fusion.result

    @fusion_result.setter
    def fusion_result(self, value: dict | None):
        self.fusion.result = value

    # alerts  →  ctx.alert.alerts
    @property
    def alerts(self) -> list | None:
        return self.alert.alerts

    @alerts.setter
    def alerts(self, value: list | None):
        self.alert.alerts = value

    # archive_path  →  ctx.persistence.archive_path
    @property
    def archive_path(self):
        return self.persistence.archive_path

    @archive_path.setter
    def archive_path(self, value):
        self.persistence.archive_path = value

    # batch_id  →  ctx.persistence.batch_id
    @property
    def batch_id(self):
        return self.persistence.batch_id

    @batch_id.setter
    def batch_id(self, value):
        self.persistence.batch_id = value

    # monitor_summary  →  ctx.monitor.summary
    @property
    def monitor_summary(self) -> dict | None:
        return self.monitor.summary

    @monitor_summary.setter
    def monitor_summary(self, value: dict | None):
        self.monitor.summary = value

    # prometheus_metrics  →  ctx.metrics.prometheus_text
    @property
    def prometheus_metrics(self) -> str:
        return self.metrics.prometheus_text

    @prometheus_metrics.setter
    def prometheus_metrics(self, value: str):
        self.metrics.prometheus_text = value
