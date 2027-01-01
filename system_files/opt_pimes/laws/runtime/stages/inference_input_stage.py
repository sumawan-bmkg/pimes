"""
InferenceInputStage — builds ModelInput from TensorData.

Reads:  context.tensor_data (list[TensorData])
Writes: context.model_inputs (list[ModelInput])

Thin wrapper around InferenceInputBuilder.
No scientific code. Orchestration only.
"""
from __future__ import annotations

from core.base_stage import BaseRuntimeStage
from core.runtime_context import RuntimeContext
from core.inference_input_builder import InferenceInputBuilder, CosmicParams, ModelInput
from core.stage_result import StageResult, LogEntry, StageMetrics
from core.stage_status import StageImportance
from core.stage_output import StageOutput
from dataclasses import dataclass

import service_config as cfg


class InferenceInputStage(BaseRuntimeStage):
    """Build complete ModelInput for each station from TensorData.

    OPTIONAL — pipeline continues without inputs if no tensors.

    Reads:  context.tensor_data
    Writes: context.model_inputs (list[ModelInput])
    """

    name: str = "InferenceInput"
    version: str = "1.0"
    importance: StageImportance = StageImportance.OPTIONAL

    def __init__(self, builder: InferenceInputBuilder | None = None):
        super().__init__()
        self._builder = builder or InferenceInputBuilder()

    def validate(self, context: RuntimeContext) -> None:
        if not hasattr(context, "tensor_data") or context.tensor_data is None:
            raise ValueError("no tensor_data (run TensorStage first)")

    def run(self, context: RuntimeContext) -> StageResult:
        tensors = context.tensor_data or []
        log_entries: list[LogEntry] = []
        warnings: list[str] = []
        model_inputs: list[ModelInput] = []
        failed: list[str] = []

        cosmic = CosmicParams(kp=cfg.KP_DEFAULT, dst=cfg.DST_DEFAULT)

        for td in tensors:
            station = td.station_code
            try:
                mi = self._builder.build(
                    tensor=td,
                    station_code=station,
                    cosmic=cosmic,
                )
                model_inputs.append(mi)
                log_entries.append(self.log_info(f"{station}: ModelInput built"))
            except Exception as e:
                failed.append(station)
                warnings.append(f"{station}: input build failed: {e}")
                log_entries.append(self.log_warning(f"{station}: {e}"))

        context.model_inputs = model_inputs

        log_entries.append(self.log_info(f"inference inputs: {len(model_inputs)} built, {len(failed)} failed"))

        return StageResult.success(
            stage_name=self.name,
            importance=self.importance,
            warnings=warnings,
            log_entries=log_entries,
            metrics=StageMetrics(
                records_processed=len(tensors),
                records_success=len(model_inputs),
                records_failed=len(failed),
            ),
            output=InferenceInputStageOutput(inputs_built=len(model_inputs)),
        )


@dataclass
class InferenceInputStageOutput(StageOutput):
    inputs_built: int = 0
