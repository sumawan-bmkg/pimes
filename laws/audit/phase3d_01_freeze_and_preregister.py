"""
PHASE 3D — STEP 1 & STEP 2: FREEZE MANIFEST & PREREGISTERED ENDPOINT
====================================================================
Computes SHA256 hashes of all pipeline components and pre-registers
the primary operating hypothesis prior to prospective-style evaluation.

Outputs:
  - d:/opt/pimes/laws/audit/PHASE3D_FREEZE_MANIFEST.json
  - d:/opt/pimes/laws/audit/PHASE3D_PREREGISTERED_ENDPOINT.json
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(r"d:\opt\pimes\laws")
AUDIT_DIR = ROOT / "audit"

FREEZE_MANIFEST_PATH = AUDIT_DIR / "PHASE3D_FREEZE_MANIFEST.json"
PREREGISTERED_PATH = AUDIT_DIR / "PHASE3D_PREREGISTERED_ENDPOINT.json"

FILES_TO_HASH = {
    "v95_checkpoint": ROOT / "checkpoints" / "v95_pimes_optA.pth",
    "v95_model_source": ROOT / "app" / "models" / "v95_model.py",
    "signal_processor": ROOT / "preprocessing_bundle" / "core" / "signal_processing.py",
    "tensor_generator": ROOT / "preprocessing_bundle" / "core" / "tensor_generator.py",
    "phase2_thresholds": ROOT / "phase2_thresholds.json",
    "laws_engine": AUDIT_DIR / "gate05_laws.py",
    "stlaf_engine": AUDIT_DIR / "gate08_stlaf.py",
    "storm_gate_logic": AUDIT_DIR / "gate10_storm_gate.py",
    "station_coordinates": AUDIT_DIR / "BASELINE_SNAPSHOT" / "config_snapshot" / "stations.csv",
    "earthquake_catalog": Path(r"D:\multi\scalogramv3\magnitu_s0_catalog_declustered.csv"),
    "raw_predictions": AUDIT_DIR / "phase3c_raw_inference_predictions.parquet",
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
    print("=== PHASE 3D — FREEZING & PRE-REGISTERING PIPELINE ===")

    # 1. Freeze Manifest
    hashes = {}
    for key, fpath in FILES_TO_HASH.items():
        h = compute_sha256(fpath)
        hashes[key] = {
            "path": str(fpath),
            "sha256": h,
            "exists": fpath.exists(),
        }
        print(f"  {key}: {h[:16]}... ({'OK' if fpath.exists() else 'MISSING'})")

    manifest = {
        "phase": "PHASE3D_OPERATIONAL_SKILL_REVALIDATION",
        "status": "FROZEN",
        "timestamp_utc": "2026-08-14T17:18:00Z",
        "hashes": hashes,
    }
    FREEZE_MANIFEST_PATH.write_text(json.dumps(manifest, indent=2))
    print(f"\nFreeze Manifest saved to: {FREEZE_MANIFEST_PATH}")

    # 2. Pre-registered Primary Operating Endpoint
    preregistered = {
        "phase": "PHASE3D_PREREGISTERED_ENDPOINT",
        "primary_operating_point": {
            "target_magnitude_threshold": "M >= 5.0",
            "precursor_window_days": 7,
            "precursor_interval_rule": "[T - 7 days, T)",
            "warning_type": "ST-LAF regional consensus",
            "minimum_consensus_stations": 2,
            "storm_gate_active": True,
            "primary_event_endpoint": "Earthquake Recall (TP_event / N_eligible_events)",
            "primary_counter_metric": "False Alarm Episodes / Month",
            "primary_skill_comparison": "ST-LAF vs burden-matched null / persistence baseline",
        },
        "secondary_sensitivity_points": {
            "magnitudes": ["M >= 5.5", "M >= 6.0"],
            "precursor_windows_days": [3, 14],
        },
        "disallow_rules": [
            "No retraining of V9.5",
            "No checkpoint weight modifications",
            "No threshold tuning on final test data",
            "No conversion of 11/14 episode hit rate to earthquake recall",
            "No automatic production deployment",
        ],
        "manifest_sha256": compute_sha256(FREEZE_MANIFEST_PATH),
    }

    PREREGISTERED_PATH.write_text(json.dumps(preregistered, indent=2))
    print(f"Pre-registered Endpoint saved to: {PREREGISTERED_PATH}")


if __name__ == "__main__":
    main()
