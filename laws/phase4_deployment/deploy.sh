#!/usr/bin/env bash
# =================================================================
# PHASE 4.1 — UBUNTU DEPLOYMENT ORCHESTRATOR
# =================================================================
# Executes the full 12-step deployment sequence with abort-on-fail.
#
# Usage:
#   sudo bash deploy.sh --env-file /etc/pimes/phase4.env
#
# Prerequisites:
#   - PRE_DEPLOYMENT_CHECKLIST.md completed (snapshot, role, env file)
#   - Package at /opt/pimes/laws/phase4_deployment/
#   - laws service account created
#   - PostgreSQL role + database created
# =================================================================
set -euo pipefail

# ── Parse args ────────────────────────────────────────────────────
ENV_FILE="/etc/pimes/phase4.env"
while [[ $# -gt 0 ]]; do
    case "$1" in
        --env-file) ENV_FILE="$2"; shift 2 ;;
        *) echo "Unknown arg: $1"; exit 1 ;;
    esac
done

if [[ ! -f "$ENV_FILE" ]]; then
    echo "FATAL: env file not found: $ENV_FILE"
    exit 1
fi

# Load env (mask password in output)
source <(grep -v PGPASSWORD "$ENV_FILE" | grep -v API_SECRET | grep -v '^#' | grep -v '^$')

DEPLOY_DIR="/opt/pimes/laws/phase4_deployment"
VALIDATION_DIR="${DEPLOY_DIR}/validation"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
PASS=0
FAIL=0
RESULTS=()

log()  { echo "[STEP] $(date -u +%H:%M:%SZ) $*"; }
pass() { echo "[PASS] $1"; PASS=$((PASS + 1)); RESULTS+=("PASS|$1|$2"); }
fail() { echo "[FAIL] $1: $2"; FAIL=$((FAIL + 1)); RESULTS+=("FAIL|$1|$2"); }
abort() { echo "[ABORT] $1: $2 — deployment stopped. NO BYPASS."; exit 1; }

# ── STEP 8: Acceptance Gate (runs ALL 24 tests) ──────────────────
echo ""
echo "================================================================"
echo "PHASE 4.1 — RUNNING 24 PRODUCTION ACCEPTANCE GATES"
echo "  env-file: $ENV_FILE"
echo "  deploy-dir: $DEPLOY_DIR"
echo "  timestamp: $STAMP"
echo "================================================================"
echo ""

cd /opt/pimes/laws

python3 "${VALIDATION_DIR}/production_acceptance_gate.py" --env-file "$ENV_FILE" --strict
GATE_EXIT=$?

if [[ $GATE_EXIT -ne 0 ]]; then
    abort "ACCEPTANCE_GATE" "24/24 NOT PASS on Ubuntu"
fi

# ── STEP 9: systemd ──────────────────────────────────────────────
log "STEP 9 — systemd enable + start"
if ! systemctl cat pimes-phase4-shadow.service > /dev/null 2>&1; then
    abort "SYSTEMD" "pimes-phase4-shadow.service not found"
fi

systemctl daemon-reload
systemctl enable pimes-phase4-shadow.service
systemctl start pimes-phase4-shadow.service
sleep 5

STATUS=$(systemctl is-active pimes-phase4-shadow.service 2>/dev/null || true)
if [[ "$STATUS" == "active" ]]; then
    pass "systemd_start" "service active"
else
    fail "systemd_start" "status=$STATUS"
    journalctl -u pimes-phase4-shadow.service -n 30 --no-pager
    abort "SYSTEMD" "daemon did not start"
fi

# ── STEP 10: First record verification ───────────────────────────
log "STEP 10 — First production record verification"
sleep 10  # wait for at least one inference cycle

