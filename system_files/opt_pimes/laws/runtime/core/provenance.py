"""
Provenance — scientific provenance chain for all pipeline artifacts.

Every scientific artifact (RawStationData, ValidatedData, TensorData,
PredictionResult, Evidence, FusionResult, AlertDecision) carries a
Provenance record pointing to its parent.

Enables:
  - full audit trail from Alert back to raw BMKG file
  - reproducibility for research
  - troubleshooting when model changes
  - scientific publication support

Usage for chain::

    provs = Provenance.chain(
        station_code="ALR",
        batch_uuid=batch_uuid,
        stage_names=("RawDataReader", "Validation", "Tensor", "Inference"),
        model_version=cfg.MODEL_VERSION,
    )
    # provs[0].parent_uuid == ""
    # provs[1].parent_uuid == provs[0].artifact_uuid
    # provs[2].parent_uuid == provs[1].artifact_uuid
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4


@dataclass(frozen=True)
class Provenance:
    """Scientific provenance record for one pipeline artifact.

    Fields
    ------
    artifact_uuid : str
        Unique ID for this artifact instance.
    parent_uuid : str
        UUID of the source artifact (empty for root).
    checksum : str
        SHA-256 hex of artifact content (empty if not computed).
    batch_uuid : str
        UUID of the batch run.
    station_code : str
        BMKG station code (ALR, GTO, etc.).
    model_version : str
        Version of the ML model used.
    checkpoint_hash : str
        SHA-256 of model checkpoint file.
    pipeline_version : str
        Version of the pipeline definition.
    stage_name : str
        Which stage produced this artifact.
    created_at : str
        ISO timestamp.
    processing_history : tuple[str, ...]
        Ordered list of processing steps applied.
    """
    artifact_uuid: str = ""
    parent_uuid: str = ""
    checksum: str = ""
    batch_uuid: str = ""
    station_code: str = ""
    model_version: str = ""
    checkpoint_hash: str = ""
    pipeline_version: str = ""
    stage_name: str = ""
    created_at: str = ""
    processing_history: tuple[str, ...] = ()

    @staticmethod
    def create(
        station_code: str = "",
        parent_uuid: str = "",
        batch_uuid: str = "",
        model_version: str = "",
        checkpoint_hash: str = "",
        pipeline_version: str = "",
        checksum: str = "",
        stage_name: str = "",
    ) -> Provenance:
        return Provenance(
            artifact_uuid=str(uuid4()),
            parent_uuid=parent_uuid,
            checksum=checksum,
            batch_uuid=batch_uuid,
            station_code=station_code,
            model_version=model_version,
            checkpoint_hash=checkpoint_hash,
            pipeline_version=pipeline_version,
            stage_name=stage_name,
            created_at=datetime.now(timezone.utc).isoformat(),
        )

    @staticmethod
    def chain(
        station_code: str,
        batch_uuid: str,
        stage_names: tuple[str, ...],
        checksums: tuple[str, ...] | None = None,
        model_version: str = "",
        checkpoint_hash: str = "",
        pipeline_version: str = "",
    ) -> list[Provenance]:
        """Build ordered provenance chain for one station through stages.

        Each node's ``parent_uuid`` points to the previous node.
        First node has ``parent_uuid == ""``.
        """
        ck = checksums or ()
        chain_list: list[Provenance] = []
        for i, stage in enumerate(stage_names):
            parent = chain_list[-1].artifact_uuid if chain_list else ""
            prov = Provenance.create(
                station_code=station_code,
                parent_uuid=parent,
                batch_uuid=batch_uuid,
                model_version=model_version,
                checkpoint_hash=checkpoint_hash,
                pipeline_version=pipeline_version,
                checksum=ck[i] if i < len(ck) else "",
                stage_name=stage,
            )
            chain_list.append(prov)
        return chain_list

    @staticmethod
    def compute_checksum(obj: Any) -> str:
        """SHA-256 hex digest of a JSON-serializable object."""
        raw = json.dumps(obj, sort_keys=True, default=str)
        return hashlib.sha256(raw.encode()).hexdigest()[:16]

    def to_dict(self) -> dict:
        return {
            "artifact_uuid": self.artifact_uuid,
            "parent_uuid": self.parent_uuid,
            "checksum": self.checksum,
            "batch_uuid": self.batch_uuid,
            "station_code": self.station_code,
            "model_version": self.model_version,
            "checkpoint_hash": self.checkpoint_hash,
            "pipeline_version": self.pipeline_version,
            "stage_name": self.stage_name,
            "created_at": self.created_at,
            "processing_history": list(self.processing_history),
        }
