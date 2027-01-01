"""
ValidationIssue enums — type-safe, no typo risk.
"""
from __future__ import annotations

from enum import Enum, auto


class ValidationSeverity(Enum):
    """Severity levels for validation issues."""
    ERROR = auto()
    WARNING = auto()
    INFO = auto()


class ValidationCode(Enum):
    """Known validation issue codes."""

    # Data validation (VAL-xxx)
    MISSING_COMPONENT = "VAL-001"
    INVALID_DATE = "VAL-002"
    UNKNOWN_STATION = "VAL-003"
    GAP_EXCEEDS_TOLERANCE = "VAL-004"
    NAN_IN_DATA = "VAL-005"
    NON_NUMERIC_VALUES = "VAL-006"
    INSUFFICIENT_ROWS = "VAL-007"
    DUPLICATE_TIMESTAMPS = "VAL-008"
    FILE_TOO_OLD = "VAL-009"
    FILE_TOO_SMALL = "VAL-010"
    INCONSISTENT_SAMPLING = "VAL-011"
    NO_NUMERIC_COLUMNS = "VAL-012"
    TIMESTAMP_GAP = "VAL-013"
    FILE_IN_FUTURE = "VAL-014"

    # Tensor validation (TENSOR-xxx)
    TENSOR_NONE = "TENSOR-001"
    TENSOR_NAN = "TENSOR-002"
    TENSOR_INF = "TENSOR-003"
    TENSOR_SHAPE = "TENSOR-004"
    TENSOR_CHANNELS = "TENSOR-005"
    TENSOR_RANGE = "TENSOR-006"

    # Prediction validation (PRED-xxx)
    PRED_NONE = "PRED-001"
    PRED_NAN = "PRED-002"
    PRED_OUT_OF_RANGE = "PRED-003"
    PRED_INVALID_AZIMUTH = "PRED-004"
    PRED_DUPLICATE = "PRED-005"
    PRED_INVALID_GATE = "PRED-006"
    PRED_INVALID_UNCERTAINTY = "PRED-007"
