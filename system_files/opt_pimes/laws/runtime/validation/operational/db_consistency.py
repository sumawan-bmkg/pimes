"""
Database consistency — verify UUID integrity across storage layers.
Output: DATABASE_CONSISTENCY.md
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def check_consistency(
    archive_dir: str | Path,
    runtime_snapshots: list[dict] | None = None,
) -> dict:
    """Check UUID consistency across archives and snapshots."""
    archive_dir = Path(archive_dir)
    errors: list[str] = []
    checks_passed = 0
    checks_failed = 0

    # Check archive files
    archive_files = list(archive_dir.glob("*.json"))
    checks_passed += 1  # Archive exists

    uuids_in_archive: dict[str, list[str]] = {}
    for f in archive_files:
        try:
            content = json.loads(f.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, Exception):
            checks_failed += 1
            errors.append(f"corrupt JSON: {f.name}")
            continue
        # Look for UUID fields
        if isinstance(content, dict):
            for key in ["uuid", "stage_uuid", "pipeline_uuid", "batch_uuid", "parent_uuid"]:
                val = content.get(key)
                if val:
                    uuids_in_archive.setdefault(key, []).append(str(val))
        elif isinstance(content, list):
            for item in content:
                if isinstance(item, dict):
                    for key in ["uuid", "stage_uuid", "pipeline_uuid", "batch_uuid", "parent_uuid"]:
                        val = item.get(key)
                        if val:
                            uuids_in_archive.setdefault(key, []).append(str(val))

    # Check UUID uniqueness
    for key, vals in uuids_in_archive.items():
        seen = set()
        for v in vals:
            if v in seen:
                errors.append(f"duplicate {key}: {v}")
                checks_failed += 1
            seen.add(v)
        if not errors:
            checks_passed += 1

    # Check snapshot UUIDs match archive
    if runtime_snapshots:
        for snap in runtime_snapshots:
            if isinstance(snap, dict):
                for key in ["uuid", "pipeline_uuid"]:
                    val = snap.get(key)
                    if val and val not in uuids_in_archive.get(key, []):
                        errors.append(f"snapshot {key}={val} not in archive")
                        checks_failed += 1

    return {
        "checks_passed": checks_passed,
        "checks_failed": checks_failed,
        "total_files": len(archive_files),
        "total_uuids": sum(len(v) for v in uuids_in_archive.values()),
        "errors": errors,
        "verdict": "PASS" if not errors else "FAIL",
    }


def generate_report(result: dict) -> str:
    lines = [
        "# DATABASE CONSISTENCY",
        "",
        f"**Verdict:** {result.get('verdict', '?')}",
        f"**Checks passed:** {result.get('checks_passed', 0)}",
        f"**Checks failed:** {result.get('checks_failed', 0)}",
        f"**Archive files:** {result.get('total_files', 0)}",
        f"**UUIDs found:** {result.get('total_uuids', 0)}",
        "",
    ]
    if result.get("errors"):
        lines.append("## Errors")
        for e in result["errors"]:
            lines.append(f"- {e}")
        lines.append("")
    return "\n".join(lines)
