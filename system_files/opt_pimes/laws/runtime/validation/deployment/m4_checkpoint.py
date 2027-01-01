"""
Milestone 4 — Checkpoint Audit on Ubuntu.
"""
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any


def _file_hash(path: Path) -> str:
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()


def audit(checkpoint_dir: str = "/opt/pimes/laws/checkpoints") -> dict:
    cp_dir = Path(checkpoint_dir)
    if not cp_dir.exists():
        return {"verdict": "FAIL", "error": f"checkpoint dir not found: {checkpoint_dir}"}

    entries = []
    for f in sorted(cp_dir.glob("*.pth")):
        stat = f.stat()
        info = {
            "name": f.name,
            "size_mb": round(stat.st_size / 1024 / 1024, 2),
            "sha256": _file_hash(f),
            "last_modified": stat.st_mtime,
        }
        # Try to extract model metadata
        try:
            import torch
            state = torch.load(f, map_location="cpu", weights_only=True)
            if isinstance(state, dict):
                info["contains_state_dict"] = "model_state_dict" in state
                info["contains_hyperparams"] = "hyperparameters" in state
                if "hyperparameters" in state:
                    hp = state["hyperparameters"]
                    if isinstance(hp, dict):
                        info["arch"] = hp.get("arch", hp.get("model_name", "unknown"))
        except Exception:
            pass
        entries.append(info)

    return {
        "checkpoint_dir": checkpoint_dir,
        "total": len(entries),
        "entries": entries,
        "verdict": "PASS" if entries else "FAIL",
    }


def generate_report(info: dict) -> str:
    lines = [
        "# CHECKPOINT AUDIT",
        "",
        f"**Directory:** {info.get('checkpoint_dir', '?')}",
        f"**Verdict:** {info.get('verdict', '?')}",
        f"**Checkpoints found:** {info.get('total', 0)}",
        "",
        "| Name | Size (MB) | SHA256 | Arch | State Dict |",
        "|------|-----------|--------|------|------------|",
    ]
    for e in info.get("entries", []):
        arch = e.get("arch", "?")
        has_sd = "YES" if e.get("contains_state_dict") else "?"
        lines.append(f"| {e['name']} | {e['size_mb']} | `{e['sha256'][:16]}` | {arch} | {has_sd} |")
    lines.append("")
    return "\n".join(lines)
