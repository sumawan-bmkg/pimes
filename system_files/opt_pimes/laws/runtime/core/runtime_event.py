"""
RuntimeEvent + EventType + EventScope + EventSeverity — immutable event system.

All events frozen. Full observability metadata.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum, auto
from uuid import uuid4


class EventType(Enum):
    """All runtime event types."""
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


class EventScope(Enum):
    """Event scope for dashboard filtering."""
    GLOBAL = auto()       # RuntimeStarted/Finished
    PIPELINE = auto()     # ValidationCompleted, FusionCompleted
    STAGE = auto()        # Stage start/end
    STATION = auto()      # Per-station events


class EventSeverity(Enum):
    """Event severity for filtering and alerting."""
    TRACE = 0
    DEBUG = 1
    INFO = 2
    WARNING = 3
    ERROR = 4
    CRITICAL = 5


@dataclass(frozen=True)
class RuntimeEvent:
    """Immutable event for the scientific EventBus."""
    event_id: str
    event_type: EventType
    event_time: str
    producer: str
    scope: EventScope
    severity: EventSeverity = EventSeverity.INFO
    payload: dict = field(default_factory=dict)
    context_uuid: str = ""
    correlation_id: str = ""
    provenance_uuid: str = ""

    @staticmethod
    def create(
        event_type: EventType,
        producer: str = "",
        scope: EventScope = EventScope.STAGE,
        severity: EventSeverity = EventSeverity.INFO,
        payload: dict | None = None,
        context_uuid: str = "",
        correlation_id: str = "",
    ) -> RuntimeEvent:
        return RuntimeEvent(
            event_id=str(uuid4()),
            event_type=event_type,
            event_time=datetime.now(timezone.utc).isoformat(),
            producer=producer,
            scope=scope,
            severity=severity,
            payload=payload or {},
            context_uuid=context_uuid,
            correlation_id=correlation_id,
        )
