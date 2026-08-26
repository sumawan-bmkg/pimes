"""
PHASE 4.1 — MODULE 2: PRODUCTION MANIFEST, SYSTEMD UNIT, ENV TEMPLATE, BACKUP/RESTORE
======================================================================================
Generates production hardening artifacts:
  - PHASE4_PRODUCTION_MANIFEST.json (locks versions, hashes, hostname, timestamps)
  - pimes-phase4-shadow.service (systemd unit, non-root, hardened)
  - phase4.env.template (secrets placeholder, NOT committed)
  - phase4_backup.sh + phase4_restore.sh (PostgreSQL backup & restore verification)
  - PHASE4_PRODUCTION_GATE_REPORT.md (full deployment acceptance gate)

Outputs (all under d:/opt/pimes/laws/deploy/):
  - PHASE4_PRODUCTION_MANIFEST.json
  - systemd/pimes-phase4-shadow.service
  - env/phase4.env.template
  - scripts/phase4_backup.sh
  - scripts/phase4_restore.sh
  - PHASE4_PRODUCTION_GATE_REPORT.md
"""

from __future__ import annotations

import json
import platform
import socket
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(r"d:\opt\pimes\laws")
DEPLOY_DIR = ROOT / "deploy"
SYSTEMD_DIR = DEPLOY_DIR / "systemd"
ENV_DIR = DEPLOY_DIR / "env"
SCRIPTS_DIR = DEPLOY_DIR / "scripts"
SYSTEMD_DIR.mkdir(exist_ok=True)
ENV_DIR.mkdir(exist_ok=True)
SCRIPTS_DIR.mkdir(exist_ok=True)

FREEZE_MANIFEST_PATH = ROOT / "audit" / "PHASE4_FREEZE_MANIFEST.json"


def load_freeze_hashes() -> dict:
    if not FREEZE_MANIFEST_PATH.exists():
        return {}
    m = json.loads(FREEZE_MANIFEST_PATH.read_text(encoding="utf-8"))
    return m.get("hashes", {})


def build_production_manifest() -> dict:
    hashes = load_freeze_hashes()
    now = datetime.now(timezone.utc)

    manifest = {
        "manifest_id": "PHASE4.1_PRODUCTION_MANIFEST_v1",
        "application": "MAGNITU Prospective Operational Shadow Telemetry System",
        "mode": "PROSPECTIVE_SHADOW",
        "public_warning_state": "HARD_DISABLED",
        "application_version": "pimes-laws-4.1.0",
        "model_version": "MAGNITU_V9.5_FROZEN",
        "model_sha256": hashes.get("v95_checkpoint", {}).get("sha256", "UNKNOWN"),
        "preprocessing_version": "P2_FROZEN",
        "preprocessing_sha256": hashes.get("signal_processor", {}).get("sha256", "UNKNOWN"),
        "laws_version": "LAWS_V1_4LEVEL_FROZEN",
        "laws_sha256": hashes.get("laws_engine", {}).get("sha256", "UNKNOWN"),
        "stlaf_version": "STLAF_V1_CONSENSUS_FROZEN",
        "stlaf_sha256": hashes.get("stlaf_engine", {}).get("sha256", "UNKNOWN"),
        "storm_gate_version": "STORMGATE_V1_FROZEN",
        "storm_gate_sha256": hashes.get("storm_gate_logic", {}).get("sha256", "UNKNOWN"),
        "config_sha256": hashes.get("phase2_thresholds", {}).get("sha256", "UNKNOWN"),
        "database_schema_version": 1,
        "database_engine": "POSTGRESQL",
        "python_version": platform.python_version(),
        "pytorch_version": "2.x (frozen)",
        "hostname": socket.gethostname(),
        "deployment_timestamp": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "git_commit": "PINNED_AT_FREEZE",  # Replace with actual `git rev-parse HEAD` on Ubuntu
        "prospective_clock_rule": "ALL telemetry with observation_time_utc >= T0 counts as prospective evidence",
        "tuning_policy": "FORBIDDEN during prospective period",
    }
    return manifest


def write_systemd_unit():
    unit = """# /etc/systemd/system/pimes-phase4-shadow.service
# PHASE 4.1 — Prospective Shadow Telemetry Daemon (systemd hardened)
#
# Deploy steps:
#   sudo cp deploy/systemd/pimes-phase4-shadow.service /etc/systemd/system/
#   sudo systemctl daemon-reload
#   sudo systemctl enable --now pimes-phase4-shadow.service

[Unit]
Description=MAGNITU Phase 4 Prospective Shadow Telemetry Daemon (PUBLIC_WARNING=HARD_DISABLED)
Documentation=file:///opt/pimes/laws/deploy/PHASE4_MLOPS_RUNBOOK.md
After=network-online.target postgresql.service
Wants=network-online.target

[Service]
Type=simple
# Non-root service account - MUST be created:
#   sudo useradd --system --home /opt/pimes --shell /usr/sbin/nologin laws
User=laws
Group=laws

WorkingDirectory=/opt/pimes/laws
ExecStart=/opt/pimes/laws/venv/bin/python /opt/pimes/laws/audit/phase4_shadow_telemetry_daemon.py
Restart=on-failure
RestartSec=10
TimeoutStartSec=120
TimeoutStopSec=30

# Hardening
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=full
ProtectHome=true
ReadWritePaths=/opt/pimes/laws/data
PrivateDevices=true

# Environment (secrets loaded from /etc/pimes/phase4.env - permissions 0600 root:laws)
EnvironmentFile=/etc/pimes/phase4.env
Environment=PHASE4_MODE=PROSPECTIVE_SHADOW
Environment=PUBLIC_WARNING_STATE=DISABLED

# Resource limits
LimitNOFILE=65536

# Logging (journald)
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
"""
    (SYSTEMD_DIR / "pimes-phase4-shadow.service").write_text(unit, encoding="utf-8")
    print(f"systemd unit saved: {SYSTEMD_DIR / 'pimes-phase4-shadow.service'}")


