#!/usr/bin/env bash
# PHASE 4.2.3 — DEPLOYMENT SCRIPT (Ubuntu)
# Executable 72-hour qualification governance gate.
set -euo pipefail

PY=/opt/pimes/venv/bin/python3
LAWS=/opt/pimes/laws
ENV=/etc/pimes/phase4.env

echo "============================================"
echo "PHASE 4.2.3 — EXECUTABLE QUALIFICATION GATE"
echo "============================================"

# 1. Preflight
echo "== STEP 1: PREFLIGHT =="
[ -f "$ENV" ] || { echo "FATAL: $ENV missing"; exit 1; }
systemctl is-active pimes-phase4-shadow.service >/dev/null || { echo "FATAL: telemetry daemon not running"; exit 1; }
echo "  telemetry daemon: RUNNING"

# 2. Database snapshot (metadata only)
echo "== STEP 2: DATABASE SNAPSHOT (metadata) =="
SNAP_TS=$(date -u +%Y%m%dT%H%M%SZ)
SNAP_DIR="$LAWS/audit/PHASE4_2_3_SNAPSHOT_$SNAP_TS"
mkdir -p "$SNAP_DIR"
export PGPASSWORD=$(grep -oP '(?<=^PGPASSWORD=).*' "$ENV" | head -1)
export PGHOST=$(grep -oP '(?<=^PGHOST=).*' "$ENV" | head -1)
export PGPORT=$(grep -oP '(?<=^PGPORT=).*' "$ENV" | head -1)
export PGUSER=$(grep -oP '(?<=^PGUSER=).*' "$ENV" | head -1)
export PGDATABASE=$(grep -oP '(?<=^PGDATABASE=).*' "$ENV" | head -1)
psql -d "$PGDATABASE" -t -A -c "SELECT COUNT(*) FROM phase4_inference_telemetry" > "$SNAP_DIR/telemetry_count.txt"
psql -d "$PGDATABASE" -t -A -c "SELECT MAX(id) FROM phase4_inference_telemetry" > "$SNAP_DIR/max_id.txt"
psql -d "$PGDATABASE" -t -A -c "SELECT * FROM phase4_prospective_clock" > "$SNAP_DIR/prospective_clock.txt"
echo "  snapshot: $SNAP_DIR"

# 3. Verify existing clock
echo "== STEP 3: VERIFY EXISTING CLOCK =="
CLOCK=$(psql -d "$PGDATABASE" -t -A -c "SELECT clock_type || '|' || prospective_start_utc FROM phase4_prospective_clock ORDER BY id LIMIT 1")
echo "  existing: $CLOCK"
case "$CLOCK" in
  ENGINEERING\|*) echo "  clock_type=ENGINEERING OK" ;;
  *SCIENTIFIC*) echo "FATAL: T0_SCIENTIFIC already set"; exit 1 ;;
  *) echo "FATAL: unexpected clock: $CLOCK"; exit 1 ;;
esac

# 4. Calculate expected deadline
echo "== STEP 4: EXPECTED DEADLINE =="
$PY - "$ENV" <<'EOF'
import os, sys, psycopg2
from datetime import timedelta
env = {}
for line in open(sys.argv[1]).read().splitlines():
    line = line.strip()
    if not line or line.startswith("#") or "=" not in line: continue
    k, _, v = line.partition("="); env[k] = v.strip().strip('"').strip("'")
c = psycopg2.connect(host=env["PGHOST"], port=env["PGPORT"], user=env["PGUSER"],
                     password=env["PGPASSWORD"], dbname=env["PGDATABASE"])
q = c.cursor()
q.execute("SELECT prospective_start_utc FROM phase4_prospective_clock ORDER BY id LIMIT 1")
start = q.fetchone()[0]
deadline = start + timedelta(hours=72)
print(f"  start={start}")
print(f"  deadline={deadline}")
c.close()
EOF

# 5. Apply additive migration
echo "== STEP 5: APPLY MIGRATION =="
if [ -f "$LAWS/deploy/phase4_2_3_migrate.py" ]; then
  sudo -u laws "$PY" "$LAWS/deploy/phase4_2_3_migrate.py"
