"""
Milestone 3 — Repository Deployment Audit.

Verifies all required files exist at target paths on Ubuntu.
"""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
from typing import Any

REQUIRED_TREES: dict[str, list[str]] = {
    "runtime": [
        "core/", "stages/", "validation/", "service_config.py",
        "core/runtime_kernel.py", "core/runtime_context.py",
        "core/pipeline_runner.py", "core/base_stage.py", "core/station_data.py",
        "core/stage_result.py", "core/stage_status.py", "core/stage_output.py",
        "core/validators.py", "core/fusion_engine.py", "core/evidence.py",
        "core/legacy_reader_adapter.py", "core/inference_input_builder.py",
        "core/runtime_snapshot.py", "core/provenance.py",
        "core/runtime_state.py", "core/runtime_predictor.py",
        "core/artifact_registry.py",
        "core/scientific_hash.py", "core/scientific_score.py",
        "core/pipeline_fingerprint.py", "core/stage_replay.py",
        "core/stage_certificate.py",
        "stages/__init__.py",
    ],
    "checkpoints": [],
    "preprocessing": [],
    "validation": [],
    "config": ["runtime.yaml", "service_config.py"],
}


def audit(root: str = "/opt/pimes/laws/runtime") -> dict:
    entries: list[dict] = []
    missing: list[str] = []
    ok = 0
    total = 0

    for category, paths in REQUIRED_TREES.items():
        for rel in paths:
            total += 1
            full = Path(root) / rel
            if full.exists():
                entries.append({"path": rel, "category": category, "status": "OK"})
                ok += 1
            else:
                entries.append({"path": rel, "category": category, "status": "MISSING"})
                missing.append(rel)

    return {
        "root": root,
        "total": total,
        "found": ok,
        "missing": missing,
        "entries": entries,
        "verdict": "PASS" if not missing else "FAIL",
        "completeness": round(ok / total * 100, 2) if total else 0,
    }


def generate_report(info: dict) -> str:
    lines = [
        "# REPOSITORY AUDIT",
        "",
        f"**Root:** {info.get('root', '?')}",
        f"**Verdict:** {info.get('verdict', '?')}",
        f"**Completeness:** {info.get('completeness', 0)}% ({info.get('found', 0)}/{info.get('total', 0)})",
        "",
        "| Path | Status |",
        "|------|--------|",
    ]
    for e in info.get("entries", []):
        lines.append(f"| {e['path']} | {e['status']} |")
    lines.append("")
    return "\n".join(lines)
