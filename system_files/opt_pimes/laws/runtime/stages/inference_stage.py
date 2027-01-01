"""
InferenceStage — orchestrates InferenceInputBuilder + InferenceEngine.

Reads:  context.validated_tensors, context.tensor_data
Writes: context.predictions (list[PredictionResult])

Orchestration only.  No scientific code.
"""
from __future__ import annotations

from core.base_stage import BaseRuntimeStage
from core.runtime_context import RuntimeContext
from core.inference_input_builder import InferenceInputBuilder, CosmicParams
from core.inference_engine import InferenceEngine, PredictionResult
from core.model_loader import ModelLoader
from core.stage_result import StageResult, LogEntry, StageMetrics
from core.stage_status import StageImportance
from core.stage_output import StageOutput
from dataclasses import dataclass


class InferenceStage(BaseRuntimeStage):
    """Orchestrates input building and model inference per station.

    OPTIONAL — pipeline continues without predictions if model unavailable.

    Reads:  context.validated_tensors or context.tensor_data
    Writes: context.predictions (list[PredictionResult])
    """

    name: str = "Inference"
    version: str = "1.0"
    importance: StageImportance = StageImportance.OPTIONAL

    def __init__(
        self,
        input_builder: InferenceInputBuilder | None = None,
        engine: InferenceEngine | None = None,
    ):
        super().__init__()
        self._builder = input_builder or InferenceInputBuilder()
        self._engine = engine or InferenceEngine()

    def validate(self, context: RuntimeContext) -> None:
        tensors = getattr(context, "validated_tensors", None) or getattr(context, "tensor_data", None)
        if tensors is None:
            raise ValueError("no tensors (run FeatureValidator + TensorStage first)")

    def run(self, context: RuntimeContext) -> StageResult:
        # Prefer validated tensors, fall back to all tensors
        tensors = getattr(context, "validated_tensors", None)
        if not tensors:
            tensors = getattr(context, "tensor_data", None) or []

        log_entries: list[LogEntry] = []
        warnings: list[str] = []
        predictions: list[PredictionResult] = []
        failed: list[str] = []

        # Cosmic params from context or defaults
        cosmic = self._get_cosmic(context)

        for td in tensors:
            station = td.station_code
            try:
                # Build input
                mi = self._builder.build(
                    tensor=td,
                    station_code=station,
                    cosmic=cosmic,
                )

                # Run inference
                result = self._engine.predict(mi)
                predictions.append(result)
                log_entries.append(
                    self.log_info(
                        f"{station}: prob={result.detection_prob:.3f}, "
                        f"az={result.azimuth_deg:.1f}°, "
                        f"inference={result.inference_time_ms:.1f}ms"
                    )
                )

            except Exception as e:
                failed.append(station)
                warnings.append(f"{station}: inference failed: {e}")
                log_entries.append(self.log_warning(f"{station}: {e}"))

        context.predictions = predictions

        log_entries.append(
            self.log_info(f"inference: {len(predictions)} done, {len(failed)} failed")
        )

        return StageResult.success(
            stage_name=self.name,
            importance=self.importance,
            warnings=warnings,
            log_entries=log_entries,
            metrics=StageMetrics(
                records_processed=len(tensors),
                records_success=len(predictions),
                records_failed=len(failed),
                warnings=len(warnings),
            ),
            output=InferenceStageOutput(
                predictions_made=len(predictions),
                predictions_failed=len(failed),
            ),
        )

    def _get_cosmic(self, context: RuntimeContext) -> CosmicParams:
        """Extract cosmic params from context or use defaults."""
        cosmic_dict = getattr(context, "cosmic", None)
        if cosmic_dict and isinstance(cosmic_dict, dict):
            return CosmicParams(
                kp=cosmic_dict.get("kp", 0.0),
                dst=cosmic_dict.get("dst", 0.0),
                f10_7=cosmic_dict.get("f10_7", 0.0),
                ae=cosmic_dict.get("ae", 0.0),
            )
        return CosmicParams()


@dataclass
class InferenceStageOutput(StageOutput):
    predictions_made: int = 0
    predictions_failed: int = 0
