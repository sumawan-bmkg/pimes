"""
PHASE 4 — MODULE 4.0: FREEZE MANIFEST & SHA256 CHECKSUM RECORDING
===================================================================
Computes SHA256 hashes of all Phase 4 code, checkpoints, models, configs,
preprocessors, engines, topologies, and schemas.

Output:
  - d:/opt/pimes/laws/audit/PHASE4_FREEZE_MANIFEST.json
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(r"d:\opt\pimes\laws")
AUDIT_DIR = ROOT / "audit"
FREEZE_MANIFEST_PATH = AUDIT_DIR / "PHASE4_FREEZE_MANIFEST.json"

FILES_TO_FREEZE = {
    "v95_checkpoint": ROOT / "checkpoints" / "v95_pimes_optA.pth",
    "v95_model_source": ROOT / "app" / "models" / "v95_model.py",
    "signal_processor": ROOT / "preprocessing_bundle" / "core" / "signal_processing.py",
    "tensor_generator": ROOT / "preprocessing_bundle" / "core" / "tensor_generator.py",
    "phase2_thresholds": ROOT / "phase2_thresholds.json",
    "laws_engine": AUDIT_DIR / "gate05_laws.py",
    "stlaf_engine": AUDIT_DIR / "gate08_stlaf.py",
    "storm_gate_logic": AUDIT_DIR / "gate10_storm_gate.py",
    "station_topology": AUDIT_DIR / "BASELINE_SNAPSHOT" / "config_snapshot" / "stations.csv",
    "earthquake_catalog": Path(r"D:\multi\scalogramv3\magnitu_s0_catalog_declustered.csv"),
    "fastapi_app": ROOT / "app" / "api" / "main.py",
}


def compute_sha256(filepath: Path) -> str:
    if not filepath.exists():
        return "FILE_NOT_FOUND"
    hasher = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(65536):
            hasher.update(chunk)
    return hasher.hexdigest()


def main():
    print("=== PHASE 4 — GOVERNANCE FREEZE & SHA256 MANIFEST ===")

    hashes = {}
    for key, fpath in FILES_TO_FREEZE.items():
        h = compute_sha256(fpath)
        hashes[key] = {
            "path": str(fpath),
            "sha256": h,
            "status": "OK" if fpath.exists() else "MISSING",
        }
        print(f"  {key}: {h[:16]}... ({hashes[key]['status']})")

    manifest = {
        "phase": "PHASE4_PROSPECTIVE_OPERATIONAL_SHADOW_TELEMETRY",
        "governance_status": "FROZEN",
        "timestamp_utc": "2026-08-14T17:27:00Z",
        "mode": "PROSPECTIVE_SHADOW",
        "public_warning_state": "HARD_DISABLED",
        "model_version": "MAGNITU_V9.5_FROZEN",
        "laws_version": "LAWS_V1_4LEVEL_FROZEN",
        "stlaf_version": "STLAF_V1_CONSENSUS_FROZEN",
        "hashes": hashes,
    }

    FREEZE_MANIFEST_PATH.write_text(json.dumps(manifest, indent=2))
    print(f"\nPhase 4 Freeze Manifest saved to: {FREEZE_MANIFEST_PATH}")


if __name__ == "__main__":
    main()