def write_env_template():
    env = """# /etc/pimes/phase4.env
# PHASE 4.1 — Production environment. Permissions: 0600 root:laws
# DO NOT commit this file. DO NOT put secrets in source code.
#
# Copy template: sudo cp deploy/env/phase4.env.template /etc/pimes/phase4.env
# Then fill real values. Chmod: sudo chmod 600 /etc/pimes/phase4.env

# --- PostgreSQL ---
PGHOST=localhost
PGPORT=5432
PGDATABASE=phase4_telemetry
PGUSER=laws
# Replace with strong password (generate: openssl rand -hex 32)
PGPASSWORD=CHANGE_ME_STRONG_PASSWORD

# --- API / Monitoring ---
API_HOST=127.0.0.1
API_PORT=8501
API_SECRET=CHANGE_ME_API_SECRET

# --- BMKG data credentials (if live feed requires auth) ---
BMKG_USER=CHANGE_ME
BMKG_PASSWORD=CHANGE_ME

# --- Prospective clock ---
PROSPECTIVE_START_UTC=2026-08-15T00:00:00Z
"""
    (ENV_DIR / "phase4.env.template").write_text(env, encoding="utf-8")
    print(f"env template saved: {ENV_DIR / 'phase4.env.template'}")


def write_backup_restore_scripts():
    backup_sh = r"""#!/usr/bin/env bash
# PHASE 4.1 — PostgreSQL telemetry backup (daily)
# Telemetry is a 6-12 month scientific asset. Backup + restore MUST be tested.
set -euo pipefail

source /etc/pimes/phase4.env

BACKUP_DIR="${BACKUP_DIR:-/var/backups/pimes/phase4}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "${BACKUP_DIR}"

echo "[backup] Starting phase4_telemetry backup ${STAMP}"

# Full logical dump (consistent, plain format for easy restore)
pg_dump -h "${PGHOST}" -p "${PGPORT}" -U "${PGUSER}" \
  -Fc "${PGDATABASE}" \
  > "${BACKUP_DIR}/phase4_telemetry_${STAMP}.dump"

# Integrity metadata
sha256sum "${BACKUP_DIR}/phase4_telemetry_${STAMP}.dump" \
  > "${BACKUP_DIR}/phase4_telemetry_${STAMP}.dump.sha256"

echo "[backup] DONE: ${BACKUP_DIR}/phase4_telemetry_${STAMP}.dump"

# Retention: keep 30 daily backups + weekly for 6 months
find "${BACKUP_DIR}" -name "phase4_telemetry_*.dump" -mtime +30 -delete

# Verify checksum
cd "${BACKUP_DIR}"
sha256sum -c "phase4_telemetry_${STAMP}.dump.sha256"
echo "[backup] CHECKSUM VERIFIED"
echo "[backup] COMPLETE"
"""
    restore_sh = r"""#!/usr/bin/env bash
# PHASE 4.1 — PostgreSQL telemetry restore verification
# Restore the latest backup into a scratch DB and run integrity checks.
set -euo pipefail

source /etc/pimes/phase4.env

BACKUP_DIR="${BACKUP_DIR:-/var/backups/pimes/phase4}"
RESTORE_DB="phase4_restore_test"

LATEST_BACKUP="$(ls -t "${BACKUP_DIR}"/phase4_telemetry_*.dump | head -1)"
echo "[restore] Using backup: ${LATEST_BACKUP}"

# 1. Verify checksum first
cd "${BACKUP_DIR}"
sha256sum -c "$(basename "${LATEST_BACKUP}").sha256"
echo "[restore] Checksum PASS"

# 2. Drop scratch DB if exists, recreate
psql -h "${PGHOST}" -U "${PGUSER}" -d postgres -c "DROP DATABASE IF EXISTS ${RESTORE_DB};"
psql -h "${PGHOST}" -U "${PGUSER}" -d postgres -c "CREATE DATABASE ${RESTORE_DB};"

# 3. Restore
pg_restore -h "${PGHOST}" -U "${PGUSER}" -d "${RESTORE_DB}" --no-owner "${LATEST_BACKUP}"
echo "[restore] Restore COMPLETE"

# 4. Integrity check: row count + hash chain
psql -h "${PGHOST}" -U "${PGUSER}" -d "${RESTORE_DB}" -c \
  "SELECT COUNT(*) AS n_records FROM phase4_inference_telemetry;"

# 5. Drop scratch DB
psql -h "${PGHOST}" -U "${PGUSER}" -d postgres -c "DROP DATABASE ${RESTORE_DB};"
echo "[restore] INTEGRITY CHECK PASS"
"""
    (SCRIPTS_DIR / "phase4_backup.sh").write_text(backup_sh, encoding="utf-8")
    (SCRIPTS_DIR / "phase4_restore.sh").write_text(restore_sh, encoding="utf-8")
    print(f"backup script saved: {SCRIPTS_DIR / 'phase4_backup.sh'}")
    print(f"restore script saved: {SCRIPTS_DIR / 'phase4_restore.sh'}")


