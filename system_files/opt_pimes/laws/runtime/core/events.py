"""
Event — frozen event payload for the scientific EventBus.

Every event carries:
  - type (constant)
  - payload (dict)
  - source (stage name)
  - timestamp
  - provenance_uuid (optional)
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


# ── Event Types ────────────────────────────────────────────────

class EventType:
    RUNTIME_STARTED = "runtime_started"
    HEALTH_COMPLETED = "health_completed"
    BMKG_SYNC_COMPLETED = "bmkg_sync_completed"
    RAW_DATA_LOADED = "raw_data_loaded"
    VALIDATION_COMPLETED = "validation_completed"
    SIGNAL_PROCESSED = "signal_processed"
    TENSOR_CREATED = "tensor_created"
    INFERENCE_COMPLETED = "inference_completed"
    PREDICTION_VALIDATED = "prediction_validated"
    FUSION_COMPLETED = "fusion_completed"
    DECISION_COMPLETED = "decision_completed"
    ALERT_RAISED = "alert_raised"
    ARCHIVE_COMPLETED = "archive_completed"
    DATABASE_COMPLETED = "database_completed"
    RUNTIME_FINISHED = "runtime_finished"

    ALL = frozenset({
        RUNTIME_STARTED, HEALTH_COMPLETED, BMKG_SYNC_COMPLETED,
        RAW_DATA_LOADED, VALIDATION_COMPLETED, SIGNAL_PROCESSED,
        TENSOR_CREATED, INFERENCE_COMPLETED, PREDICTION_VALIDATED,
        FUSION_COMPLETED, DECISION_COMPLETED, ALERT_RAISED,
        ARCHIVE_COMPLETED, DATABASE_COMPLETED, RUNTIME_FINISHED,
    })


# ── Event ──────────────────────────────────────────────────────

@dataclass(frozen=True)
class Event:
    """Immutable event published by pipeline stages."""
    event_type: str = ""
    payload: dict = field(default_factory=dict)
    source: str = ""
    timestamp: str = ""
    provenance_uuid: str = ""

    @staticmethod
    def create(
        event_type: str,
        source: str = "",
        payload: dict | None = None,
        provenance_uuid: str = "",
    ) -> Event:
        """Factory with auto-timestamp."""
        return Event(
            event_type=event_type,
            payload=payload or {},
            source=source,
            timestamp=datetime.now(timezone.utc).isoformat(),
            provenance_uuid=provenance_uuid,
        )
