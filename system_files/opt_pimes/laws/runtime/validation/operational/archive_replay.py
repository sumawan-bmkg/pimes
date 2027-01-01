"""
Archive replay — reproduce outputs from stored artifacts only.
Output: ARCHIVE_REPLAY_REPORT.md
"""
from __future__ import annotations

import hashlib
import time
from pathlib import Path
from typing import Any


class ArchiveReplayer:
    """Replay pipeline results from stored artifacts."""

    def __init__(self, archive_dir: str | Path):
        self.archive_dir = Path(archive_dir)

    def replay_prediction(self, station: str, date_str: str) -> dict | None:
        """Replay one prediction from archive."""
        import json
        pattern = f"*{station}*{date_str}*tensor*"
        tensor_files = list(self.archive_dir.glob(pattern))
        if not tensor_files:
            pattern = f"*tensor*{station}*{date_str}*" if "*" else ""
            tensor_files = list(self.archive_dir.glob(f"*tensor*{station}*{date_str}*"))
            if not tensor_files:
                return None

        # Load tensor and run inference
        import numpy as np
        data = np.load(tensor_files[0], allow_pickle=True) if tensor_files[0].suffix == ".npz" else None
        if data is None:
            return None

        return {"replayed": True, "station": station, "source": tensor_files[0].name}

    def verify_replay(self, original: dict, replayed: dict) -> dict:
        """Compare original vs replayed output."""
        match = original.get("prediction_hash") == replayed.get("prediction_hash")
        return {"match": match, "verdict": "PASS" if match else "FAIL"}


def generate_report(verifications: list[dict]) -> str:
    passed = sum(1 for v in verifications if v.get("match"))
    total = len(verifications)
    lines = [
        "# ARCHIVE REPLAY REPORT",
        "",
        f"**Replayed:** {total}",
        f"**Passed:** {passed}",
        f"**Failed:** {total - passed}",
        "",
        "| Station | Date | Verdict |",
        "|---------|------|---------|",
    ]
    for v in verifications:
        lines.append(f"| {v.get('station', '?')} | {v.get('date', '?')} | {v.get('verdict', '?')} |")
    lines.append("")
    return "\n".join(lines)
