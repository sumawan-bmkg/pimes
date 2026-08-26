#!/usr/bin/env python3
"""Compute SHA256 of baseline manifest + re-verify protocol hashes (read-only)."""
import hashlib
import json
import pathlib

BASE = pathlib.Path(r"C:\Users\Admin\.gemini\antigravity\brain\0fc2d593-611c-4243-983c-0a706410e427")

# Baseline manifest hash
mf = BASE / "PHASE4_5_IMMUTABLE_BASELINE.json"
mf_hash = hashlib.sha256(mf.read_bytes()).hexdigest()
print("BASELINE_MANIFEST_HASH:", mf_hash)

# Load protocol fingerprint from manifest
j = json.loads(mf.read_text(encoding="utf-8"))
pf = j["protocol_fingerprint"]

# Also verify consistency checker on disk
cc = pathlib.Path(r"d:\opt\pimes\laws\validation\phase4_5_protocol_consistency.py")
cc_hash = hashlib.sha256(cc.read_bytes()).hexdigest()
print("CONSISTENCY_CHECKER_HASH:", cc_hash)
print("CONSISTENCY_CHECKER_EXISTS:", cc.exists())

results = {}
all_match = True
for fname, expected in pf.items():
    fp = BASE / fname
    if fp.exists():
        actual = hashlib.sha256(fp.read_bytes()).hexdigest()
        ok = actual == expected
        results[fname] = {"expected": expected, "actual": actual, "match": ok}
        if not ok:
            all_match = False
            print(f"  MISMATCH: {fname}")
    else:
        results[fname] = {"expected": expected, "actual": None, "match": False}
        all_match = False
        print(f"  MISSING: {fname}")

print(f"PROTOCOL_HASHES_MATCH: {all_match} ({len(results)}/13)")

out = {
    "baseline_manifest_hash": mf_hash,
    "consistency_checker_hash": cc_hash,
    "protocol_hash_results": results,
    "protocol_all_match": all_match,
}
(BASE / ".phase4_5_integrity_watch_hashes.json").write_text(
    json.dumps(out, indent=2), encoding="utf-8")
print("Saved: .phase4_5_integrity_watch_hashes.json")
