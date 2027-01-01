"""
ValidationStage — composes small validators over RawStationData.

Does NOT read files.  Does NOT know about CSV/GZIP.
Receives already-parsed RawStationData from RawDataReaderStage.
Produces ValidatedStationData with structured ValidationIssues.
"""
from __future__ import annotations

from core.base_stage import BaseRuntimeStage
from core.runtime_context import RuntimeContext
from core.station_data import RawStationData, ValidatedStationData, ValidationIssue
from core.stage_output import StageOutput, ValidationOutput
from core.stage_result import StageResult, LogEntry, StageMetrics
from core.stage_status import StageImportance
from core.validators import (
    StationCodeValidator,
    DateValidator,
    ComponentValidator,
    GapValidator,
    IntegrityValidator,
)


class ValidationStage(BaseRuntimeStage):
    """Composes small validators over RawStationData.

    Reads:  context.raw_data (list of RawStationData)
    Writes: context.validated_data (list of ValidatedStationData)
    """

    name: str = "Validation"
    version: str = "4.0"
    importance: StageImportance = StageImportance.OPTIONAL

    def __init__(self, validators: list | None = None):
        super().__init__()
        if validators is not None:
            self.validators = validators
        else:
            self.validators = [
                StationCodeValidator(),
                DateValidator(),
                ComponentValidator(),
                GapValidator(tolerance_factor=2.0),
                IntegrityValidator(),
            ]

    def validate(self, context: RuntimeContext) -> None:
        if not hasattr(context, "raw_data") or context.raw_data is None:
            raise ValueError("no raw_data in context (run RawDataReaderStage first)")

    def run(self, context: RuntimeContext) -> StageResult:
        raw_list = context.raw_data
        log_entries: list[LogEntry] = []
        warnings: list[str] = []

        # Allow pipeline config to override DateValidator max_age_days.
        cfg = context.pipeline.config or {}
        max_age = cfg.get("validation", {}).get("max_age_days")
        if max_age is not None:
            for v in self.validators:
                if isinstance(v, DateValidator):
                    v.max_age_days = int(max_age)

        validated: list[ValidatedStationData] = []
        station_reasons: dict[str, list[ValidationIssue]] = {}
        per_station_failed: dict[str, int] = {}

        for raw in raw_list:
            all_issues: list[ValidationIssue] = []

            for validator in self.validators:
                issues = validator.validate(raw)
                all_issues.extend(issues)

            errors = [i for i in all_issues if i.severity == "ERROR"]
            passed = len(errors) == 0

            vd = ValidatedStationData(
                raw=raw,
                passed=passed,
                issues=tuple(all_issues),
            )
            validated.append(vd)

            if passed:
                log_entries.append(
                    self.log_info(f"{raw.station_code}: PASS ({len(all_issues)} warnings)")
                )
            else:
                station_reasons[raw.station_code] = errors
                per_station_failed[raw.station_code] = len(errors)
                log_entries.append(
                    self.log_warning(
                        f"{raw.station_code}: FAIL ({len(errors)} errors): "
                        f"{errors[0].message}"
                    )
                )

        context.validated_data = validated

        total_pass = len(raw_list) - len(station_reasons)
        total_fail = len(station_reasons)

        log_entries.append(
            self.log_info(
                f"validation complete: {total_pass} passed, "
                f"{total_fail} failed, {sum(per_station_failed.values())} total errors"
            )
        )

        output = ValidationOutput(
            total_validations=len(raw_list),
            passed=total_pass,
            failed=total_fail,
            station_results={vd.station_code: vd.passed for vd in validated},
            errors={k: [str(i) for i in v] for k, v in station_reasons.items()},
        )

        if station_reasons:
            warnings.append(f"{total_fail} stations failed validation")

        return StageResult.success(
            stage_name=self.name,
            importance=self.importance,
            warnings=warnings,
            log_entries=log_entries,
            metrics=StageMetrics(
                records_processed=len(raw_list),
                records_success=total_pass,
                records_failed=total_fail,
                warnings=len(warnings),
            ),
            output=output,
        )


from dataclasses import dataclass


@dataclass
class ValidationOutput(StageOutput):
    total_validations: int = 0
    passed: int = 0
    failed: int = 0
    station_results: dict[str, bool] | None = None
    errors: dict[str, list[str]] | None = None
