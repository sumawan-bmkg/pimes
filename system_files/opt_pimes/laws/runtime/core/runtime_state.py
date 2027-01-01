"""
RuntimeState — domain-specific state containers for RuntimeContext.

Prevents RuntimeContext from becoming a God Object.

Each domain has its own dataclass:
    HealthState       — health check results
    SyncState         — BMKG sync results
    InferenceState    — per-station inference results
    FusionState       — fusion decision
    AlertState        — alert results
    PersistenceState  — archive path, batch_id
    MonitorState      — monitor summary
    MetricsState      — prometheus metrics
    PipelineState     — pipeline lifecycle metadata
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from core.runtime_snapshot import RuntimeSnapshot


# ====================================================================
# Health
# ====================================================================

@dataclass
class HealthState:
    """System readiness state set by HealthStage."""
    report: dict | None = None
    checkpoint_ok: bool = False
    device: str = ""
    runtime_version: str = ""
    model_version: str = ""


# ====================================================================
# BMKG Sync
# ====================================================================

@dataclass
class SyncState:
    """BMKG file synchronisation state set by BMKGSyncStage."""
    report: dict | None = None
    ready_stations: list[str] = field(default_factory=list)
    missing_stations: list[str] = field(default_factory=list)
    compressed_stations: list[str] = field(default_factory=list)


# ====================================================================
# Inference
# ====================================================================

@dataclass
class InferenceState:
    """Batch inference state set by InferenceStage."""
    results: list[dict] | None = None
    total_stations: int = 0
    successful: int = 0
    missing_data: int = 0
    failed: int = 0


# ====================================================================
# Fusion
# ====================================================================

@dataclass
class FusionState:
    """Fusion decision set by FusionStage."""
    result: dict | None = None
    decision: str = ""        # ALERT | NORMAL | NO_DATA
    best_station: str = ""
    max_probability: float = 0.0
    mean_probability: float = 0.0
    active_stations: int = 0


# ====================================================================
# Alert
# ====================================================================

@dataclass
class AlertState:
    """Alert results set by AlertStage."""
    alerts: list[dict] = field(default_factory=list)
    total_alerts: int = 0


# ====================================================================
# Persistence
# ====================================================================

@dataclass
class PersistenceState:
    """File + database persistence state."""
    archive_path: Path | None = None
    batch_id: int | None = None


# ====================================================================
# Monitor
# ====================================================================

@dataclass
class MonitorState:
    """Runtime monitoring state."""
    summary: dict | None = None


# ====================================================================
# Metrics
# ====================================================================

@dataclass
class MetricsState:
    """Prometheus / metrics state."""
    prometheus_text: str = ""


# ====================================================================
# Pipeline
# ====================================================================

@dataclass
class PipelineState:
    """Pipeline lifecycle metadata."""
    started_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    config: Any = None
    logger: Any = None
    snapshot: RuntimeSnapshot | None = None
    elapsed_seconds: float = 0.0

    # Stage execution history
    stage_results: dict[str, Any] = field(default_factory=dict)

    # Stage manifest records (StageManifest.to_dict())
    stage_manifests: list[dict] = field(default_factory=list)
