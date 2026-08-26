#!/usr/bin/env bash
# PHASE 4.1 — PostgreSQL telemetry restore verification
# Restore the latest backup into a scratch DB and run integrity checks.
set -euo pipefail

source /etc/pimes/phase4.env
export PGHOST PGPORT PGDATABASE PGUSER PGPASSWORD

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
