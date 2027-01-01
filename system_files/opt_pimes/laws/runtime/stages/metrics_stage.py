"""
MetricsStage — collects runtime KPIs and exposes metrics.

OPTIONAL.  Reads context after all stages complete.
"""
from __future__ import annotations

from core.base_stage import BaseRuntimeStage
from core.runtime_context import RuntimeContext
from core.stage_result import StageResult, LogEntry, StageMetrics
from core.stage_status import StageImportance
from core.stage_output import StageOutput
from dataclasses import dataclass


class MetricsStage(BaseRuntimeStage):
    """Collect runtime KPIs after pipeline completes.

    OPTIONAL — pipeline continues without metrics.
    """

    name: str = "Metrics"
    version: str = "1.0"
    importance: StageImportance = StageImportance.OPTIONAL

    def run(self, context: RuntimeContext) -> StageResult:
        log_entries: list[LogEntry] = []

        kpi = {
            "total_stations": context.inference.total_stations,
            "successful": context.inference.successful,
            "missing": context.inference.missing_data,
            "failed": context.inference.failed,
            "alerts": context.alert.total_alerts,
        }

        if context.fusion.result:
            kpi["fusion_decision"] = getattr(context.fusion.result, "decision", "")
            kpi["max_probability"] = getattr(context.fusion.result, "max_probability", 0.0)

        log_entries.append(self.log_info(f"KPI: {kpi}"))

        return StageResult.success(
            stage_name=self.name,
            importance=self.importance,
            log_entries=log_entries,
            output=MetricsStageOutput(**kpi),
        )


@dataclass
class MetricsStageOutput(StageOutput):
    total_stations: int = 0
    successful: int = 0
    missing: int = 0
    failed: int = 0
    alerts: int = 0
    fusion_decision: str = ""
    max_probability: float = 0.0
