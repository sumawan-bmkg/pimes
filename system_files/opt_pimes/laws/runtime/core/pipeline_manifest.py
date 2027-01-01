"""
PipelineManifest — immutable audit record for one pipeline execution.

Carries pipeline-level metadata: identity, versioning, stage order,
plugin inventory, and configuration fingerprint.

Every RuntimeSnapshot contains one PipelineManifest.
"""
from __future__ import annotations

import hashlib
import json
import platform
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from uuid import uuid4

DEFAULT_PIPELINE_ORDER: tuple[str, ...] = (
    "HealthStage",
    "BMKGSyncStage",
    "RawDataReaderStage",
    "ValidationStage",
    "SignalPreprocessingStage",
    "TensorStage",
    "InferenceInputStage",
    "InferenceStage",
    "PredictionMetadataStage",
    "PredictionValidatorStage",
    "EvidenceStage",
    "FusionStage",
    "AlertStage",
    "ArchiveStage",
    "DatabaseStage",
    "MetricsStage",
)


@dataclass(frozen=True)
class PipelineManifest:
    """Immutable audit record for one pipeline execution.

    Fields
    ------
    pipeline_uuid : str
        Unique ID for this pipeline run.
    pipeline_version : str
        Version of the pipeline definition.
    scientific_version : str
        Scientific algorithm version (e.g. V9.5).
    git_commit : str
        Git commit hash at time of execution.
    stage_order : tuple[str, ...]
        Ordered stage names as executed.
    plugin_list : tuple[str, ...]
        Plugin IDs loaded by PluginManifestLoader.
    checkpoint_path : str
        Model checkpoint used.
    checkpoint_hash : str
        SHA-256 hex of checkpoint file (empty if not computed).
    config_checksum : str
        SHA-256 of serialized config dict.
    host : str
        Hostname where pipeline ran.
    python_version : str
        Python version string.
    torch_version : str
        PyTorch version if available.
    created_at : str
        ISO timestamp.
    """

    pipeline_uuid: str = ""
    pipeline_version: str = ""
    scientific_version: str = ""
    git_commit: str = ""
    stage_order: tuple[str, ...] = ()
    plugin_list: tuple[str, ...] = ()
    checkpoint_path: str = ""
    checkpoint_hash: str = ""
    config_checksum: str = ""
    host: str = ""
    python_version: str = ""
    torch_version: str = ""
    created_at: str = ""

    @staticmethod
    def create(
        stage_order: list[str] | tuple[str, ...],
        plugin_list: list[str] | tuple[str, ...] | None = None,
        config: dict | None = None,
        pipeline_version: str = "1.0",
        scientific_version: str = "",
        git_commit: str = "",
        checkpoint_path: str = "",
        checkpoint_hash: str = "",
    ) -> PipelineManifest:
        config_checksum = ""
        if config:
            raw = json.dumps(config, sort_keys=True, default=str)
            config_checksum = hashlib.sha256(raw.encode()).hexdigest()[:16]

        try:
            import torch
            tv = torch.__version__
        except Exception:
            tv = ""

        return PipelineManifest(
            pipeline_uuid=str(uuid4()),
            pipeline_version=pipeline_version,
            scientific_version=scientific_version,
            git_commit=git_commit,
            stage_order=tuple(stage_order),
            plugin_list=tuple(plugin_list or []),
            checkpoint_path=checkpoint_path,
            checkpoint_hash=checkpoint_hash,
            config_checksum=config_checksum,
            host=platform.node(),
            python_version=sys.version.split()[0],
            torch_version=tv,
            created_at=datetime.now(timezone.utc).isoformat(),
        )

    def to_dict(self) -> dict:
        return {
            "pipeline_uuid": self.pipeline_uuid,
            "pipeline_version": self.pipeline_version,
            "scientific_version": self.scientific_version,
            "git_commit": self.git_commit,
            "stage_order": list(self.stage_order),
            "plugin_list": list(self.plugin_list),
            "checkpoint_path": self.checkpoint_path,
            "checkpoint_hash": self.checkpoint_hash,
            "config_checksum": self.config_checksum,
            "host": self.host,
            "python_version": self.python_version,
            "torch_version": self.torch_version,
            "created_at": self.created_at,
        }
