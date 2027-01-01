"""
EvidenceStage — builds Evidence from PredictionResult for fusion, audit, explainability.

Reads:  context.predictions (list[PredictionResult])
Writes: context.evidence_list (list[Evidence])

Separate from FusionStage so Evidence can be consumed by:
- Explainability
- Dashboard
- Audit
- SHAP / counterfactual analysis
- Scientific paper generation
"""
from __future__ import annotations

from core.base_stage import BaseRuntimeStage
from core.runtime_context import RuntimeContext
from core.evidence import EvidenceBuilder, Evidence
from core.stage_result import StageResult, LogEntry, StageMetrics
from core.stage_status import StageImportance
from core.stage_output import StageOutput
from dataclasses import dataclass


class EvidenceStage(BaseRuntimeStage):
    """Build Evidence from predictions for downstream consumption.

    OPTIONAL — pipeline continues without evidence (raw fusion).

    Reads:  context.predictions (or context.validated_predictions)
    Writes: context.evidence_list (list[Evidence])
    """

    name: str = "Evidence"
    version: str = "1.0"
    importance: StageImportance = StageImportance.OPTIONAL

    def __init__(self, builder: EvidenceBuilder | None = None):
        super().__init__()
        self._builder = builder or EvidenceBuilder()

    def validate(self, context: RuntimeContext) -> None:
        preds = getattr(context, "validated_predictions", None) or getattr(context, "predictions", None)
        if not preds:
            raise ValueError("no predictions (run InferenceStage + PredictionValidatorStage first)")

    def run(self, context: RuntimeContext) -> StageResult:
        predictions = getattr(context, "validated_predictions", None) or context.predictions or []
        log_entries: list[LogEntry] = []

        evidence_list = self._builder.build_multi(predictions)

        context.evidence_list = evidence_list

        log_entries.append(self.log_info(f"evidence: {len(evidence_list)} items built"))

        return StageResult.success(
            stage_name=self.name,
            importance=self.importance,
            log_entries=log_entries,
            metrics=StageMetrics(records_processed=len(predictions), records_success=len(evidence_list)),
            output=EvidenceStageOutput(evidence_count=len(evidence_list)),
        )


@dataclass
class EvidenceStageOutput(StageOutput):
    evidence_count: int = 0