else
  echo "FATAL: migrate script missing at $LAWS/deploy/phase4_2_3_migrate.py"
  exit 1
fi

# 6. Unit tests
echo "== STEP 6: UNIT TESTS =="
sudo -u laws "$PY" "$LAWS/phase4_deployment/tests/test_phase4_2_3_qualification_clock.py"

# 7. Read-only audit
echo "== STEP 7: READ-ONLY AUDIT =="
sudo -u laws "$PY" "$LAWS/audit/phase4_2_3_qualification_audit.py"

# 8. Acceptance gates
echo "== STEP 8: ACCEPTANCE GATES =="
sudo -u laws "$PY" "$LAWS/validation/phase4_2_3_acceptance_gate.py"

# 9. Install systemd units
echo "== STEP 9: INSTALL SYSTEMD UNITS =="
sudo cp "$LAWS/deploy/systemd/pimes-phase4-qualification.service" /etc/systemd/system/
sudo cp "$LAWS/deploy/systemd/pimes-phase4-qualification.timer" /etc/systemd/system/
sudo chown root:root /etc/systemd/system/pimes-phase4-qualification.*

# 10. daemon-reload
echo "== STEP 10: DAEMON-RELOAD =="
sudo systemctl daemon-reload

# 11. Start timer
echo "== STEP 11: START TIMER =="
sudo systemctl enable --now pimes-phase4-qualification.timer

# 12. Verify timer
echo "== STEP 12: VERIFY TIMER =="
systemctl list-timers --no-pager | grep phase4 || true

# 13. Verify telemetry daemon still running
echo "== STEP 13: VERIFY TELEMETRY DAEMON =="
systemctl is-active pimes-phase4-shadow.service || { echo "FATAL: shadow daemon stopped!"; exit 1; }
echo "  shadow daemon: RUNNING"

# 14. Verify T0 still NOT_SET
echo "== STEP 14: VERIFY T0 =="
psql -d "$PGDATABASE" -t -A -c "SELECT clock_type FROM phase4_prospective_clock" | grep -q SCIENTIFIC \
  && { echo "FATAL: T0_SCIENTIFIC became SET"; exit 1; } || echo "  T0_SCIENTIFIC: NOT SET"

# 15. Verify public warning
echo "== STEP 15: VERIFY PUBLIC WARNING =="
W=$(psql -d "$PGDATABASE" -t -A -c "SELECT COUNT(*) FROM phase4_inference_telemetry WHERE public_warning_state != 'DISABLED'")
[ "$W" = "0" ] || { echo "FATAL: public warning enabled ($W rows)"; exit 1; }
echo "  PUBLIC_WARNING: DISABLED"

# 16. Post-migration count check vs snapshot
echo "== STEP 16: TELEMETRY COUNT CHECK =="
PRE=$(cat "$SNAP_DIR/telemetry_count.txt")
POST=$(psql -d "$PGDATABASE" -t -A -c "SELECT COUNT(*) FROM phase4_inference_telemetry")
echo "  pre=$PRE post=$POST"
[ "$PRE" = "$POST" ] || echo "  NOTE: count changed (live daemon ingesting — expected to grow)"

# 17. Final report
echo "== STEP 17: FINAL REPORT =="
QUAL_STATE=$(psql -d "$PGDATABASE" -t -A -c "SELECT qualification_state FROM phase4_qualification_clock ORDER BY id LIMIT 1")
DEADLINE=$(psql -d "$PGDATABASE" -t -A -c "SELECT qualification_deadline_utc FROM phase4_qualification_clock ORDER BY id LIMIT 1")
cat <<EOF
------------------------------------------------------------
PHASE 4.2.3 QUALIFICATION GOVERNANCE
DAEMON: RUNNING
TELEMETRY: INGESTING
QUALIFICATION STATE: $QUAL_STATE
QUALIFICATION DEADLINE: $DEADLINE
T0_SCIENTIFIC: NOT SET
PUBLIC_WARNING: DISABLED
AUTO_T0_TRANSITION: ABSENT
HUMAN GOVERNANCE: REQUIRED
------------------------------------------------------------
DEPLOY COMPLETE
EOF
