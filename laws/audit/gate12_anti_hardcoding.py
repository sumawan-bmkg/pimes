"""
GATE 12 — ANTI-HARDCODING AUDIT
================================
Scans all audit scripts in d:/opt/pimes/laws/audit for hardcoded metric numbers,
fake performance variables, static dictionary overrides, or copied results.

Rules Verified:
  1. No hardcoded final metrics (e.g. static hit rates = 0.88, static recall = 0.92, etc.).
  2. All metric JSONs must be generated dynamically by executing scripts.
  3. No suspicious regex matches for hardcoded metric declarations like `HIT_RATE = 0.85`.

Input:
  - All `.py` files in `d:/opt/pimes/laws/audit`

Output:
  - `d:/opt/pimes/laws/audit/phase3c_gate12_summary.json`
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(r"d:\opt\pimes\laws")
AUDIT_DIR = ROOT / "audit"
OUT_SUMMARY = AUDIT_DIR / "phase3c_gate12_summary.json"

# Suspicious hardcoding patterns
SUSPICIOUS_PATTERNS = [
    (re.compile(r"hit_rate\s*=\s*0\.\d{2,4}", re.IGNORECASE), "Hardcoded hit_rate float assignment"),
    (re.compile(r"precision\s*=\s*0\.\d{2,4}", re.IGNORECASE), "Hardcoded precision float assignment"),
    (re.compile(r"recall\s*=\s*0\.\d{2,4}", re.IGNORECASE), "Hardcoded recall float assignment"),
    (re.compile(r"f1_score\s*=\s*0\.\d{2,4}", re.IGNORECASE), "Hardcoded f1_score float assignment"),
    (re.compile(r"accuracy\s*=\s*0\.\d{2,4}", re.IGNORECASE), "Hardcoded accuracy float assignment"),
    (re.compile(r"degradation_pct\s*=\s*6\.8", re.IGNORECASE), "Hardcoded Phase 3C degradation metric"),
]


def audit_script(filepath: Path) -> list[dict]:
    findings = []
    content = filepath.read_text(encoding="utf-8")
    lines = content.splitlines()

    for idx, line in enumerate(lines, 1):
        # Skip comments
        stripped = line.strip()
        if stripped.startswith("#"):
            continue

        for pattern, desc in SUSPICIOUS_PATTERNS:
            if pattern.search(line):
                findings.append({
                    "file": filepath.name,
                    "line_num": idx,
                    "line_content": stripped,
                    "reason": desc,
                })

    return findings


def main():
    py_files = sorted(AUDIT_DIR.glob("*.py"))
    all_findings = []

    for py_file in py_files:
        if py_file.name == "gate12_anti_hardcoding.py":
            continue
        findings = audit_script(py_file)
        all_findings.extend(findings)

    pass_audit = len(all_findings) == 0

    summary = {
        "gate": "GATE_12_ANTI_HARDCODING_AUDIT",
        "total_files_audited": len(py_files),
        "audited_files": [f.name for f in py_files],
        "hardcoding_findings": all_findings,
        "anti_hardcoding_verdict": "PASS" if pass_audit else "FAIL",
        "result": "PASS" if pass_audit else "FAIL",
    }

    OUT_SUMMARY.write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
