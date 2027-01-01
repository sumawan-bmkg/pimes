"""
SignalPreprocessingStage — calls production GeomagneticSignalProcessor.
"""
from __future__ import annotations

import sys
from pathlib import Path

from core.base_stage import BaseRuntimeStage
from core.runtime_context import RuntimeContext
from core.station_data import ValidatedStationData, PreprocessedSignal
from core.stage_result import StageResult, LogEntry, StageMetrics
from core.stage_status import StageImportance


class SignalPreprocessingStage(BaseRuntimeStage):
    """Clean and preprocess validated ULF signals using production code.

    CRITICAL — pipeline should not continue without preprocessing.

    Reads:  context.validated_data (list of ValidatedStationData)
    Writes: context.preprocessed_signals (list of PreprocessedSignal)
    """

    name: str = "Preprocessor"
    version: str = "2.0"
    importance: StageImportance = StageImportance.CRITICAL

    def validate(self, context: RuntimeContext) -> None:
        if not hasattr(context, "validated_data") or context.validated_data is None:
            raise ValueError("no validated_data (run ValidationStage first)")

    def run(self, context: RuntimeContext) -> StageResult:
        validated_list = context.validated_data
        log_entries: list[LogEntry] = []
        warnings: list[str] = []

        signals: list[PreprocessedSignal] = []
        failed: list[str] = []

        # Import production modules
        _core = Path(__file__).resolve().parents[2] / "preprocessing_bundle" / "core"
        if str(_core) not in sys.path:
            sys.path.insert(0, str(_core))
        from signal_processing import GeomagneticSignalProcessor

        processor = GeomagneticSignalProcessor(sampling_rate=1.0)

        for vd in validated_list:
            if not vd.passed:
                warnings.append(f"{vd.station_code}: skipped (validation failed)")
                continue

            try:
                raw = vd.raw
                h_full = [float(raw.rows[i][raw.h_index]) for i in range(len(raw.rows)) if raw.h_index >= 0]
                d_full = [float(raw.rows[i][raw.d_index]) for i in range(len(raw.rows)) if raw.d_index >= 0]
                z_full = [float(raw.rows[i][raw.z_index]) for i in range(len(raw.rows)) if raw.z_index >= 0]

                import numpy as np
                h_arr = np.array(h_full, dtype=np.float64)
                d_arr = np.array(d_full, dtype=np.float64)
                z_arr = np.array(z_full, dtype=np.float64)

                result = processor.process_components(h_arr, d_arr, z_arr, apply_pc3=True)

                def pool_signal(signal, pool_size=60):
                    pad_len = (pool_size - len(signal) % pool_size) % pool_size
                    padded = np.pad(signal, (0, pad_len), mode="edge")
                    return padded.reshape(-1, pool_size).mean(axis=1)

                h_pool = pool_signal(result["h_pc3"])
                d_pool = pool_signal(result["d_pc3"])
                z_pool = pool_signal(result["z_pc3"])

                signal = PreprocessedSignal(
                    station_code=vd.station_code,
                    sample_count=len(h_pool),
                    sampling_rate_hz=raw.sampling_rate_hz,
                    h_signal=h_pool.tolist() if len(h_pool) else None,
                    d_signal=d_pool.tolist() if len(d_pool) else None,
                    z_signal=z_pool.tolist() if len(z_pool) else None,
                )
                signals.append(signal)
                log_entries.append(
                    self.log_info(
                        f"{vd.station_code}: {signal.sample_count} samples, "
                        f"pooled={len(h_pool)}"
                    )
                )
            except Exception as e:
                failed.append(vd.station_code)
                warnings.append(f"{vd.station_code}: preprocessing failed: {e}")
                log_entries.append(
                    self.log_warning(f"{vd.station_code}: preprocessing error: {e}")
                )

        context.preprocessed_signals = signals

        log_entries.append(
            self.log_info(
                f"preprocessed {len(signals)} signals, "
                f"{len(failed)} failed"
            )
        )

        return StageResult.success(
            stage_name=self.name,
            importance=self.importance,
            warnings=warnings,
            log_entries=log_entries,
            metrics=StageMetrics(
                records_processed=len(validated_list),
                records_success=len(signals),
                records_failed=len(failed),
                warnings=len(warnings),
            ),
        )
