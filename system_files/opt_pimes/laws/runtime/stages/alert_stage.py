"""
AlertStage — wraps AlertEngine as a RuntimeStage.

Reads:  context.inference.results
Writes: context.alert.alerts

Uses the EXACT same AlertEngine as the legacy scheduler.
No scientific change.
"""
from __future__ import annotations

from core.base_stage import BaseRuntimeStage
from core.runtime_context import RuntimeContext
from core.stage_result import StageResult, LogEntry, StageMetrics
from core.stage_status import StageImportance
from core.stage_output import StageOutput
from dataclasses import dataclass

from alert_engine import AlertEngine


class AlertStage(BaseRuntimeStage):
    """Evaluate predictions and generate alerts.

    OPTIONAL — pipeline continues if no alerts.
    """

    name: str = "Alert"
    version: str = "1.0"
    importance: StageImportance = StageImportance.OPTIONAL

    def __init__(self, engine: AlertEngine | None = None):
        super().__init__()
        self._engine = engine or AlertEngine()

    def validate(self, context: RuntimeContext) -> None:
        if context.inference.results is None:
            raise ValueError("no inference results (run BatchInferenceStage first)")

    def run(self, context: RuntimeContext) -> StageResult:
        results = context.inference.results or []
        log_entries: list[LogEntry] = []
        alerts: list[dict] = []

        for result in results:
            if result.get("status") != "ok":
                continue
            prediction = result.get("prediction")
            if prediction and self._engine.should_alert(prediction):
                alert = self._engine.build_alert(
                    station=result["station"],
                    prediction=prediction,
                )
                alerts.append(alert)
                log_entries.append(
                    self.log_info(f"ALERT: {result['station']}: prob={alert.get('probability', 0):.2f}")
                )

        context.alert.alerts = alerts
        context.alert.total_alerts = len(alerts)

        log_entries.append(self.log_info(f"alerts generated: {len(alerts)}"))

        return StageResult.success(
            stage_name=self.name,
            importance=self.importance,
            log_entries=log_entries,
            metrics=StageMetrics(records_processed=len(results), records_success=len(alerts)),
            output=AlertStageOutput(alerts=len(alerts)),
        )


@dataclass
class AlertStageOutput(StageOutput):
    alerts: int = 0
