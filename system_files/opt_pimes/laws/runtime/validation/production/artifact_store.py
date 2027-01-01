"""
Artifact store — UUID-tagged artifact storage with full provenance chain.
"""
from __future__ import annotations

import hashlib
import json
import time
import uuid
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any

import numpy as np


@dataclass
class ArtifactRecord:
    """Single scientific artifact with full provenance."""
    uuid: str = ""
    pipeline: str = ""           # "legacy" | "runtimekernel"
    stage: str = ""              # "signal_processing", "tensor", "inference", etc.
    station: str = ""
    datetime: str = ""
    parent_uuid: str = ""        # upstream artifact UUID
    creation_ts: float = 0.0
    checksum: str = ""
    shape: str = ""
    dtype: str = ""
    data: Any = None             # numpy array or dict or float
    metadata: dict = field(default_factory=dict)

    def __post_init__(self):
        if not self.uuid:
            self.uuid = str(uuid.uuid4())[:12]
        if not self.creation_ts:
            self.creation_ts = time.time()


class ArtifactStore:
    """Stores artifacts per pipeline with full provenance."""

    def __init__(self, base_dir: str):
        self.base_dir = Path(base_dir)
        self.records: dict[str, ArtifactRecord] = {}
        self.by_pipeline: dict[str, list[str]] = {"legacy": [], "runtimekernel": []}

    def put(
        self,
        pipeline: str,
        stage: str,
        station: str,
        datetime: str,
        data: Any,
        parent_uuid: str = "",
        metadata: dict | None = None,
    ) -> ArtifactRecord:
        """Store an artifact and return its record."""
        rec = ArtifactRecord(
            pipeline=pipeline,
            stage=stage,
            station=station,
            datetime=datetime,
            parent_uuid=parent_uuid,
            data=data,
            metadata=metadata or {},
        )
        # Compute checksum
        if isinstance(data, np.ndarray):
            rec.checksum = hashlib.sha256(data.tobytes()).hexdigest()[:16]
            rec.shape = str(data.shape)
            rec.dtype = str(data.dtype)
        elif isinstance(data, dict):
            rec.checksum = hashlib.sha256(json.dumps(data, sort_keys=True, default=str).encode()).hexdigest()[:16]
        elif isinstance(data, (int, float)):
            rec.checksum = hashlib.sha256(str(data).encode()).hexdigest()[:16]
        else:
            rec.checksum = hashlib.sha256(str(data).encode()).hexdigest()[:16]

        self.records[rec.uuid] = rec
        self.by_pipeline.setdefault(pipeline, []).append(rec.uuid)
        return rec

    def save_all(self) -> None:
        """Persist all records to disk."""
        for uuid_key, rec in self.records.items():
            pipeline_dir = self.base_dir / rec.pipeline / rec.stage
            pipeline_dir.mkdir(parents=True, exist_ok=True)

            # Save data
            if isinstance(rec.data, np.ndarray):
                np.save(pipeline_dir / f"{uuid_key}.npy", rec.data)
            elif isinstance(rec.data, dict):
                with open(pipeline_dir / f"{uuid_key}.json", "w") as f:
                    json.dump(rec.data, f, indent=2, default=str)
            else:
                with open(pipeline_dir / f"{uuid_key}.json", "w") as f:
                    json.dump({"value": rec.data}, f)

            # Save provenance
            prov = {
                "uuid": uuid_key,
                "pipeline": rec.pipeline,
                "stage": rec.stage,
                "station": rec.station,
                "datetime": rec.datetime,
                "parent_uuid": rec.parent_uuid,
                "creation_ts": rec.creation_ts,
                "checksum": rec.checksum,
                "shape": rec.shape,
                "dtype": rec.dtype,
                "metadata": rec.metadata,
            }
            with open(pipeline_dir / f"{uuid_key}_prov.json", "w") as f:
                json.dump(prov, f, indent=2, default=str)

    def get_by_stage(self, pipeline: str, stage: str) -> list[ArtifactRecord]:
        return [self.records[uid] for uid in self.by_pipeline.get(pipeline, [])
                if self.records[uid].stage == stage]

    def get_latest(self, pipeline: str, stage: str) -> ArtifactRecord | None:
        items = self.get_by_stage(pipeline, stage)
        if items:
            return max(items, key=lambda r: r.creation_ts)
        return None
