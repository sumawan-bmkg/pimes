"""
Production Dataset Builder — discovers BMKG files, enriches with event metadata.

Output: production_dataset_manifest.csv
"""
from __future__ import annotations

import csv
import hashlib
import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

from validation.production.discoverer import discover_alr_files


# Static event metadata for known earthquakes/storms
# Key: (station_code, YYYYMMDD)
KNOWN_EVENTS: dict[str, dict] = {
    # 2026-06-11 — background noise day (normal)
}

# Static Kp/Dst/F10.7 data for known dates
KNOWN_KP: dict[str, dict[str, float]] = {}
KNOWN_DST: dict[str, float] = {}
KNOWN_F107: dict[str, float] = {}


def _checksum(path: Path) -> str:
    h = hashlib.sha256()
    try:
        h.update(path.read_bytes()[:65536])  # first 64KB
    except OSError:
        pass
    return h.hexdigest()[:16]


def _classify(station: str, date_str: str) -> str:
    key = (station, date_str)
    # Check known events first
    if key in KNOWN_EVENTS:
        return KNOWN_EVENTS[key].get("event_type", "unknown")
    # Check if it's a known earthquake precursor/event
    return "normal"


def _get_kp(station: str, date_str: str) -> float:
    return KNOWN_EVENTS.get((station, date_str), {}).get("kp", 0.0)


def _get_dst(station: str, date_str: str) -> float:
    return KNOWN_EVENTS.get((station, date_str), {}).get("dst", 0.0)


def _get_f107(station: str, date_str: str) -> float:
    return KNOWN_EVENTS.get((station, date_str), {}).get("f107", 0.0)


def _get_earthquake_id(station: str, date_str: str) -> str:
    return KNOWN_EVENTS.get((station, date_str), {}).get("earthquake_id", "")


def _parse_alr_from_path(fpath: str) -> tuple[str, str]:
    """Parse station/date from ALR file path. Falls back to discoverer naming."""
    from .discoverer import _parse_alr_filename
    name = Path(fpath).name
    station, date_str = _parse_alr_filename(name) or (None, None)
    return station, date_str


def build_production_dataset(
    output_path: str | Path | None = None,
    max_files: int = 200,
    search_dirs: list[str] | None = None,
) -> list[dict[str, Any]]:
    """Build production dataset manifest.

    Args:
        output_path: Path for manifest CSV. None = skip file output.
        max_files: Maximum files to discover.
        search_dirs: Override search directories.

    Returns:
        List of manifest entries.
    """
    entries = discover_alr_files(search_dirs=search_dirs, max_files=max_files)
    manifest: list[dict[str, Any]] = []
    ds_uuid = str(uuid.uuid4())

    for entry in entries:
        station = entry["station"]
        date_str = entry["date"]
        fpath = Path(entry["file_path"])
        event_type = _classify(station, date_str)

        manifest.append({
            "station": station,
            "date": date_str,
            "event_type": event_type,
            "earthquake_id": _get_earthquake_id(station, date_str),
            "kp": _get_kp(station, date_str),
            "dst": _get_dst(station, date_str),
            "f107": _get_f107(station, date_str),
            "sampling_rate": 1.0,
            "file_path": str(fpath.resolve()),
            "checksum": entry.get("checksum", _checksum(fpath)),
            "dataset_uuid": ds_uuid,
        })

    # Sort deterministically
    manifest.sort(key=lambda x: (x["station"], x["date"]))

    if output_path:
        output = Path(output_path)
        output.parent.mkdir(parents=True, exist_ok=True)
        with open(output, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=manifest[0].keys())
            w.writeheader()
            w.writerows(manifest)

    return manifest


def print_dataset_summary(manifest: list[dict]) -> None:
    """Pretty-print dataset summary."""
    stations = set(e["station"] for e in manifest)
    dates = set(e["date"] for e in manifest)
    events = set(e["event_type"] for e in manifest)
    by_event: dict[str, int] = {}
    for e in manifest:
        by_event[e["event_type"]] = by_event.get(e["event_type"], 0) + 1

    print(f"Dataset: {len(manifest)} files, {len(stations)} stations, {len(dates)} dates")
    print(f"Events: {dict(by_event)}")
