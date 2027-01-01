"""
Pipeline Fingerprint V2 — extended fingerprint including env versions.
"""
from __future__ import annotations

import hashlib
import platform
import sys
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from typing import Any


def _git_commit() -> str:
    try:
        import subprocess
        r = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            capture_output=True, text=True, timeout=5,
        )
        return r.stdout.strip() or "unknown"
    except Exception:
        return "unknown"


def _file_hash(path: str) -> str:
    from pathlib import Path
    p = Path(path)
    if not p.exists():
        return ""
    h = hashlib.sha256()
    try:
        h.update(p.read_bytes())
    except OSError:
        pass
    return h.hexdigest()[:16]


@dataclass
class PipelineFingerprintV2:
    git_commit: str = field(default_factory=_git_commit)
    checkpoint_hash: str = ""
    pipeline_uuid: str = ""
    reader_version: str = "LegacyReaderAdapter 1.0"
    pc3_version: str = "GeomagneticSignalProcessor 1.0"
    tensor_version: str = "V2TensorGenerator 1.0"
    fusion_version: str = "FusionEngine 1.0"
    wavelet: str = "cmor1.5-1.0"
    window: int = 86400
    overlap: int = 0
    normalization: str = "minmax"
    processor_chain: str = "Reader->PC3->Pooling->CWT->Normalize->EfficientNet->Fusion"

    # Runtime
    runtime_kernel_version: str = "LAWS Runtime v2.0"
    python_version: str = sys.version.split()[0]
    torch_version: str = ""
    cuda_version: str = ""
    cudnn_version: str = ""

    n_stations: int = 0
    n_predictions: int = 0

    fingerprint: str = ""
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def __post_init__(self):
        try:
            import torch
            self.torch_version = torch.__version__
            self.cuda_version = torch.version.cuda if torch.cuda.is_available() else ""
            self.cudnn_version = str(torch.backends.cudnn.version()) if torch.backends.cudnn.is_available() else ""
        except Exception:
            pass

    def compute(self, **kwargs: Any) -> str:
        h = hashlib.sha256()
        h.update(b"PIMES-PIPELINE-FINGERPRINT-v2.0")

        d = asdict(self)
        d.pop("fingerprint", None)
        d.pop("timestamp", None)

        for k in sorted(d.keys()):
            v = d[k]
            h.update(f"{k}={v}".encode())

        self.fingerprint = h.hexdigest()
        return self.fingerprint

    def to_markdown(self) -> str:
        lines = [
            "# PIPELINE FINGERPRINT V2",
            "",
            f"**Generated:** {self.timestamp}",
            f"**Fingerprint:** `{self.fingerprint}`",
            "",
            "## Components",
            "",
            f"- Reader: `{self.reader_version}`",
            f"- PC3: `{self.pc3_version}`",
            f"- Tensor: `{self.tensor_version}`",
            f"- Fusion: `{self.fusion_version}`",
            f"- Wavelet: `{self.wavelet}`",
            f"- Window: `{self.window}`",
            f"- Overlap: `{self.overlap}`",
            f"- Normalization: `{self.normalization}`",
            "",
            "## Runtime",
            "",
            f"- RuntimeKernel: `{self.runtime_kernel_version}`",
            f"- Python: `{self.python_version}`",
            f"- Torch: `{self.torch_version}`",
            f"- CUDA: `{self.cuda_version}`",
            f"- cuDNN: `{self.cudnn_version}`",
            "",
            "## Provenance",
            "",
            f"- Git Commit: `{self.git_commit}`",
            f"- Checkpoint: `{self.checkpoint_hash}`",
            f"- Pipeline UUID: `{self.pipeline_uuid}`",
            f"- Stations: {self.n_stations}",
            f"- Predictions: {self.n_predictions}",
            "",
        ]
        return "\n".join(lines)
