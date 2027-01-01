"""
Milestone 5 — BMKG Dataset Audit on Ubuntu.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any


def audit(data_root: str = "/opt/pimes/data") -> dict:
    dp = Path(data_root)
    if not dp.exists():
        return {"verdict": "FAIL", "error": f"data root not found: {data_root}"}

    stations: dict[str, list] = {}
    total_files = 0
    total_size = 0
    corrupted = []
    missing_stations = []

    # Walk all subdirectories looking for ALR files
    for fpath in sorted(dp.rglob("*")):
        if not fpath.is_file():
            continue
        name = fpath.name
        if not name.startswith("S") or len(name) < 8:
            continue
        # Try to parse station code
        try:
            station = name.split(".")[-1] if "." in name else name[7:]
        except Exception:
            station = "unknown"

        if station not in stations:
            stations[station] = []
        stations[station].append({
            "name": name,
            "path": str(fpath),
            "size": fpath.stat().st_size,
        })
        total_files += 1
        total_size += fpath.stat().st_size

    # Check for corruption (min file size check)
    min_size = 1024 * 100  # 100KB minimum for valid ALR
    for station, files in stations.items():
        for f in files:
            if f["size"] < min_size:
                corrupted.append(f"{f['name']} ({f['size']} bytes)")

    return {
        "data_root": data_root,
        "total_stations": len(stations),
        "total_files": total_files,
        "total_size_mb": round(total_size / 1024 / 1024, 2),
        "stations": {k: len(v) for k, v in stations.items()},
        "corrupted": corrupted,
        "verdict": "PASS" if not corrupted else "FAIL",
    }


def generate_report(info: dict) -> str:
    lines = [
        "# DATASET AUDIT",
        "",
        f"**Root:** {info.get('data_root', '?')}",
        f"**Verdict:** {info.get('verdict', '?')}",
        f"**Stations:** {info.get('total_stations', 0)}",
        f"**Files:** {info.get('total_files', 0)}",
        f"**Total Size:** {info.get('total_size_mb', 0)} MB",
        "",
        "## Per-Station Files",
        "",
        "| Station | Count |",
        "|---------|-------|",
    ]
    for st, count in sorted(info.get("stations", {}).items()):
        lines.append(f"| {st} | {count} |")

    if info.get("corrupted"):
        lines.extend(["", "## Corrupted Files", ""])
        for c in info["corrupted"]:
            lines.append(f"- {c}")
    lines.append("")
    return "\n".join(lines)
