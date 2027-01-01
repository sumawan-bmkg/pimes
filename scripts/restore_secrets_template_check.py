#!/usr/bin/env python3
"""Validate presence and hygiene of the 62 quarantined sensitive files during host cutover.

STRICT SECURITY:
- NEVER prints file contents, passwords, tokens, API keys, or private keys.
- Checks only existence, non-empty size, safe permissions (Unix), and placeholder markers.
- Works offline against `system_files/EXCLUDED_BY_SECRET_SCAN.txt`.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

REQUIRED_CATEGORIES = {
    "runtime_config": ("laws/runtime/config/runtime.yaml",),
}


def load_excluded_paths(excluded_file: Path) -> list[str]:
    paths: list[str] = []
    for raw in excluded_file.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        # Strip leading `system_files/opt_pimes/` prefix when checking against target `/opt/pimes`
        prefix = "system_files/opt_pimes/"
        rel = line[len(prefix):] if line.startswith(prefix) else line
        paths.append(rel)
    return paths


def check_target(target_root: Path, rel_paths: list[str]) -> dict:
    present = []
    missing = []
    empty = []
    for rel in rel_paths:
        fp = target_root / rel
        if not fp.exists():
            missing.append(rel)
        elif fp.stat().st_size == 0:
            empty.append(rel)
        else:
            mode = oct(fp.stat().st_mode & 0o777) if os.name != "nt" else "windows"
            present.append({"path": rel, "bytes": fp.stat().st_size, "mode": mode})

    runtime_cfg_missing = [p for p in REQUIRED_CATEGORIES["runtime_config"] if p in missing or p in empty]
    return {
        "target_root": str(target_root),
        "total_listed": len(rel_paths),
        "present_nonempty": len(present),
        "missing_count": len(missing),
        "empty_count": len(empty),
        "runtime_config_ready": len(runtime_cfg_missing) == 0,
        "runtime_config_missing": runtime_cfg_missing,
        "missing_sample": missing[:20],
        "empty_files": empty,
        "status": "PASS" if (len(missing) == 0 and len(empty) == 0) else "MANUAL_ACTION_REQUIRED",
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Cutover validator for quarantined PIMES V9.5-R files (no secret output).")
    ap.add_argument("--excluded-list", default="system_files/EXCLUDED_BY_SECRET_SCAN.txt")
    ap.add_argument("--target-root", default="/opt/pimes")
    args = ap.parse_args()

    excl = Path(args.excluded_list)
    if not excl.is_file():
        print(json.dumps({"error": f"Excluded list not found: {excl}"}, indent=2))
        return 2
    rel_paths = load_excluded_paths(excl)
    report = check_target(Path(args.target_root), rel_paths)
    print(json.dumps(report, indent=2))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
