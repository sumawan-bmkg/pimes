"""
Validators — small, composable, single-responsibility.

Each validator:
  - takes RawStationData (not CSV, not files, not paths)
  - returns list of ValidationIssue (empty = pass)
  - is independently testable
  - can be swapped/added without touching ValidationStage

Validators know nothing about CSV, GZIP, or filesystem.
"""
from __future__ import annotations

import re
from datetime import datetime

from core.station_data import RawStationData, ValidationIssue


class StationCodeValidator:
    """Check station code is in known whitelist."""

    CODE = "VAL-001"

    KNOWN = {
        "ALR", "AMB", "CLP", "GTO", "KPY", "LPS", "LUT", "LWA", "LWK",
        "MLB", "PLU", "ROT", "SBG", "SCN", "SKB", "SMI", "SRG", "SRO",
        "TNT", "TRD", "TRT", "YOG",
    }

    def __init__(self, known: set[str] | None = None):
        if known:
            self.KNOWN = known

    def validate(self, raw: RawStationData) -> list[ValidationIssue]:
        if raw.station_code not in self.KNOWN:
            return [
                ValidationIssue(
                    code=self.CODE,
                    severity="ERROR",
                    field="station_code",
                    message=f"unknown station code",
                    value=raw.station_code,
                )
            ]
        return []


class DateValidator:
    """Check file date is valid and not too old/future."""

    CODE = "VAL-002"

    def __init__(self, max_age_days: int = 3, max_future_days: int = 1):
        self.max_age_days = max_age_days
        self.max_future_days = max_future_days

    def validate(self, raw: RawStationData) -> list[ValidationIssue]:
        issues: list[ValidationIssue] = []
        date_str = raw.file_date
        if not date_str or not re.match(r"^\d{8}$", date_str):
            issues.append(ValidationIssue(
                code=self.CODE, severity="ERROR", field="file_date",
                message="invalid or missing date in filename", value=date_str,
            ))
            return issues

        try:
            fdate = datetime.strptime(date_str, "%Y%m%d").date()
            today = datetime.now().date()
            delta = (today - fdate).days
            if delta > self.max_age_days:
                issues.append(ValidationIssue(
                    code=self.CODE, severity="ERROR", field="file_date",
                    message=f"file too old: {delta} days", value=date_str,
                ))
            if delta < -self.max_future_days:
                issues.append(ValidationIssue(
                    code=self.CODE, severity="ERROR", field="file_date",
                    message=f"file date in future", value=date_str,
                ))
        except ValueError:
            issues.append(ValidationIssue(
                code=self.CODE, severity="ERROR", field="file_date",
                message="cannot parse date", value=date_str,
            ))
        return issues


class ComponentValidator:
    """Check H, D, Z columns present."""

    CODE = "VAL-003"

    def validate(self, raw: RawStationData) -> list[ValidationIssue]:
        issues: list[ValidationIssue] = []
        if not raw.component_h:
            issues.append(ValidationIssue(
                code=self.CODE, severity="ERROR", field="H",
                message="missing H component", value="",
            ))
        if not raw.component_d:
            issues.append(ValidationIssue(
                code=self.CODE, severity="ERROR", field="D",
                message="missing D component", value="",
            ))
        if not raw.component_z:
            issues.append(ValidationIssue(
                code=self.CODE, severity="ERROR", field="Z",
                message="missing Z component", value="",
            ))
        return issues


class GapValidator:
    """Check timestamp gaps using metadata-derived tolerance.

    Uses raw.expected_interval_seconds (from sampling_rate_hz).
    Does NOT guess from data.  Does NOT access files.
    """

    CODE = "VAL-004"

    def __init__(self, tolerance_factor: float = 2.0):
        self.tolerance_factor = tolerance_factor

    def validate(self, raw: RawStationData) -> list[ValidationIssue]:
        issues: list[ValidationIssue] = []
        rows = raw.rows
        ts_idx = raw.timestamp_index

        if len(rows) < 3:
            return issues

        expected = raw.expected_interval_seconds
        tolerance = expected * self.tolerance_factor

        times = []
        for row in rows:
            try:
                t = self._parse_ts(row[ts_idx])
                if t is not None:
                    times.append(t)
            except (IndexError, ValueError):
                continue

        for i in range(1, len(times)):
            gap = (times[i] - times[i-1]).total_seconds()
            if gap > tolerance:
                issues.append(ValidationIssue(
                    code=self.CODE, severity="ERROR", field="timestamp",
                    message=f"gap exceeds tolerance ({gap:.0f}s > {tolerance:.0f}s)",
                    value=f"{gap:.0f}s",
                ))

        return issues

    @staticmethod
    def _parse_ts(s: str) -> datetime | None:
        for fmt in [
            "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S",
            "%Y/%m/%d %H:%M:%S", "%d/%m/%Y %H:%M:%S",
            "%Y%m%d %H:%M:%S",
        ]:
            try:
                return datetime.strptime(s.strip(), fmt)
            except (ValueError, AttributeError):
                pass
        return None


class IntegrityValidator:
    """Check for NaN, empty, or non-numeric values in H, D, Z columns."""

    CODE = "VAL-005"

    def validate(self, raw: RawStationData) -> list[ValidationIssue]:
        issues: list[ValidationIssue] = []
        rows = raw.rows
        numeric_cols = [
            i for i in [raw.h_index, raw.d_index, raw.z_index] if i >= 0
        ]

        if not numeric_cols:
            issues.append(ValidationIssue(
                code=self.CODE, severity="ERROR", field="components",
                message="no numeric component columns to validate", value="",
            ))
            return issues

        nan_count = 0
        bad_count = 0

        for row in rows:
            for col_idx in numeric_cols:
                try:
                    val = row[col_idx].strip()
                    if not val or val.upper() in ("NAN", "NULL", "NA", ""):
                        nan_count += 1
                    else:
                        float(val)
                except (ValueError, IndexError):
                    bad_count += 1

        if nan_count > 0:
            issues.append(ValidationIssue(
                code=self.CODE, severity="ERROR", field="data_values",
                message=f"NaN/empty values found in numeric columns",
                value=f"{nan_count}",
            ))
        if bad_count > 0:
            issues.append(ValidationIssue(
                code=self.CODE, severity="ERROR", field="data_values",
                message="non-numeric values in numeric columns",
                value=f"{bad_count}",
            ))

        return issues
