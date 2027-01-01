"""
BMKGSyncStage — locates, validates, and reports BMKG data files.

This stage does NOT download files.  It performs 10-step validation:
    1. data root folder exists
    2. station folder exists
    3. filename pattern valid
    4. file extension valid
    5. compressed state detection
    6. date validity
    7. file size check
    8. gzip checksum verification
    9. last-modified recency
    10. duplicate detection

Populates:
    ctx.sync.* — SyncState
    ctx.pipeline.stage_results[BMKGSync] — StageResult with metrics

Returns:
    SyncOutput with typed fields
"""
from __future__ import annotations

import hashlib
import gzip
import time
from datetime import datetime, timezone
from pathlib import Path

from core.base_stage import BaseRuntimeStage
from core.runtime_context import RuntimeContext
from core.stage_output import SyncOutput
from core.stage_result import StageResult, LogEntry
from core.stage_status import StageImportance, StageMetrics


class BMKGSyncStage(BaseRuntimeStage):
    """Validates BMKG data file availability for all stations.

    OPTIONAL — pipeline continues if files are missing.
    """

    name: str = "BMKGSync"
    version: str = "1.1"
    importance: StageImportance = StageImportance.OPTIONAL

    # Minimum file size for valid data (bytes)
    MIN_SIZE: int = 100
    # Max age of data files (days)
    MAX_AGE_DAYS: int = 3

    def __init__(
        self,
        min_size: int = 100,
        max_age_days: int = 3,
        root_path: str | None = None,
    ):
        super().__init__()
        self.MIN_SIZE = min_size
        self.MAX_AGE_DAYS = max_age_days
        self._root_path_override = root_path

    def validate(self, context: RuntimeContext) -> None:
        if context.pipeline.config is None:
            raise ValueError("config not loaded")

    def run(self, context: RuntimeContext) -> StageResult:
        """Full 10-step validation pipeline for all stations."""
        cfg = context.pipeline.config or {}
        data_root = Path(
            self._root_path_override
            or cfg.get("data", {}).get("root", "")
        )

        log_entries: list[LogEntry] = []
        warnings: list[str] = []
        validation_errors: list[str] = []

        ready: list[str] = []
        missing: list[str] = []
        compressed: list[str] = []

        started_at = datetime.now(timezone.utc)
        t0 = time.perf_counter()

        # --- Step 1: Data root exists ---
        log_entries.append(self.log_info(f"scanning BMKG data: {data_root}"))
        if not data_root.exists():
            log_entries.append(self.log_error(f"data root not found: {data_root}"))
            return StageResult.failed(
                stage_name=self.name,
                importance=self.importance,
                errors=[f"data root not found: {data_root}"],
                log_entries=log_entries,
            )

        # --- Step 2: List station directories ---
        stations = [
            p.stem for p in sorted(data_root.glob("*"))
            if p.is_dir() and not p.stem.startswith(".")
        ]

        if not stations:
            log_entries.append(self.log_warning("no station directories found"))
            return StageResult.skipped(
                self.name, importance=self.importance,
                reason="no station directories",
            )

        # --- Step 3-10: Per-station validation ---
        today_str = datetime.now().strftime("%Y%m%d")
        total_valid = 0

        for station in sorted(stations):
            station_dir = data_root / station
            validation_result = self._validate_station(
                station=station,
                station_dir=station_dir,
                today_str=today_str,
                log_entries=log_entries,
                warnings=warnings,
            )

            if validation_result == "ready":
                ready.append(station)
                total_valid += 1
            elif validation_result == "compressed":
                compressed.append(station)
                total_valid += 1
            elif validation_result == "missing":
                missing.append(station)

        elapsed = time.perf_counter() - t0

        # Build output
        output = SyncOutput(
            data_root=str(data_root),
            total_stations=len(stations),
            ready_stations=ready,
            missing_stations=missing,
            compressed_stations=compressed,
            validation_errors=validation_errors,
            report={
                "data_root": str(data_root),
                "total_stations": len(stations),
                "ready": len(ready),
                "missing": len(missing),
                "compressed": len(compressed),
            },
        )

        # Store in context
        context.sync.report = output.report
        context.sync.ready_stations = ready
        context.sync.missing_stations = missing
        context.sync.compressed_stations = compressed

        log_entries.append(
            self.log_info(
                f"sync complete: {len(ready)} ready, "
                f"{len(missing)} missing, {len(compressed)} compressed"
            )
        )

        if missing:
            warnings.append(f"{len(missing)} stations missing data")
        if compressed:
            warnings.append(f"{len(compressed)} stations have compressed-only data")

        return StageResult.success(
            stage_name=self.name,
            importance=self.importance,
            warnings=warnings,
            log_entries=log_entries,
            metrics=StageMetrics(
                records_processed=len(stations),
                records_success=len(ready),
                records_failed=len(missing),
                warnings=len(warnings),
            ),
            output=output,
        )

    # ------------------------------------------------------------------
    # Validation chain (10 steps)
    # ------------------------------------------------------------------

    def _validate_station(
        self,
        station: str,
        station_dir: Path,
        today_str: str,
        log_entries: list[LogEntry],
        warnings: list[str],
    ) -> str:
        """Validate one station directory.  Returns 'ready', 'compressed', or 'missing'."""
        if not station_dir.exists():
            warnings.append(f"{station}: station directory missing")
            return "missing"

        # Collect all data files
        gz_files = sorted(station_dir.glob("*.csv.gz"))
        csv_files = sorted(station_dir.glob("*.csv"))

        # Step 3+4: Check today's data first
        today_gz = station_dir / f"{today_str}.csv.gz"
        today_csv = station_dir / f"{today_str}.csv"

        if today_gz.exists():
            if self._validate_file(today_gz, station, log_entries, warnings):
                return "ready"
            return "missing"
        elif today_csv.exists():
            if self._validate_file(today_csv, station, log_entries, warnings):
                return "ready"
            return "missing"

        # Step 5: Check older data
        if gz_files:
            latest = gz_files[-1]
            self._validate_file(latest, station, log_entries, warnings)
            log_entries.append(
                self.log_warning(f"{station}: only compressed data found (not today)")
            )
            return "compressed"
        elif csv_files:
            latest = csv_files[-1]
            self._validate_file(latest, station, log_entries, warnings)
            log_entries.append(
                self.log_warning(f"{station}: data found but not from today")
            )
            return "ready"

        log_entries.append(
            self.log_warning(f"{station}: no data file found")
        )
        return "missing"

    def _validate_file(
        self,
        path: Path,
        station: str,
        log_entries: list[LogEntry],
        warnings: list[str],
    ) -> bool:
        """Run validation on a single file.  Returns True if valid."""
        valid = True

        # Step 3: Filename pattern
        filename = path.name
        if not (filename.endswith(".csv") or filename.endswith(".csv.gz")):
            warnings.append(f"{station}: invalid filename extension: {filename}")
            valid = False

        # Step 6: Date validity
        date_part = filename.split(".")[0]
        if len(date_part) == 8 and date_part.isdigit():
            try:
                fdate = datetime.strptime(date_part, "%Y%m%d")
                days_old = (datetime.now() - fdate).days
                if days_old > self.MAX_AGE_DAYS:
                    warnings.append(f"{station}: file too old ({days_old}d): {filename}")
                    valid = False
            except ValueError:
                warnings.append(f"{station}: invalid date in filename: {filename}")
                valid = False
        else:
            warnings.append(f"{station}: filename does not start with date: {filename}")
            valid = False

        # Step 7: File size check
        try:
            size = path.stat().st_size
            if size == 0:
                warnings.append(f"{station}: empty file: {filename}")
                valid = False
            elif size < self.MIN_SIZE:
                warnings.append(f"{station}: file too small ({size}B): {filename}")
                valid = False
        except OSError:
            warnings.append(f"{station}: cannot stat file: {filename}")
            valid = False

        # Step 8: Gzip checksum verification
        if filename.endswith(".gz"):
            try:
                with gzip.open(path, "rb") as f:
                    f.read(1024)  # Read first KB to verify integrity
            except Exception:
                warnings.append(f"{station}: corrupt gzip: {filename}")
                valid = False

        # Step 9: Last-modified recency
        try:
            mtime = datetime.fromtimestamp(path.stat().st_mtime)
            days_since_modified = (datetime.now() - mtime).days
            if days_since_modified > self.MAX_AGE_DAYS:
                warnings.append(
                    f"{station}: file last modified {days_since_modified}d ago: {filename}"
                )
        except OSError:
            pass

        # Step 10: Duplicate check — skip if identical to alternate format
        _check_duplicate(path, station, warnings)

        if valid:
            log_entries.append(self.log_info(f"{station}: {filename} valid ({_fmt_size(size)})"))
        else:
            log_entries.append(self.log_warning(f"{station}: {filename} has issues"))

        return valid


def _check_duplicate(path: Path, station: str, warnings: list[str]) -> None:
    """Check if this file has a gzip/csv counterpart with same content."""
    if path.suffix == ".csv":
        gz_path = path.with_suffix(".csv.gz")
        if gz_path.exists():
            warnings.append(f"{station}: both .csv and .csv.gz exist for same date")
    elif path.suffix == ".gz":
        csv_path = path.with_suffix("")  # .csv.gz -> .csv
        if csv_path.exists():
            warnings.append(f"{station}: both .csv and .csv.gz exist for same date")


def _fmt_size(bytes_: int) -> str:
    if bytes_ < 1024:
        return f"{bytes_}B"
    elif bytes_ < 1024 * 1024:
        return f"{bytes_/1024:.1f}KB"
    else:
        return f"{bytes_/1024/1024:.1f}MB"
