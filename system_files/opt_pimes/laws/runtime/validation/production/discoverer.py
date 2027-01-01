"""
ALR file discoverer — finds BMKG ALR files from configurable search paths.
"""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
from typing import Optional


def discover_alr_files(
    search_dirs: list[str] | None = None,
    max_files: int = 1000,
) -> list[dict]:
    """Discover ALR files recursively from search directories.

    Args:
        search_dirs: List of absolute directory paths. Falls back to defaults if None.
        max_files: Maximum files to return.

    Returns:
        List of dicts: {station, date_str, file_path, size, checksum, st_mtime}
    """
    if search_dirs is None:
        # Configurable defaults — overridden by runtime.yaml
        search_dirs = [
            "/opt/pimes/laws/baseline_v1/regression_runtime",
            "/opt/pimes/laws/preprocessing_bundle",
            "/opt/pimes/laws/preprocessing_bundle/validation_raw",
            "/opt/pimes/data",
            "/opt/pimes/raw",
            "/mnt/bmkg",
        ]

    entries: list[dict] = []
    seen_paths: set[str] = set()

    for search_dir in search_dirs:
        sdp = Path(search_dir)
        if not sdp.is_dir():
            continue

        for fpath in sdp.rglob("*"):
            if not fpath.is_file():
                continue
            if not _is_alr_filename(fpath.name):
                continue
            if str(fpath.resolve()) in seen_paths:
                continue
            seen_paths.add(str(fpath.resolve()))

            station_code, date_str = _parse_alr_filename(fpath.name)
            if station_code is None:
                continue

            entry = {
                "station": station_code,
                "date": date_str,
                "file_path": str(fpath.resolve()),
                "size": fpath.stat().st_size,
                "checksum": _fast_checksum(fpath),
                "st_mtime": fpath.stat().st_mtime,
            }
            entries.append(entry)

            if len(entries) >= max_files:
                break
        if len(entries) >= max_files:
            break

    return entries


def _is_alr_filename(name: str) -> bool:
    """Check if filename matches BMKG ALR pattern: S<YY><MM><DD>.<STN>"""
    if not name.startswith("S"):
        return False
    if len(name) < 8:
        return False
    # Check date part is digits
    date_part = name[1:7]
    if not date_part.isdigit():
        return False
    return True


def _parse_alr_filename(name: str) -> tuple[Optional[str], Optional[str]]:
    """Extract station code and date string from ALR filename.

    Returns: (station_code, date_str) or (None, None)
    """
    try:
        # S250101.ALR → station=ALR, date=2025-01-01
        prefix = name[1:7]  # 250101
        year = int(prefix[:2]) + 2000
        month = int(prefix[2:4])
        day = int(prefix[4:6])
        if not (1 <= month <= 12 and 1 <= day <= 31):
            return None, None
        # Station: after last dot or remaining part
        if "." in name:
            station = name.rsplit(".", 1)[-1].strip()
        else:
            station = name[7:].strip()
        if not station:
            return None, None
        date_str = f"{year:04d}-{month:02d}-{day:02d}"
        return station.upper(), date_str
    except (ValueError, IndexError):
        return None, None


def _fast_checksum(path: Path) -> str:
    """SHA256 first+last 4096 bytes for fast dedup check."""
    size = path.stat().st_size
    if size == 0:
        return hashlib.sha256(b"").hexdigest()[:16]
    with open(path, "rb") as f:
        head = f.read(4096)
        if size > 8192:
            f.seek(-4096, os.SEEK_END)
            tail = f.read(4096)
        else:
            tail = head
    return hashlib.sha256(head + tail).hexdigest()[:16]


def generate_dataset_inventory(
    entries: list[dict],
    output_path: str = "",
) -> str:
    """Generate DATASET_INVENTORY.csv from discovered entries."""
    lines = ["station,date,file,size,checksum,format"]
    for e in entries:
        lines.append(
            f"{e['station']},{e['date']},{e['file_path']},{e['size']},"
            f"{e['checksum']},ALR"
        )
    csv_text = "\n".join(lines) + "\n"

    if output_path:
        p = Path(output_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(csv_text)

    return csv_text
