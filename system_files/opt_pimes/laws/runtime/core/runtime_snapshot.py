"""
RuntimeSnapshot — immutable runtime state snapshot.

Represents the complete state of one scheduler cycle in a frozen,
immutable structure.  Created by RuntimeSnapshotBuilder after all
pipeline stages complete.  Read by ArchiveWriter, DBWriter, API,
Metrics, and Monitor.

Design:
    frozen=True  — no mutation after construction
    all fields   — Optional to allow incremental assembly
    no methods   — pure data, no business logic
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Optional


@dataclass(frozen=True)
class RuntimeSnapshot:
    """Immutable state snapshot of one scheduler cycle.

    Created by :class:`RuntimeSnapshotBuilder` after all pipeline
    stages have completed.  Every downstream consumer reads from this
    snapshot — ArchiveWriter, DBWriter, API, Metrics, Monitor.

    Once frozen, no module can modify the snapshot contents.
    """

    # ------------------------------------------------------------------
    # Runtime metadata
    # ------------------------------------------------------------------
    runtime_version: str = ""
    model_version: str = ""
    run_time: Optional[str] = None
    elapsed_seconds: float = 0.0

    # ------------------------------------------------------------------
    # Health check
    # ------------------------------------------------------------------
    health_report: Optional[dict] = None

    # ------------------------------------------------------------------
    # BMKG sync
    # ------------------------------------------------------------------
    sync_report: Optional[dict] = None

    # ------------------------------------------------------------------
    # Batch inference
    # ------------------------------------------------------------------
    batch_results: Optional[list[dict]] = None

    # ------------------------------------------------------------------
    # Fusion
    # ------------------------------------------------------------------
    fusion_result: Optional[dict] = None

    # ------------------------------------------------------------------
    # Alerts
    # ------------------------------------------------------------------
    alerts: Optional[list[dict]] = None

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------
    archive_path: Optional[Path] = None
    batch_id: Optional[int] = None

    # ------------------------------------------------------------------
    # Pipeline manifest (pipeline-level audit record)
    # ------------------------------------------------------------------
    pipeline_manifest: Optional[dict] = None

    # ------------------------------------------------------------------
    # Stage audit manifests
    # ------------------------------------------------------------------
    stage_manifests: Optional[list[dict]] = None

    # ------------------------------------------------------------------
    # Artifact provenance graph (traceability chain)
    # ------------------------------------------------------------------
    artifact_graph: Optional[list[list[dict]]] = None

    # ------------------------------------------------------------------
    # Monitoring & metrics
    # ------------------------------------------------------------------
    monitor_summary: Optional[dict] = None
    prometheus_metrics: Optional[str] = None

    # ------------------------------------------------------------------
    # Statistics
    # ------------------------------------------------------------------
    total_stations: int = 0
    successful_stations: int = 0
    missing_data_stations: int = 0
    failed_stations: int = 0
    total_alerts: int = 0

    # ------------------------------------------------------------------
    # Convenience properties
    # ------------------------------------------------------------------

    @property
    def runtime_summary(self) -> dict:
        """Short summary dict for logging and inline reports."""
        return {
            "model": self.model_version,
            "date": self.run_time,
            "total": self.total_stations,
            "success": self.successful_stations,
            "missing": self.missing_data_stations,
            "failed": self.failed_stations,
        }

    @property
    def as_runtime_payload(self) -> dict:
        """Full runtime+results payload (for JSON file and DB).

        Matches the schema of ``runtime_results.json``.
        """
        return {
            "runtime": self.runtime_summary,
            "results": self.batch_results or [],
        }

    @property
    def statistics(self) -> dict:
        """Aggregate statistics across all cycles (single-cycle view)."""
        return {
            "total_batches": 1,
            "processed": self.total_stations,
            "success": self.successful_stations,
            "missing": self.missing_data_stations,
            "failed": self.failed_stations,
            "alerts": self.total_alerts,
        }
