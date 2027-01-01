#!/usr/bin/env bash
set -euo pipefail

# Hardened read-only backup script for bmkg@precursor (10.20.229.43)
# Produces encrypted off-host bundle of pocc core tables + /opt/pimes (no secrets)

export PGPASSFILE="$HOME/.pgpass"
if [[ ! -f "$PGPASSFILE" ]]; then
  echo "[ERROR] $PGPASSFILE not found. Aborting." >&2
  exit 1
fi
PERM="$(stat -c '%a' "$PGPASSFILE")"
if [[ "$PERM" != "600" ]]; then
  echo "[ERROR] $PGPASSFILE permissions are $PERM (expected 600). Run: chmod 600 $PGPASSFILE" >&2
  exit 1
fi

TS="$(date -u +%Y%m%dT%H%M%SZ)"
OUT_DIR="${BACKUP_OUT_DIR:-$HOME/pimes_backups_encrypted}"
WORKDIR="$(mktemp -d "${TMPDIR:-/tmp}/pimes_bk_${TS}_XXXXXX")"
trap 'rm -rf "$WORKDIR"' EXIT

mkdir -p "$OUT_DIR"
chmod 700 "$OUT_DIR"

PGHOST="${PGHOST:-127.0.0.1}"
PGPORT="${PGPORT:-5432}"
PGUSER="${PGUSER:-postgres}"
PGDATABASE="${PGDATABASE:-pocc}"

echo "=== 1. GUARDRAIL CHECK (READ-ONLY) ==="
psql -h "$PGHOST" -p "$PGPORT" -U "$PGUSER" -d "$PGDATABASE" -v ON_ERROR_STOP=1 -Atc "
SELECT 'pg_version|' || version();
SELECT 'wrn_hist_count|' || count(*) FROM public.warnings WHERE warning_id = 'WRN_HIST_20260901_0901001';
SELECT 'warnings|' || count(*) FROM public.warnings;
SELECT 'events|' || count(*) FROM public.events;
SELECT 'case_analysis|' || count(*) FROM public.case_analysis;
SELECT 'bmkg_earthquakes|' || count(*) FROM public.bmkg_earthquakes;
SELECT 'wgtm_total|' || count(*) FROM public.warning_ground_truth_matches;
SELECT 'geomag_daily|' || count(*) FROM public.geomagnetic_space_weather_daily;
" > "$WORKDIR/guardrail_db_check.txt"

sed -n '48p' /opt/pimes/laws/runtime/notification_dispatcher.py > "$WORKDIR/guardrail_dispatcher_l48.txt"
grep -rn 'M0_QUORUM_THRESHOLD' /opt/pimes --include='*.py' 2>/dev/null | head -n 20 > "$WORKDIR/guardrail_quorum.txt" || true

echo "=== 2. PG_DUMP (CUSTOM FORMAT, NO OWNER/ACL, READ-ONLY) ==="
pg_dump -h "$PGHOST" -p "$PGPORT" -U "$PGUSER" -d "$PGDATABASE" \
  --format=custom --no-owner --no-acl \
  -t public.warning_ground_truth_matches \
  -t public.bmkg_earthquakes \
  -t public.events \
  -t public.warnings \
  -t public.case_analysis \
  -f "$WORKDIR/pocc_core_tables_${TS}.dump"

pg_dump -h "$PGHOST" -p "$PGPORT" -U "$PGUSER" -d "$PGDATABASE" \
  --format=custom --no-owner --no-acl --schema-only \
  -t public.geomagnetic_space_weather_daily \
  -f "$WORKDIR/pocc_geomag_schema_${TS}.dump"

echo "=== 3. PACKAGE /opt/pimes (NO SECRETS / CACHE / VENV) ==="
tar -czf "$WORKDIR/opt_pimes_remote_${TS}.tar.gz" \
  --exclude='.git' \
  --exclude='__pycache__' \
  --exclude='*.pyc' \
  --exclude='.venv' \
  --exclude='venv' \
  --exclude='node_modules' \
  --exclude='.env' \
  --exclude='.env.*' \
  --exclude='.pgpass' \
  --exclude='*.key' \
  --exclude='*.pem' \
  --exclude='*id_rsa*' \
  --exclude='*id_ed25519*' \
  --exclude='secrets' \
  --exclude='scratch' \
  --exclude='logs' \
  --exclude='data' \
  -C /opt pimes

echo "=== 4. BUNDLE & ENCRYPT ==="
ARCHIVE_BASE="pimes_v95r_remote_restore_${TS}.tar.gz"
tar -czf "$WORKDIR/$ARCHIVE_BASE" -C "$WORKDIR" \
  "guardrail_db_check.txt" \
  "guardrail_dispatcher_l48.txt" \
  "guardrail_quorum.txt" \
  "pocc_core_tables_${TS}.dump" \
  "pocc_geomag_schema_${TS}.dump" \
  "opt_pimes_remote_${TS}.tar.gz"

PASS_FILE="$OUT_DIR/passphrase_remote_${TS}.key"
umask 077
openssl rand -base64 32 > "$PASS_FILE"

ENC_FILE="$OUT_DIR/${ARCHIVE_BASE}.enc"
openssl enc -aes-256-cbc -pbkdf2 -salt -iter 200000 \
  -pass "file:$PASS_FILE" \
  -in "$WORKDIR/$ARCHIVE_BASE" \
  -out "$ENC_FILE"

(cd "$OUT_DIR" && sha256sum "${ARCHIVE_BASE}.enc" > "SHA256SUMS_REMOTE_${TS}.txt")
echo "DONE: $ENC_FILE"
echo "PASS_FILE (move off-host to password manager): $PASS_FILE"
