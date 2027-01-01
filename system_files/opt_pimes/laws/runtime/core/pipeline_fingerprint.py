"""
PipelineFingerprint — deterministic SHA256 of pipeline configuration.

Captures every parameter that affects scientific output:
  reader version, PC3 params, CWT params, checkpoint, fusion strategy, etc.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _file_hash(path: Path) -> str:
    """SHA256 of a file's contents."""
    h = hashlib.sha256()
    if path.exists():
        h.update(path.read_bytes())
    return h.hexdigest()[:16]


@dataclass
class PipelineFingerprint:
    """Deterministic fingerprint of the scientific pipeline.

    Every field that affects scientific output MUST be included here.
    """

    reader_version: str = "1.0"  # LegacyReaderAdapter
    pc3_version: str = "1.0"     # GeomagneticSignalProcessor
    tensor_version: str = "1.0"  # V2TensorGenerator
    fusion_version: str = "1.0"  # FusionEngine
    checkpoint_hash: str = ""    # SHA256 of model checkpoint
    git_commit: str = ""

    # Pipeline parameters
    sampling_rate_hz: float = 1.0
    pool_size: int = 60
    wavelet: str = "cmor1.5-1.0"
    cwt_scales: int = 128
    cwt_output_width: int = 1440
    normalization: str = "minmax"
    tensor_shape: str = "(3, 128, 1440)"

    # Station config
    station_count: int = 0
    station_codes: str = ""

    # Additional chain info
    processor_chain: str = "LegacyReaderAdapter→GeomagneticSignalProcessor→V2TensorGenerator→PimesNet→FusionEngine"

    # Final hash
    fingerprint: str = ""
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def compute(self, **kwargs: Any) -> str:
        """Compute deterministic SHA256 fingerprint."""
        h = hashlib.sha256()
        h.update(b"PIMES-PIPELINE-FINGERPRINT-v1.0")

        d = asdict(self)
        d.pop("fingerprint", None)
        d.pop("timestamp", None)

        for k in sorted(d.keys()):
            v = d[k]
            if isinstance(v, float):
                h.update(f"{k}={v:.10e}".encode())
            else:
                h.update(f"{k}={v}".encode())

        self.fingerprint = h.hexdigest()
        return self.fingerprint

    def to_markdown(self) -> str:
        lines = [
            "# PIPELINE FINGERPRINT",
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
            f"- Checkpoint: `{self.checkpoint_hash}`",
            f"- Git: `{self.git_commit}`",
            "",
            "## Parameters",
            "",
            f"- Sampling Rate: `{self.sampling_rate_hz} Hz`",
            f"- Pool Size: `{self.pool_size}`",
            f"- Wavelet: `{self.wavelet}`",
            f"- CWT Scales: `{self.cwt_scales}`",
            f"- CWT Width: `{self.cwt_output_width}`",
            f"- Normalization: `{self.normalization}`",
            f"- Tensor Shape: `{self.tensor_shape}`",
            "",
            "## Processor Chain",
            "",
            f"```",
            self.processor_chain,
            f"```",
            "",
            f"## Stations: {self.station_count}",
            "",
            f"`{self.station_codes}`",
            "",
        ]
        return "\n".join(lines)
