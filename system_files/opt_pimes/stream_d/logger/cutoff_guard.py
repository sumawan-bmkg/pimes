# -*- coding: utf-8 -*-
"""
PIMES V9.5-R Stream D: Causal Cutoff Guard
Strict enforcement of causal temporal bounds and Ground Truth isolation.
"""
from datetime import datetime
from typing import Dict, Any, List

class CausalViolationError(Exception):
    """Raised when an input or evaluation violates the decision causal cutoff."""
    pass

class GroundTruthLeakageError(Exception):
    """Raised when Ground Truth information is accessed or present during decision phase."""
    pass

def assert_no_future_data(data_timestamp: datetime, decision_as_of: datetime, context: str = "") -> None:
    """Rejects any input data with a timestamp strictly greater than the decision cutoff."""
    if data_timestamp > decision_as_of:
        raise CausalViolationError(
            f"Causal cutoff violation in {context}: data_timestamp ({data_timestamp.isoformat()}) > "
            f"decision_as_of ({decision_as_of.isoformat()})"
        )

def assert_temporal_integrity(timestamps: List[datetime], decision_as_of: datetime) -> None:
    """Verifies all ingested timestamps in a batch fall strictly within or at the causal cutoff."""
    for ts in timestamps:
        assert_no_future_data(ts, decision_as_of, context="batch_telemetry")

def assert_decision_cutoff(window_start: datetime, window_end: datetime, decision_as_of: datetime) -> None:
    """Verifies analysis window bounds adhere to decision cutoff."""
    if window_end > decision_as_of:
        raise CausalViolationError(f"Window end ({window_end.isoformat()}) exceeds decision cutoff ({decision_as_of.isoformat()})")
    if window_start >= window_end:
        raise CausalViolationError(f"Window start ({window_start.isoformat()}) must be before window end ({window_end.isoformat()})")

def assert_ground_truth_not_visible(record: Dict[str, Any], phase: str = "decision") -> None:
    """
    Verifies that during the decision phase, all Ground Truth fields are strictly None / NULL.
    """
    gt_keys = [
        "ground_truth_status", "ground_truth_event_id", "ground_truth_as_of",
        "ground_truth_magnitude", "ground_truth_lat", "ground_truth_lon",
        "ground_truth_depth", "ground_truth_distance", "lead_time"
    ]
    if phase == "decision":
        for k in gt_keys:
            if record.get(k) is not None:
                raise GroundTruthLeakageError(f"Ground Truth field '{k}' is populated during decision phase: {record.get(k)}")
