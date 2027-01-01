"""
RawDataReaderStage — delegates to LegacyReaderAdapter for zero-science-change reading.

Uses read_604rcsv_new_python internally (via LegacyReaderAdapter)
to guarantee identical raw samples as legacy runtime.
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from core.base_stage import BaseRuntimeStage
from core.runtime_context import RuntimeContext
from core.legacy_reader_adapter import LegacyReaderAdapter
from core.station_data import RawStationData
from core.stage_output import StageOutput
from core.stage_result import StageResult, LogEntry, StageMetrics
from core.stage_status import StageImportance


class RawDataReaderStage(BaseRuntimeStage):
    """Orchestrates LegacyReaderAdapter per station.

    OPTIONAL.  Reads from context.sync.ready_stations.
    Falls back to scanning data root.

    Uses LegacyReaderAdapter which internally calls
    read_604rcsv_new_python — guaranteeing identical raw samples
    as legacy runtime.

    Writes: context.raw_data (list of RawStationData)
    """

    name: str = "RawDataRead"
    version: str = "2.0"
    importance: StageImportance = StageImportance.OPTIONAL

    def __init__(self, root_path: str | None = None, adapter: LegacyReaderAdapter | None = None):
        super().__init__()
        self._root_path_override = root_path
        self._adapter = adapter or LegacyReaderAdapter()

    def validate(self, context: RuntimeContext) -> None:
        if context.pipeline.config is None:
            raise ValueError("config not loaded")

    def run(self, context: RuntimeContext) -> StageResult:
        cfg = context.pipeline.config or {}
        data_root = Path(
            self._root_path_override or cfg.get("data", {}).get("root", "")
        )

        log_entries: list[LogEntry] = []
        warnings: list[str] = []

        stations = context.sync.ready_stations or []

        if not stations:
            if data_root.exists():
                stations = [
                    p.stem for p in sorted(data_root.glob("*"))
                    if p.is_dir() and not p.stem.startswith(".")
                ]
            else:
                log_entries.append(self.log_error(f"data root not found: {data_root}"))
                return StageResult.failed(
                    stage_name=self.name,
                    importance=self.importance,
                    errors=[f"data root not found: {data_root}"],
                    log_entries=log_entries,
                )

        now = datetime.now()
        year = int(cfg.get("year", now.year))
        month = int(cfg.get("month", now.month))
        day = int(cfg.get("day", now.day))

        raw_list: list[RawStationData] = []

        for station_code in stations:
            try:
                raw = self._adapter.read(
                    station_code=station_code,
                    year=year,
                    month=month,
                    day=day,
                    data_root=str(data_root),
                )
                if raw is not None and raw.row_count > 0:
                    raw_list.append(raw)
                    log_entries.append(
                        self.log_info(
                            f"{station_code}: {raw.row_count} rows, "
                            f"{raw.sampling_rate_hz}Hz (legacy reader)"
                        )
                    )
                else:
                    warnings.append(f"{station_code}: no data from legacy reader")
            except Exception as e:
                warnings.append(f"{station_code}: legacy reader failed: {e}")
                log_entries.append(
                    self.log_warning(f"{station_code}: {e}")
                )

        context.raw_data = raw_list

        log_entries.append(self.log_info(f"read {len(raw_list)} station files"))

        return StageResult.success(
            stage_name=self.name,
            importance=self.importance,
            warnings=warnings,
            log_entries=log_entries,
            metrics=StageMetrics(
                records_processed=len(stations),
                records_success=len(raw_list),
                records_failed=len(stations) - len(raw_list),
            ),
            output=RawDataReaderOutput(
                stations_read=len(raw_list),
                stations_failed=len(stations) - len(raw_list),
            ),
        )


from dataclasses import dataclass


@dataclass
class RawDataReaderOutput(StageOutput):
    """Output of RawDataReaderStage."""
    stations_read: int = 0
    stations_failed: int = 0
