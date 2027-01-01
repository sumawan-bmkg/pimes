"""
PredictionValidatorStage — validates predictions before fusion.

Uses plugin-based validators.  New validators = add plugin, not modify stage.
"""
from __future__ import annotations

from typing import Any

from core.base_stage import BaseRuntimeStage
from core.runtime_context import RuntimeContext
from core.station_data import ValidationIssue
from core.validation_enums import ValidationSeverity
from core.stage_result import StageResult, LogEntry, StageMetrics
from core.stage_status import StageImportance
from core.stage_output import StageOutput
from core.prediction_validators import (
    PredictionValidatorPlugin,
    ProbabilityValidator,
    AzimuthValidator,
    GateValidator,
    UncertaintyValidator,
    StationDuplicateValidator,
)
from dataclasses import dataclass


DEFAULT_PLUGINS: list[PredictionValidatorPlugin] = [
    ProbabilityValidator(),
    AzimuthValidator(),
    GateValidator(),
    UncertaintyValidator(),
    StationDuplicateValidator(),
]


class PredictionValidatorStage(BaseRuntimeStage):
    """Validate predictions before fusion using plugins.

    CRITICAL — blocks if ERROR-level issues found.

    Reads:  context.predictions
    Writes: context.validated_predictions
    """

    name: str = "PredictionValidator"
    version: str = "1.0"
    importance: StageImportance = StageImportance.CRITICAL

    def __init__(self, plugins: list[PredictionValidatorPlugin] | None = None):
        super().__init__()
        self._plugins = plugins or list(DEFAULT_PLUGINS)

    def validate(self, context: RuntimeContext) -> None:
        if not hasattr(context, "predictions") or context.predictions is None:
            raise ValueError("no predictions (run InferenceStage first)")

    def run(self, context: RuntimeContext) -> StageResult:
        predictions = context.predictions
        log_entries: list[LogEntry] = []
        warnings: list[str] = []

        validated: list = []
        failed_stations: list[str] = []

        # Reset stateful plugins
        for p in self._plugins:
            if hasattr(p, "reset") and callable(p.reset):
                p.reset()

        for pred in predictions:
            all_issues: list[ValidationIssue] = []
            for plugin in self._plugins:
                all_issues.extend(plugin.validate(pred, context))

            errors = [i for i in all_issues if i.severity == ValidationSeverity.ERROR]

            if errors:
                failed_stations.append(getattr(pred, "station_code", "?"))
                msg = "; ".join(i.message for i in errors)
                warnings.append(msg)
                log_entries.append(
                    self.log_warning(f"validation failed: {msg}")
                )
            else:
                validated.append(pred)
                ws = [i for i in all_issues if i.severity != ValidationSeverity.ERROR]
                if ws:
                    log_entries.append(
                        self.log_info(f"valid ({len(ws)} warnings)")
                    )
                else:
                    log_entries.append(
                        self.log_info(f"valid")
                    )

        context.validated_predictions = validated

        log_entries.append(
            self.log_info(f"prediction validation: {len(validated)} passed, {len(failed_stations)} failed")
        )

        return StageResult.success(
            stage_name=self.name,
            importance=self.importance,
            warnings=warnings,
            log_entries=log_entries,
            metrics=StageMetrics(
                records_processed=len(predictions),
                records_success=len(validated),
                records_failed=len(failed_stations),
                warnings=len(warnings),
            ),
            output=PredictionValidatorOutput(
                validated=len(validated),
                failed=len(failed_stations),
            ),
        )


@dataclass
class PredictionValidatorOutput(StageOutput):
    validated: int = 0
    failed: int = 0
