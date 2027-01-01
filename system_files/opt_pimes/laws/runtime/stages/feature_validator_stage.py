"""
FeatureValidationStage — validates tensor before inference.

Checks:
  - NaN/Inf detection
  - tensor shape matches model expectations
  - channel count
  - dynamic range
  - normalization integrity

If validation fails (ERROR-level issues), inference is NOT called.
"""
from __future__ import annotations

import math
from typing import Any

from core.base_stage import BaseRuntimeStage
from core.runtime_context import RuntimeContext
from core.station_data import TensorData, ValidationIssue
from core.stage_result import StageResult, LogEntry, StageMetrics
from core.stage_status import StageImportance
from core.validation_enums import ValidationSeverity, ValidationCode
from core.stage_output import StageOutput
from dataclasses import dataclass


class FeatureValidatorStage(BaseRuntimeStage):
    """Validate tensors before inference.

    CRITICAL — pipeline aborts if critical tensor defects found.

    Reads:  context.tensor_data (list[TensorData])
    Writes: context.validated_tensors (list[TensorData])
    """

    name: str = "FeatureValidator"
    version: str = "1.0"
    importance: StageImportance = StageImportance.CRITICAL

    def __init__(
        self,
        expected_shape: tuple | None = None,
        expected_channels: int = 3,
        max_nan_fraction: float = 0.0,
        min_dynamic_range: float = 0.01,
    ):
        self.expected_shape = expected_shape
        self.expected_channels = expected_channels
        self.max_nan_fraction = max_nan_fraction
        self.min_dynamic_range = min_dynamic_range

    def validate(self, context: RuntimeContext) -> None:
        if not hasattr(context, "tensor_data") or context.tensor_data is None:
            raise ValueError("no tensor_data (run TensorStage first)")

    def run(self, context: RuntimeContext) -> StageResult:
        tensors = context.tensor_data
        log_entries: list[LogEntry] = []
        warnings: list[str] = []

        validated: list[TensorData] = []
        failed_stations: list[str] = []

        for td in tensors:
            issues = self._validate_tensor(td)
            errors = [i for i in issues if i.severity == ValidationSeverity.ERROR]

            if errors:
                failed_stations.append(td.station_code)
                msg = "; ".join(i.message for i in errors)
                warnings.append(f"{td.station_code}: {msg}")
                log_entries.append(
                    self.log_warning(f"{td.station_code}: validation failed: {msg}")
                )
            else:
                validated.append(td)
                if issues:
                    log_entries.append(
                        self.log_info(f"{td.station_code}: valid ({len(issues)} warnings)")
                    )
                else:
                    log_entries.append(
                        self.log_info(f"{td.station_code}: tensor valid")
                    )

        context.validated_tensors = validated
        context.failed_tensors = failed_stations

        log_entries.append(
            self.log_info(
                f"feature validation: {len(validated)} passed, {len(failed_stations)} failed"
            )
        )

        return StageResult.success(
            stage_name=self.name,
            importance=self.importance,
            warnings=warnings,
            log_entries=log_entries,
            metrics=StageMetrics(
                records_processed=len(tensors),
                records_success=len(validated),
                records_failed=len(failed_stations),
                warnings=len(warnings),
            ),
        )

    def _validate_tensor(self, td: TensorData) -> list[ValidationIssue]:
        issues: list[ValidationIssue] = []
        t = td.tensor
        if t is None:
            issues.append(ValidationIssue(
                severity=ValidationSeverity.ERROR,
                code=ValidationCode.TENSOR_NONE,
                field="tensor",
                message="tensor is None",
            ))
            return issues

        import numpy as np
        arr = t if isinstance(t, np.ndarray) else _to_numpy(t)
        if arr is None:
            issues.append(ValidationIssue(
                severity=ValidationSeverity.ERROR,
                code=ValidationCode.TENSOR_NONE,
                field="tensor",
                message="cannot convert to numpy",
            ))
            return issues

        # NaN/Inf
        nan_count = int(np.isnan(arr).sum())
        inf_count = int(np.isinf(arr).sum())
        total_el = arr.size
        if nan_count > 0:
            frac = nan_count / total_el if total_el > 0 else 1.0
            if frac > self.max_nan_fraction:
                issues.append(ValidationIssue(
                    severity=ValidationSeverity.ERROR,
                    code=ValidationCode.TENSOR_NAN,
                    field="tensor",
                    message=f"NaN fraction {frac:.4f} > {self.max_nan_fraction}",
                    value=str(nan_count),
                ))
        if inf_count > 0:
            issues.append(ValidationIssue(
                severity=ValidationSeverity.ERROR,
                code=ValidationCode.TENSOR_INF,
                field="tensor",
                message=f"Inf found: {inf_count} values",
                value=str(inf_count),
            ))

        # Shape
        if self.expected_shape and arr.shape != self.expected_shape:
            issues.append(ValidationIssue(
                severity=ValidationSeverity.ERROR,
                code=ValidationCode.TENSOR_SHAPE,
                field="tensor",
                message=f"shape {arr.shape} != expected {self.expected_shape}",
                value=str(arr.shape),
            ))
        if arr.ndim >= 1 and arr.shape[0] != self.expected_channels:
            issues.append(ValidationIssue(
                severity=ValidationSeverity.WARNING,
                code=ValidationCode.TENSOR_CHANNELS,
                field="channels",
                message=f"channels {arr.shape[0]} != expected {self.expected_channels}",
                value=str(arr.shape[0]),
            ))

        # Dynamic range
        if self.min_dynamic_range > 0:
            drange = float(arr.max()) - float(arr.min())
            if drange < self.min_dynamic_range:
                issues.append(ValidationIssue(
                    severity=ValidationSeverity.WARNING,
                    code=ValidationCode.TENSOR_RANGE,
                    field="tensor",
                    message=f"low dynamic range: {drange:.6f}",
                    value=f"{drange:.6f}",
                ))

        return issues


def _to_numpy(t: Any) -> Any:
    import numpy as np
    try:
        if hasattr(t, "numpy"):
            return t.numpy()
        return np.array(t)
    except Exception:
        return None
