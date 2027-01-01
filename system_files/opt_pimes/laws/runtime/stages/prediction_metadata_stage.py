"""
PredictionMetadataStage — builds prediction metadata from PredictionResult.

Reads:  context.predictions (list[PredictionResult])
Writes: context.inference.results (list[dict])

Builds metadata dict per prediction: checkpoint, versions, timing, etc.
Separate from InferenceStage so metadata schema changes don't touch
inference code.

ponytail: extend with checkpoint hash, feature checksum, git commit, etc.
add when: BMKG audit requirement expands.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from core.base_stage import BaseRuntimeStage
from core.runtime_context import RuntimeContext
from core.inference_engine import PredictionResult
from core.stage_result import StageResult, LogEntry, StageMetrics
from core.stage_status import StageImportance
from core.stage_output import StageOutput
from dataclasses import dataclass

import service_config as cfg

_RUNTIME_VERSION = "1.0.0"
_MODEL_VERSION = "V9.5"


class PredictionMetadataStage(BaseRuntimeStage):
    """Build structured metadata dict from each PredictionResult.

    OPTIONAL — pipeline continues with raw predictions if unavailable.

    Reads:  context.predictions
    Writes: context.inference.results (metadata dicts)
    """

    name: str = "PredictionMetadata"
    version: str = "1.0"
    importance: StageImportance = StageImportance.OPTIONAL

    def validate(self, context: RuntimeContext) -> None:
        if not hasattr(context, "predictions") or context.predictions is None:
            raise ValueError("no predictions (run InferenceStage first)")

    def run(self, context: RuntimeContext) -> StageResult:
        predictions: list[PredictionResult] = context.predictions or []
        log_entries: list[LogEntry] = []
        results: list[dict] = []

        for pred in predictions:
            station = pred.station_code
            pred_dict = pred.to_dict()

            meta = {
                "station": station,
                "prediction_time_ms": round(pred.inference_time_ms, 2),
                "checkpoint": Path(cfg.CHECKPOINT_PATH).name,
                "model_version": _MODEL_VERSION,
                "runtime_version": _RUNTIME_VERSION,
                "kp": 0.0,
                "dst": 0.0,
                "prediction": pred_dict,
                "prediction_checksum": self._checksum(pred_dict),
            }

            results.append(meta)
            log_entries.append(self.log_info(f"{station}: metadata built"))

        context.inference.results = results
        context.inference.total_stations = len(results)
        context.inference.successful = len(results)
        context.inference.missing_data = 0
        context.inference.failed = 0

        log_entries.append(self.log_info(f"metadata: {len(results)} built"))

        return StageResult.success(
            stage_name=self.name,
            importance=self.importance,
            log_entries=log_entries,
            metrics=StageMetrics(records_processed=len(predictions), records_success=len(results)),
            output=PredictionMetadataStageOutput(metadata_built=len(results)),
        )

    @staticmethod
    def _checksum(obj: Any) -> str:
        return hashlib.sha256(json.dumps(obj, sort_keys=True, default=str).encode()).hexdigest()[:16]


@dataclass
class PredictionMetadataStageOutput(StageOutput):
    metadata_built: int = 0
