#!/usr/bin/env python3
"""Compute SHA256 hashes of Phase 4.5 protocol artifacts (read-only)."""
import hashlib
import json
import pathlib
import sys

BASE = pathlib.Path(r"C:\Users\Admin\.gemini\antigravity\brain\0fc2d593-611c-4243-983c-0a706410e427")
FILES = [
    "PHASE4_5_01_EVALUATION_PROTOCOL.md",
    "PHASE4_5_02_COHORT_DEFINITION.md",
    "PHASE4_5_03_EVENT_MATCHING_RULES.md",
    "PHASE4_5_04_DATA_LEAKAGE_CONTROL.md",
    "PHASE4_5_05_METRICS_AND_STATISTICS.md",
    "PHASE4_5_06_BASELINE_DEFINITIONS.md",
    "PHASE4_5_07_EXCLUSION_RULES.md",
    "PHASE4_5_08_SAMPLE_SIZE_AND_HORIZON.md",
    "PHASE4_5_09_SCIENTIFIC_CLAIM_BOUNDARY.md",
    "PHASE4_5_10_EVALUATION_READINESS_REPORT.md",
    "PHASE4_5_EVALUATION_BASELINE.md",
    "phase4_5_evaluation_protocol.json",
    "phase4_5_evaluation_baseline.json",
]

out = {}
missing = []
for name in FILES:
    p = BASE / name
    if not p.exists():
        missing.append(name)
        continue
    h = hashlib.sha256(p.read_bytes()).hexdigest()
    out[name] = h
    print(f"{h}  {name}")

print(f"\nHASHED: {len(out)}/{len(FILES)}")
if missing:
    print("MISSING:")
    for m in missing:
        print(f"  {m}")
    sys.exit(1)

(BASE / ".phase4_5_protocol_hashes.json").write_text(
    json.dumps(out, indent=2), encoding="utf-8")
print("Saved: .phase4_5_protocol_hashes.json")
