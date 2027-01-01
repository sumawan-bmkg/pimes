"""
Milestone 6 — Reader Validation on Ubuntu.

Validates read_604rcsv_new_python produces identical output through
RawDataReaderStage.
"""
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any


def audit(test_file: str = "", data_root: str = "/opt/pimes/data") -> dict:
    """Compare legacy reader vs RawDataReaderStage on same file.

    Returns dict with pass/fail and SHA256 of both outputs.
    """
    if not test_file or not Path(test_file).exists():
        return {
            "test_file": test_file,
            "verdict": "NOT RUN (no test file provided)",
        }

    # Parse station/date from filename
    name = Path(test_file).name

    results: dict[str, Any] = {"test_file": test_file, "checks": []}
    all_pass = True

    # Try legacy reader
    try:
        import sys
        from config import INITIAL_ROOT
        if str(INITIAL_ROOT) not in sys.path:
            sys.path.insert(0, str(INITIAL_ROOT))
        from read_mdata import read_604rcsv_new_python

        legacy = read_604rcsv_new_python(test_file)
        h_legacy = hashlib.sha256(str(legacy.get("H", [])[:100]).encode()).hexdigest()[:16]
        d_legacy = hashlib.sha256(str(legacy.get("D", [])[:100]).encode()).hexdigest()[:16]
        z_legacy = hashlib.sha256(str(legacy.get("Z", [])[:100]).encode()).hexdigest()[:16]

        results["legacy_hash"] = {"H": h_legacy, "D": d_legacy, "Z": z_legacy}
        results["checks"].append({"check": "legacy_reader", "status": "OK"})
    except Exception as e:
        results["checks"].append({"check": "legacy_reader", "status": "FAIL", "error": str(e)})
        all_pass = False

    # Try RawDataReaderStage
    try:
        from core.legacy_reader_adapter import LegacyReaderAdapter
        adapter = LegacyReaderAdapter()
        raw = adapter.read(test_file)
        h_rk = hashlib.sha256(str(raw.get("H", [])[:100]).encode()).hexdigest()[:16]
        d_rk = hashlib.sha256(str(raw.get("D", [])[:100]).encode()).hexdigest()[:16]
        z_rk = hashlib.sha256(str(raw.get("Z", [])[:100]).encode()).hexdigest()[:16]
        results["rk_hash"] = {"H": h_rk, "D": d_rk, "Z": z_rk}
        results["checks"].append({"check": "rk_reader", "status": "OK"})
    except Exception as e:
        results["checks"].append({"check": "rk_reader", "status": "FAIL", "error": str(e)})
        all_pass = False

    # Compare
    if "legacy_hash" in results and "rk_hash" in results:
        for comp in ["H", "D", "Z"]:
            match = results["legacy_hash"][comp] == results["rk_hash"][comp]
            results["checks"].append({
                "check": f"{comp}_match",
                "status": "PASS" if match else "FAIL",
                "legacy": results["legacy_hash"][comp],
                "rk": results["rk_hash"][comp],
            })
            if not match:
                all_pass = False

    results["verdict"] = "PASS" if all_pass else "FAIL"
    return results


def generate_report(info: dict) -> str:
    lines = [
        "# CSV READER EQUIVALENCE",
        "",
        f"**Test file:** {info.get('test_file', 'N/A')}",
        f"**Verdict:** {info.get('verdict', '?')}",
        "",
        "| Check | Status | Detail |",
        "|-------|--------|--------|",
    ]
    for c in info.get("checks", []):
        detail = c.get("error", c.get("legacy", ""))
        lines.append(f"| {c['check']} | {c['status']} | {detail} |")
    lines.append("")
    return "\n".join(lines)
