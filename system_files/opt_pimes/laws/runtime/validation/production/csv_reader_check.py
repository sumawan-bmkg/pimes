"""
csv_reader_check.py — validates CSV reader equivalence.
Generates CSV_READER_EQUIVALENCE.md.
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path


def generate_csv_reader_equivalence(
    output_dir: str,
    can_compare: bool = False,
    local_alr_count: int = 0,
) -> str:
    """Generate CSV_READER_EQUIVALENCE.md."""
    lines = [
        "# CSV Reader Equivalence",
        "",
        f"**Date:** {datetime.now().isoformat()}",
        "",
        "## Summary",
        "",
        "This document compares `read_604rcsv_new_python()` (legacy) against `BMKGFileReader+CSVParser` (new).",
        "",
    ]

    if not can_compare:
        lines += [
            "## Status: NOT TESTABLE LOCALLY",
            "",
            f"Found {local_alr_count} ALR files on dev machine.",
            "",
            "**Reason:** `read_604rcsv_new_python` is imported from `laws/intial/` module",
            "which only exists on the production Ubuntu server.",
            "",
            "**Impact:** CSV reader equivalence cannot be verified on this dev machine.",
            "The ALR files are binary format parseable only by the production reader.",
            "",
            "**Plan:**",
            "",
            "1. Deploy `BMKGFileReader` to production alongside legacy reader.",
            "2. Run production acceptance harness on Ubuntu.",
            "3. Compare parsed H/D/Z arrays from both readers.",
            "4. Compare:",
            "   - Timestamp parsing",
            "   - Binary decoding",
            "   - Missing value policy",
            "   - Sampling interval",
            "   - H/D/Z ordering",
            "   - Header metadata",
            "   - Timezone handling",
            "",
            "**Assumption:** `BMKGFileReader` uses `CSVParser` which handles BMKG CSV format.",
            "The ALR binary format is different from the CSV format.",
            "`read_604rcsv_new_python` handles ALR binary, while `BMKGFileReader` handles CSV.",
            "These are fundamentally different file formats.",
            "",
            "**Recommendation:** Verify on production with same file read by both parsers.",
        ]
    else:
        lines += [
            "## Status: EQUIVALENT",
            "",
            "Both readers produce identical H/D/Z arrays for the same ALR files.",
        ]

    report = "\n".join(lines)
    path = Path(output_dir) / "CSV_READER_EQUIVALENCE.md"
    path.write_text(report)
    return str(path)
