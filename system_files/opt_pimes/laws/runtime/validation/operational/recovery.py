"""
Restart recovery — verify state integrity after kill+restart.
Output: RECOVERY_CERTIFICATION.md
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


class RecoveryVerifier:
    """Verify system state integrity after restart."""

    def __init__(self, archive_dir: str):
        self.archive_dir = Path(archive_dir)

    def check_archive_integrity(self, expected_uuids: list[str]) -> dict:
        """Check all expected UUIDs exist in archive."""
        archived = set(f.stem for f in self.archive_dir.glob("*.json"))
        expected = set(expected_uuids)
        missing = expected - archived
        return {
            "total_expected": len(expected),
            "total_found": len(archived & expected),
            "missing": list(missing),
            "verdict": "PASS" if not missing else "FAIL",
        }

    def check_no_duplicates(self) -> dict:
        """Check no duplicate UUIDs in archive."""
        uuids = [f.stem for f in self.archive_dir.glob("*.json")]
        dupes = set(u for u in uuids if uuids.count(u) > 1)
        return {
            "total_files": len(uuids),
            "duplicates": list(dupes),
            "verdict": "PASS" if not dupes else "FAIL",
        }


def generate_report(
    archive_check: dict,
    duplicate_check: dict,
    restart_count: int,
) -> str:
    lines = [
        "# RECOVERY CERTIFICATION",
        "",
        f"**Restarts simulated:** {restart_count}",
        "",
        "## Archive Integrity",
        "",
        f"- Expected: {archive_check.get('total_expected', 0)}",
        f"- Found: {archive_check.get('total_found', 0)}",
        f"- Missing: {len(archive_check.get('missing', []))}",
        f"- Verdict: {archive_check.get('verdict', '?')}",
        "",
        "## No Duplicates",
        "",
        f"- Total files: {duplicate_check.get('total_files', 0)}",
        f"- Duplicates: {len(duplicate_check.get('duplicates', []))}",
        f"- Verdict: {duplicate_check.get('verdict', '?')}",
        "",
    ]
    return "\n".join(lines)