FIRST_RECORD=$(PGPASSWORD=$(grep PGPASSWORD "$ENV_FILE" | cut -d= -f2-) \
  psql -h 127.0.0.1 -U "$PGUSER" -d "$PGDATABASE" -tAc \
  "SELECT observation_time_utc::text || '|' || inference_time_utc::text || '|' || ingestion_time_utc::text || '|' || warning_state || '|' || model_sha256 || '|' || public_warning_state
   FROM phase4_inference_telemetry ORDER BY id ASC LIMIT 1;" 2>/dev/null || echo "")

if [[ -z "$FIRST_RECORD" ]]; then
    fail "first_record" "no records yet (daemon may need more time)"
else
    IFS='|' read -r T_OBS T_INF T_ING WARN STATE SHA256 PUB_WARN <<< "$FIRST_RECORD"
    log "  T_obs=$T_OBS  T_inf=$T_INF  T_ing=$T_ING"
    log "  warning=$WARN  sha256=${SHA256:0:16}...  public=$PUB_WARN"

    if [[ "$PUB_WARN" != "DISABLED" ]]; then
        fail "public_warning" "expected DISABLED, got $PUB_WARN"
    else
        pass "public_warning_hard_disabled" "DISABLED"
    fi

    # Clock monotonicity: T_obs <= T_inf <= T_ing
    T_OBS_SEC=$(date -d "$T_OBS" +%s 2>/dev/null || echo 0)
    T_INF_SEC=$(date -d "$T_INF" +%s 2>/dev/null || echo 0)
    T_ING_SEC=$(date -d "$T_ING" +%s 2>/dev/null || echo 0)
    if [[ $T_OBS_SEC -le $T_INF_SEC && $T_INF_SEC -le $T_ING_SEC ]]; then
        pass "clock_monotonicity" "T_obs <= T_inf <= T_ing"
    else
        fail "clock_monotonicity" "T_obs=$T_OBS_SEC T_inf=$T_INF_SEC T_ing=$T_ING_SEC"
    fi
fi

# ── STEP 11: API endpoint audit ──────────────────────────────────
log "STEP 11 — API endpoint audit (11 read-only, issue-warning/publish-alert ABSENT)"
for ep in health provenance/latest integrity/status telemetry/latest laws/latest stlaf/latest network/status storm/status model/version metrics audit/latest; do
    HTTP_CODE=$(curl -s -o /dev/null -w '%{http_code}' "http://127.0.0.1:8501/phase4/$ep" 2>/dev/null || echo "000")
    if [[ "$HTTP_CODE" == "200" ]]; then
        pass "api_$ep" "200 OK"
    else
        fail "api_$ep" "HTTP $HTTP_CODE"
    fi
done

# Verify ABSENT
for bad_ep in issue-warning publish-alert; do
    HTTP_CODE=$(curl -s -o /dev/null -w '%{http_code}' -X POST "http://127.0.0.1:8501/phase4/$bad_ep" 2>/dev/null || echo "000")
    if [[ "$HTTP_CODE" == "404" || "$HTTP_CODE" == "405" || "$HTTP_CODE" == "000" ]]; then
        pass "api_absent_$bad_ep" "HTTP $HTTP_CODE (route absent)"
    else
        fail "api_absent_$bad_ep" "HTTP $HTTP_CODE (route EXISTS — VIOLATION)"
    fi
done

# ── STEP 12: Backup/restore drill ────────────────────────────────
log "STEP 12 — Backup/restore drill"
bash "${DEPLOY_DIR}/scripts/phase4_backup.sh" 2>&1 | tail -5
BACKUP_EXIT=$?
if [[ $BACKUP_EXIT -eq 0 ]]; then
    pass "backup" "pg_dump + SHA256 OK"
else
    fail "backup" "exit code $BACKUP_EXIT"
fi

bash "${DEPLOY_DIR}/scripts/phase4_restore.sh" 2>&1 | tail -5
RESTORE_EXIT=$?
if [[ $RESTORE_EXIT -eq 0 ]]; then
    pass "restore" "restore + integrity check OK"
else
    fail "restore" "exit code $RESTORE_EXIT"
fi

# ── FINAL SUMMARY ────────────────────────────────────────────────
echo ""
echo "================================================================"
echo "PHASE 4.1 — DEPLOYMENT SUMMARY"
echo "================================================================"
echo "Timestamp: $STAMP"
echo "PASS: $PASS   FAIL: $FAIL"

if [[ $FAIL -eq 0 ]]; then
    echo ""
    echo ">>> PHASE4_PRODUCTION_GO = TRUE"
    echo ">>> PROSPECTIVE SHADOW TELEMETRY ACTIVE"
    echo ">>> Public warning: HARD DISABLED"
    echo ""
    echo "Only records with observation_time_utc >= T0 count as prospective evidence."
    echo "No tuning permitted during prospective period (6-12 months)."
else
    echo ""
    echo ">>> PHASE4_PRODUCTION_GO = FALSE"
    echo ">>> BLOCKED — $FAIL gate(s) failed."
    echo ">>> No bypass. Fix root cause and re-run."
fi

echo ""
echo "Results:"
for r in "${RESULTS[@]}"; do
    IFS='|' read -r s n d <<< "$r"
    printf "  [%-8s] %s %s\n" "$s" "$n" "$d"
done

exit $FAIL
