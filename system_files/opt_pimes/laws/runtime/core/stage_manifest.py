"""
StageManifest — immutable audit record for every pipeline stage.

Each stage generates one manifest after execution.
Collected into RuntimeSnapshot for full pipeline auditability.
"""
from __future__ import annotations

import platform
import sys
from dataclasses import dataclass, field
from datetime import datetime
from uuid import uuid4


@dataclass(frozen=True)
class StageManifest:
    """Immutable audit record for one stage execution.

    Enables full reproducibility: given the manifests, one can
    reconstruct exactly how every prediction was made.

    Fields
    ------
    stage_uuid : str
        Unique ID for this execution instance.
    stage_name : str
        Human-readable name (Inference, Fusion, etc.)
    stage_version : str
        Code version of the stage implementation.
    scientific_version : str
        Version of the scientific algorithm this stage wraps.
    algorithm_version : str
        Version of the ML/DL algorithm (model version).
    git_commit : str
        Git commit hash at time of execution.
    host : str
        Hostname where stage executed.
    python_version : str
        Python version.
    torch_version : str
        PyTorch version if available.
    device : str
        Compute device (cpu / cuda:0 / mps).
    start_time : str
        ISO timestamp of stage start.
    finish_time : str
        ISO timestamp of stage finish.
    duration_seconds : float
        Wall-clock execution time.
    cpu_time_seconds : float
        CPU time consumed (0.0 if not measured).
    memory_mb : float
        Peak memory usage (0.0 if not measured).
    input_checksum : str
        Checksum of stage input data.
    output_checksum : str
        Checksum of stage output data.
    input_schema : str
        Schema/version of input type (e.g. TensorData@1.0).
    output_schema : str
        Schema/version of output type (e.g. PredictionResult@1.0).
    processor_chain : list[str]
        Ordered list of processors/components called within this stage.
    exception_count : int
        Number of exceptions caught during execution.
    warning_count : int
        Number of warnings emitted.
    records_processed : int
        Number of records (stations) processed.
    records_failed : int
        Number of records that failed.
    input_provenance_uuid : str
        Provenance UUID of the input artifact.
    output_provenance_uuid : str
        Provenance UUID of the output artifact.
    """

    stage_uuid: str = ""
    stage_name: str = ""
    stage_version: str = ""
    scientific_version: str = ""
    algorithm_version: str = ""
    git_commit: str = ""
    host: str = ""
    python_version: str = ""
    torch_version: str = ""
    device: str = ""
    start_time: str = ""
    finish_time: str = ""
    duration_seconds: float = 0.0
    cpu_time_seconds: float = 0.0
    memory_mb: float = 0.0
    input_checksum: str = ""
    output_checksum: str = ""
    input_schema: str = ""
    output_schema: str = ""
    processor_chain: tuple[str, ...] = ()
    exception_count: int = 0
    warning_count: int = 0
    records_processed: int = 0
    records_failed: int = 0
    input_provenance_uuid: str = ""
    output_provenance_uuid: str = ""

    @staticmethod
    def create(
        stage_name: str,
        stage_version: str = "",
        duration_seconds: float = 0.0,
        record_count: int = 0,
        fail_count: int = 0,
        processor_chain: list[str] | None = None,
        device: str = "cpu",
    ) -> StageManifest:
        try:
            import torch
            tv = torch.__version__
        except Exception:
            tv = ""
        return StageManifest(
            stage_uuid=str(uuid4()),
            stage_name=stage_name,
            stage_version=stage_version,
            host=platform.node(),
            python_version=sys.version.split()[0],
            torch_version=tv,
            device=device,
            duration_seconds=duration_seconds,
            records_processed=record_count,
            records_failed=fail_count,
            processor_chain=tuple(processor_chain or []),
            start_time="",
            finish_time="",
        )

    def to_dict(self) -> dict:
        return {
            "stage_uuid": self.stage_uuid,
            "stage_name": self.stage_name,
            "stage_version": self.stage_version,
            "scientific_version": self.scientific_version,
            "algorithm_version": self.algorithm_version,
            "git_commit": self.git_commit,
            "host": self.host,
            "python_version": self.python_version,
            "torch_version": self.torch_version,
            "device": self.device,
            "start_time": self.start_time,
            "finish_time": self.finish_time,
            "duration_seconds": self.duration_seconds,
            "cpu_time_seconds": self.cpu_time_seconds,
            "memory_mb": self.memory_mb,
            "input_checksum": self.input_checksum,
            "output_checksum": self.output_checksum,
            "input_schema": self.input_schema,
            "output_schema": self.output_schema,
            "processor_chain": list(self.processor_chain),
            "exception_count": self.exception_count,
            "warning_count": self.warning_count,
            "records_processed": self.records_processed,
            "records_failed": self.records_failed,
            "input_provenance_uuid": self.input_provenance_uuid,
            "output_provenance_uuid": self.output_provenance_uuid,
        }
