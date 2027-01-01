"""
PredictionValidator — plugin-based prediction validators.

Each validator is a self-contained plugin.
The stage orchestrates all plugins.

Plugin interface:
  validate(prediction) → list[ValidationIssue]

Built-in plugins:
  - ProbabilityValidator
  - AzimuthValidator
  - GateValidator
  - UncertaintyValidator
  - StationDuplicateValidator
  - EmbeddingValidator (future)
  - PhysicsValidator (future)
"""
from __future__ import annotations

import math
from abc import ABC, abstractmethod
from typing import Any

from core.station_data import ValidationIssue
from core.validation_enums import ValidationSeverity, ValidationCode


class PredictionValidatorPlugin(ABC):
    """Plugin-based prediction validator."""

    @property
    @abstractmethod
    def name(self) -> str:
        ...

    @abstractmethod
    def validate(self, prediction: Any, context: Any = None) -> list[ValidationIssue]:
        ...


class ProbabilityValidator(PredictionValidatorPlugin):
    """Check detection_prob is in [0, 1], not NaN/Inf."""

    name = "probability"
    min_prob: float = 0.0
    max_prob: float = 1.0

    def __init__(self, min_prob: float = -0.01, max_prob: float = 1.01):
        self.min_prob = min_prob
        self.max_prob = max_prob

    def validate(self, prediction: Any, context: Any = None) -> list[ValidationIssue]:
        issues = []
        prob = getattr(prediction, "detection_prob", float("nan"))

        if math.isnan(prob) or math.isinf(prob):
            issues.append(ValidationIssue(
                severity=ValidationSeverity.ERROR, code=ValidationCode.PRED_NAN,
                field="detection_prob", message=f"invalid probability: {prob}"))
        elif prob < self.min_prob or prob > self.max_prob:
            issues.append(ValidationIssue(
                severity=ValidationSeverity.ERROR, code=ValidationCode.PRED_OUT_OF_RANGE,
                field="detection_prob",
                message=f"probability {prob:.6f} out of range [{self.min_prob}, {self.max_prob}]",
                value=str(prob)))
        return issues


class AzimuthValidator(PredictionValidatorPlugin):
    """Check azimuth in [0, 360), not NaN/Inf."""

    name = "azimuth"

    def validate(self, prediction: Any, context: Any = None) -> list[ValidationIssue]:
        issues = []
        az = getattr(prediction, "azimuth_deg", 0.0)

        if not math.isfinite(az):
            issues.append(ValidationIssue(
                severity=ValidationSeverity.ERROR, code=ValidationCode.PRED_INVALID_AZIMUTH,
                field="azimuth_deg", message=f"invalid azimuth: {az}"))
        elif az < 0 or az >= 360:
            issues.append(ValidationIssue(
                severity=ValidationSeverity.WARNING, code=ValidationCode.PRED_INVALID_AZIMUTH,
                field="azimuth_deg", message=f"azimuth {az:.2f}° out of [0, 360)",
                value=str(az)))
        return issues


class GateValidator(PredictionValidatorPlugin):
    """Check gate_value is finite."""

    name = "gate"

    def validate(self, prediction: Any, context: Any = None) -> list[ValidationIssue]:
        issues = []
        gate = getattr(prediction, "gate_value", 0.0)
        if not math.isfinite(gate):
            issues.append(ValidationIssue(
                severity=ValidationSeverity.WARNING, code=ValidationCode.PRED_INVALID_GATE,
                field="gate_value", message=f"invalid gate: {gate}"))
        return issues


class UncertaintyValidator(PredictionValidatorPlugin):
    """Check uncertainty >= 0 and finite."""

    name = "uncertainty"

    def validate(self, prediction: Any, context: Any = None) -> list[ValidationIssue]:
        issues = []
        unc = getattr(prediction, "uncertainty", 0.0)
        if not math.isfinite(unc) or unc < 0:
            issues.append(ValidationIssue(
                severity=ValidationSeverity.WARNING, code=ValidationCode.PRED_INVALID_UNCERTAINTY,
                field="uncertainty", message=f"invalid uncertainty: {unc}",
                value=str(unc)))
        return issues


class StationDuplicateValidator(PredictionValidatorPlugin):
    """Check for duplicate station codes."""

    name = "station_duplicate"

    def __init__(self):
        self._seen: set[str] = set()

    def validate(self, prediction: Any, context: Any = None) -> list[ValidationIssue]:
        issues = []
        station = getattr(prediction, "station_code", "")
        if station in self._seen:
            issues.append(ValidationIssue(
                severity=ValidationSeverity.WARNING, code=ValidationCode.PRED_DUPLICATE,
                field="station_code", message=f"duplicate prediction for {station}"))
        self._seen.add(station)
        return issues

    def reset(self) -> None:
        self._seen.clear()
