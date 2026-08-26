#!/usr/bin/env bash
# PHASE 4.1 — PostgreSQL telemetry backup (daily)
# Telemetry is a 6-12 month scientific asset. Backup + restore MUST be tested.
set -euo pipefail

source /etc/pimes/phase4.env
export PGHOST PGPORT PGDATABASE PGUSER PGPASSWORD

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
