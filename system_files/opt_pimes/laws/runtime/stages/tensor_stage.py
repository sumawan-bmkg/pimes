"""
TensorStage — production tensor generation using V2TensorGenerator.

Calls production code directly. No ScalogramRenderer abs/log1p rendering.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

from core.base_stage import BaseRuntimeStage
from core.runtime_context import RuntimeContext
from core.station_data import PreprocessedSignal, TensorData
from core.stage_output import StageOutput
from core.stage_result import StageResult, LogEntry, StageMetrics
from core.stage_status import StageImportance


class TensorStage(BaseRuntimeStage):
    """Build (3, 128, 1440) CWT scalogram tensor from preprocessed signals.

    Calls V2TensorGenerator.extract_cwt_tensor per channel,
    same as production generate_runtime_tensor.

    Reads:  context.preprocessed_signals
    Writes: context.tensor_data
    """

    name: str = "Tensor"
    version: str = "2.0"
    importance: StageImportance = StageImportance.CRITICAL

    def validate(self, context: RuntimeContext) -> None:
        if not hasattr(context, "preprocessed_signals") or context.preprocessed_signals is None:
            raise ValueError("no preprocessed_signals (run SignalPreprocessingStage first)")

    def run(self, context: RuntimeContext) -> StageResult:
        signals = context.preprocessed_signals
        log_entries: list[LogEntry] = []
        warnings: list[str] = []

        tensor_list: list[TensorData] = []
        failed: list[str] = []

        # Import production tensor generator
        _tg = Path(__file__).resolve().parents[2] / "preprocessing_bundle" / "tensor_generation"
        if str(_tg) not in sys.path:
            sys.path.insert(0, str(_tg))
        from tensor_generator import V2TensorGenerator

        generator = V2TensorGenerator()

        for sig in signals:
            try:
                h_arr = np.array(sig.h_signal, dtype=np.float64) if sig.h_signal else np.zeros(1440, dtype=np.float64)
                d_arr = np.array(sig.d_signal, dtype=np.float64) if sig.d_signal else np.zeros(1440, dtype=np.float64)
                z_arr = np.array(sig.z_signal, dtype=np.float64) if sig.z_signal else np.zeros(1440, dtype=np.float64)

                h_cwt = generator.extract_cwt_tensor(h_arr)
                d_cwt = generator.extract_cwt_tensor(d_arr)
                z_cwt = generator.extract_cwt_tensor(z_arr)

                # Stack into (3, 128, 1440) — identical to production
                tensor = np.stack([h_cwt, d_cwt, z_cwt], axis=0).astype(np.float32)

                if tensor.shape != (3, 128, 1440):
                    warnings.append(f"{sig.station_code}: unexpected shape {tensor.shape}")
                    failed.append(sig.station_code)
                    continue

                td = TensorData(
                    station_code=sig.station_code,
                    tensor=tensor,
                    tensor_dtype=str(tensor.dtype),
                    tensor_device="cpu",
                    channel_mapping=(("H",), ("D",), ("Z",)),
                    preprocessing_time_ms=0.0,
                )
                tensor_list.append(td)
                log_entries.append(
                    self.log_info(f"{sig.station_code}: tensor {tensor.shape}")
                )

            except Exception as e:
                failed.append(sig.station_code)
                warnings.append(f"{sig.station_code}: tensor failed: {e}")
                log_entries.append(
                    self.log_warning(f"{sig.station_code}: error: {e}")
                )

        context.tensor_data = tensor_list

        log_entries.append(
            self.log_info(f"tensor: {len(tensor_list)} built, {len(failed)} failed")
        )

        return StageResult.success(
            stage_name=self.name,
            importance=self.importance,
            warnings=warnings,
            log_entries=log_entries,
            metrics=StageMetrics(
                records_processed=len(signals),
                records_success=len(tensor_list),
                records_failed=len(failed),
            ),
            output=TensorStageOutput(
                tensors_built=len(tensor_list),
                tensors_failed=len(failed),
            ),
        )


from dataclasses import dataclass


@dataclass
class TensorStageOutput(StageOutput):
    tensors_built: int = 0
    tensors_failed: int = 0