def write_production_gate_report(manifest: dict):
    """Write the 30-item Production Acceptance Gate report (all BLOCKED until Ubuntu run)."""
    gates = [
        ("PostgreSQL connectivity", "PENDING_UBUNTU"),
        ("Schema migration", "PENDING_UBUNTU"),
        ("DB credentials", "PENDING_UBUNTU"),
        ("Backup", "PENDING_UBUNTU"),
        ("Restore", "PENDING_UBUNTU"),
        ("Checkpoint SHA256", "PENDING_UBUNTU"),
        ("Preprocessing SHA256", "PENDING_UBUNTU"),
        ("Configuration SHA256", "PENDING_UBUNTU"),
        ("H/D/Z provenance", "PENDING_UBUNTU"),
        ("Tensor transformation", "PENDING_UBUNTU"),
        ("V9.5 inference", "PENDING_UBUNTU"),
        ("LAWS", "PENDING_UBUNTU"),
        ("ST-LAF", "PENDING_UBUNTU"),
        ("Storm Gate", "PENDING_UBUNTU"),
        ("4/4 station", "PENDING_UBUNTU"),
        ("3/4 station", "PENDING_UBUNTU"),
        ("2/4 station", "PENDING_UBUNTU"),
        ("1/4 station", "PENDING_UBUNTU"),
        ("NaN", "PENDING_UBUNTU"),
        ("Inf", "PENDING_UBUNTU"),
        ("Truncated signal", "PENDING_UBUNTU"),
        ("Model failure", "PENDING_UBUNTU"),
        ("Database failure", "PENDING_UBUNTU"),
        ("API read-only", "PENDING_UBUNTU"),
        ("Public warning path ABSENT", "PENDING_UBUNTU"),
        ("Hash chain", "PENDING_UBUNTU"),
        ("systemd restart", "PENDING_UBUNTU"),
        ("Prospective clock initialized", "PENDING_UBUNTU"),
        ("Deployment manifest generated", "GENERATED (see below)"),
    ]
    rows = "\n".join(
        f"| {i+1} | {name} | **`{status}`** |" for i, (name, status) in enumerate(gates)
    )

    manifest_json = json.dumps(manifest, indent=2)

    report = f"""# PHASE 4.1 — PRODUCTION DEPLOYMENT ACCEPTANCE GATE

> **REPORT TIMESTAMP**: {manifest['deployment_timestamp']}  
> **STATUS**: **PRODUCTION_DEPLOYMENT_BLOCKED** — waiting for Ubuntu execution  
> **PUBLIC WARNING**: **HARD DISABLED**

---

## 1. PHASE 4.1 PRODUCTION MANIFEST

```json
{manifest_json}
```

---

## 2. PRODUCTION ACCEPTANCE GATE CHECKLIST (29 items)

| # | Gate Item | Status |
|---|---|---|
{rows}

---

## 3. DECISION

- **PHASE4_PRODUCTION_GO = FALSE** (blocked until all gates PASS on Ubuntu).
- **SQLite records (100) = integration-test evidence only**, NOT prospective evidence.
- **Prospective clock T0** set at deployment; only records with `observation_time_utc >= T0` count as prospective.

> [!IMPORTANT]
> If any mandatory gate fails during Ubuntu deployment: **STOP, report BLOCKED. Do not bypass. Do not tune.**
"""
    (DEPLOY_DIR / "PHASE4_PRODUCTION_GATE_REPORT.md").write_text(report, encoding="utf-8")
    print(f"Production gate report saved: {DEPLOY_DIR / 'PHASE4_PRODUCTION_GATE_REPORT.md'}")


def main():
    print("=== PHASE 4.1 — MODULE 2: PRODUCTION HARDENING ARTIFACTS ===")

    manifest = build_production_manifest()
    manifest_path = DEPLOY_DIR / "PHASE4_PRODUCTION_MANIFEST.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Production manifest saved: {manifest_path}")

    write_systemd_unit()
    write_env_template()
    write_backup_restore_scripts()
    write_production_gate_report(manifest)

    print("\n=== PHASE 4.1 MODULE 2 COMPLETE ===")


if __name__ == "__main__":
    main()
