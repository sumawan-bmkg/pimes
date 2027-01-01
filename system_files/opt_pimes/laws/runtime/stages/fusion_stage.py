"""
FusionStage — orchestrates EvidenceBuilder + FusionEngine.

Reads:  context.validated_predictions or context.predictions
Writes: context.fusion_result (FusionResult)
"""
from __future__ import annotations

from core.base_stage import BaseRuntimeStage
from core.runtime_context import RuntimeContext
from core.fusion_engine import FusionEngine
from core.stage_result import StageResult, LogEntry, StageMetrics
from core.stage_status import StageImportance
from core.stage_output import StageOutput
from dataclasses import dataclass


class FusionStage(BaseRuntimeStage):
    """Orchestrates EvidenceBuilder + FusionEngine.

    Reads validated predictions, builds evidence, fuses.

    Reads:  context.validated_predictions or context.predictions
    Writes: context.fusion_result (FusionResult)
    """

    name: str = "Fusion"
    version: str = "1.0"
    importance: StageImportance = StageImportance.CRITICAL

    def __init__(self, engine: FusionEngine | None = None):
        super().__init__()
        self._engine = engine or FusionEngine()

    def validate(self, context: RuntimeContext) -> None:
        evidence = getattr(context, "evidence_list", None)
        if not evidence:
            raise ValueError("no evidence (run EvidenceStage first)")

    def run(self, context: RuntimeContext) -> StageResult:
        evidence_list = getattr(context, "evidence_list", [])
        log_entries: list[LogEntry] = []

        result = self._engine.fuse(evidence_list)

        context.fusion.result = result
        context.fusion.decision = result.decision
        context.fusion.max_probability = result.max_probability

        log_entries.append(
            self.log_info(
                f"fusion: decision={result.decision}, "
                f"prob={result.max_probability:.3f}, "
                f"stations={result.stations_contributing}/{result.total_stations}, "
                f"strategy={result.strategy}"
            )
        )

        return StageResult.success(
            stage_name=self.name,
            importance=self.importance,
            log_entries=log_entries,
            metrics=StageMetrics(
                records_processed=len(evidence_list),
                records_success=1,
                records_failed=0,
            ),
            output=FusionStageOutput(
                decision=result.decision,
                stations=result.stations_contributing,
            ),
        )


@dataclass
class FusionStageOutput(StageOutput):
    decision: str = "MISS"
    stations: int = 0
