#!/usr/bin/env python3
"""
PHASE 4.2 — FINAL FREEZE MANIFEST GENERATOR
=============================================
Re-hash all live production artifacts on Ubuntu server.
Produces PHASE4_FINAL_FREEZE_MANIFEST.json for governance.
"""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

# All artifacts that are part of the live production deployment
MANIFEST_ENTRIES = {
    # Model
    "v95_checkpoint": "/opt/pimes/laws/checkpoints/v95_pimes_optA.pth",
    
    # Preprocessing
    "preprocessing_bundle": [
        "/opt/pimes/laws/preprocessing_bundle/core/signal_processing.py",
        "/opt/pimes/laws/preprocessing_bundle/data_fetching/read_mdata.py",
    ],
    
    # Configuration
    "phase2_thresholds": "/opt/pimes/laws/phase2_thresholds.json",
    "freeze_manifest_original": "/opt/pimes/laws/audit/PHASE4_FREEZE_MANIFEST.json",
    "phase4_env_template": "/opt/pimes/laws/phase4_deployment/deploy/env/phase4.env.template",
    
    # Schema
    "phase4_schema": "/opt/pimes/laws/phase4_deployment/deploy/phase4_1_schema.sql",
    "phase4_migration": "/opt/pimes/laws/phase4_deployment/deploy/phase4_1_01_postgresql_migration.py",
    "phase4_phase_classification": "/opt/pimes/laws/phase4_deployment/deploy/phase4_2_phase_classification.sql",
    
    # API
    "phase4_router": "/opt/pimes/laws/app/api/phase4_router.py",
    
    # Daemon
    "production_daemon": "/opt/pimes/laws/audit/phase4_1_03_production_daemon.py",
    "daemon_runner": "/opt/pimes/laws/audit/phase4_production_daemon_runner.py",
    "live_inference": "/opt/pimes/laws/audit/phase4_live_inference.py",
    
    # Systemd
    "systemd_unit": "/etc/systemd/system/pimes-phase4-shadow.service",
    
    # Scripts (deployed versions)
    "deploy_script": "/opt/pimes/laws/phase4_deployment/deploy.sh",
    "backup_script": "/opt/pimes/laws/phase4_deployment/deploy/scripts/phase4_backup.sh",
    "restore_script": "/opt/pimes/laws/phase4_deployment/deploy/scripts/phase4_restore.sh",
    
    # Audit
    "provenance_gate": "/opt/pimes/laws/audit/phase4_02_data_provenance_and_failuresafe.py",
    "acceptance_gate": "/opt/pimes/laws/phase4_deployment/validation/production_acceptance_gate.py",
    
    # Secrets: /etc/pimes/phase4.env is root:laws 0640 (verified at runtime, not hashed here)
}


def sha256_file(path: str) -> dict:
    """SHA256 of a single file. Returns dict with hash, size, mtime."""
    p = Path(path)
    if not p.exists():
        return {"exists": False, "sha256": None, "size": None}
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    stat = p.stat()
    return {
        "exists": True,
        "sha256": h.hexdigest(),
        "size": stat.st_size,
        "mtime": datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat(),
    }


def main():
    print("=== PHASE 4.2 — FINAL FREEZE MANIFEST ===")
    
    manifest = {
        "manifest_version": "4.2.0",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "phase": "PHASE_4_2_POST_DEPLOYMENT_RECONCILIATION",
        "status": "ENGINEERING_PASS_AWAITING_BMGK_FEED",
        "purpose": "Re-hash all live production artifacts after post-deployment bug fixes",
        "governance_note": "T0_SCIENTIFIC NOT SET — pending BMKG live feed + 72h qualification",
        "hashes": {},
    }
    
    total = 0
    found = 0
    missing = []
    
    for group, paths in MANIFEST_ENTRIES.items():
        if isinstance(paths, str):
            paths = [paths]
        
        for path in paths:
            total += 1
            result = sha256_file(path)
            manifest["hashes"][path] = result
            
            if result["exists"]:
                found += 1
                print(f"  [OK]  {result['sha256'][:16]}... {path}")
            else:
                missing.append(path)
                print(f"  [MISS] {path}")
    
    # Add integrity summary
    manifest["integrity"] = {
        "total_artifacts": total,
        "found": found,
        "missing": len(missing),
        "missing_list": missing,
    }
    
    # Add known SHA256 values for cross-reference
    known_shas = {
        "v95_checkpoint_expected": "44d96367b36b2af8...",
        "verification_note": "v95 checkpoint must match original PHASE4_FREEZE_MANIFEST.json",
    }
    manifest["cross_reference"] = known_shas
    
    # Write manifest
    out_path = Path("/opt/pimes/laws/PHASE4_FINAL_FREEZE_MANIFEST.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
    
    print(f"\nMANIFEST: {out_path}")
    print(f"FOUND: {found}/{total}")
    
    if missing:
        print(f"MISSING: {missing}")
        print("STATUS: INCOMPLETE — resolve missing artifacts")
    else:
        print("STATUS: COMPLETE — all live artifacts hashed")
    
    # Verify v95 checkpoint matches original
    v95_hash = manifest["hashes"].get("/opt/pimes/laws/checkpoints/v95_pimes_optA.pth", {})
    if v95_hash.get("sha256", "").startswith("44d96367"):
        print("V95_CHECKSUM: PASS (matches original freeze manifest)")
    else:
        print(f"V95_CHECKSUM: FAIL or UNABLE TO VERIFY (got {v95_hash.get('sha256', 'N/A')})")
    
    # Cross-check original freeze manifest
    orig_path = Path("/opt/pimes/laws/audit/PHASE4_FREEZE_MANIFEST.json")
    if orig_path.exists():
        orig = json.loads(orig_path.read_text())
        orig_sha = orig.get("hashes", {}).get("v95_checkpoint", {}).get("sha256", "")
        new_sha = v95_hash.get("sha256", "")
        if orig_sha and new_sha:
            match = orig_sha == new_sha
            print(f"CROSS_CHECK: {'PASS' if match else 'FAIL'} (original={orig_sha[:16]}... new={new_sha[:16]}...)")


if __name__ == "__main__":
    main()
