#!/bin/bash
# PHASE 4.2.3 — FINAL READ-ONLY POST-DEPLOYMENT VERIFICATION
# Absolute read-only. No changes to DB, daemon, timer, T0, ledger, telemetry.
set -uo pipefail

echo "########## 1. SHADOW DAEMON ##########"
systemctl is-active pimes-phase4-shadow.service
systemctl is-enabled pimes-phase4-shadow.service
systemctl show pimes-phase4-shadow.service -p ActiveState -p SubState -p MainPID -p ActiveEnterTimestamp -p NRestarts -p MemoryCurrent -p CPUUsageNS 2>/dev/null

echo ""
echo "########## 2. QUALIFICATION TIMER ##########"
systemctl is-active pimes-phase4-qualification.timer
systemctl is-enabled pimes-phase4-qualification.timer
systemctl list-timers --all --no-pager | grep phase4 || echo "no phase4 timer in list"

echo ""
echo "########## 3. QUALIFICATION SERVICE (oneshot) ##########"
systemctl show pimes-phase4-qualification.service -p Result -p ExecMainStatus -p ExecMainCode -p ActiveEnterTimestamp 2>/dev/null
journalctl -u pimes-phase4-qualification.service --since "2 hours ago" --no-pager 2>/dev/null | tail -20 || echo "no journal entries yet"

echo ""
echo "########## 5. SERVER TIME ##########"
date -u -Is
date -Is
timedatectl 2>/dev/null | head -6 || true

echo ""
echo "########## DB CHECKS (python) ##########"
sudo -u laws /opt/pimes/venv/bin/python3 - <<'EOF'
import json, sys
from datetime import datetime, timedelta, timezone
import psycopg2

env = {}
for line in open("/etc/pimes/phase4.env").read().splitlines():
    line = line.strip()
    if not line or line.startswith("#") or "=" not in line: continue
    k, _, v = line.partition("=")
    env[k.strip()] = v.strip().strip('"').strip("'")

c = psycopg2.connect(host=env["PGHOST"], port=env["PGPORT"], user=env["PGUSER"],
                     password=env["PGPASSWORD"], dbname=env["PGDATABASE"])
c.autocommit = True
q = c.cursor()
q.execute("SET TIME ZONE 'UTC'")

def q1(sql, *a):
    q.execute(sql, a)
    return q.fetchall()

print("--- 4. QUALIFICATION CLOCK ROW (phase4_qualification_clock) ---")
rows = q1("SELECT clock_type, prospective_start_utc, qualification_duration_hours, "
          "qualification_deadline_utc, qualification_state, created_at_utc, "
          "completed_at_utc, evaluated_at_utc FROM phase4_qualification_clock ORDER BY id")
for r in rows:
    print("ROW:", r)

print("--- 4b. existing prospective clock (phase4_prospective_clock) ---")
for r in q1("SELECT id, clock_type, prospective_start_utc, model_sha256_at_start FROM phase4_prospective_clock ORDER BY id"):
    print("PROSP:", r)

print("--- 4c. deadline math proof ---")
dead = q1("SELECT qualification_deadline_utc = (prospective_start_utc + interval '72 hours') "
          "FROM phase4_qualification_clock ORDER BY id LIMIT 1")
print("deadline == start+72h:", dead)

# 7. Telemetry snapshot 1
r1 = q1("SELECT COUNT(*), MAX(id), MAX(ingestion_time_utc) FROM phase4_inference_telemetry")
print("--- 7a. TELEMETRY SNAP1 (now, count,max_id,max_ingest) =", r1)
# Note: doc says phase4_immutable_telemetry_log; actual is phase4_inference_telemetry

import time
print("--- waiting 90s for second snapshot ---", flush=True)
time.sleep(90)

r2 = q1("SELECT COUNT(*), MAX(id), MAX(ingestion_time_utc) FROM phase4_inference_telemetry")
print("--- 7b. TELEMETRY SNAP2 =", r2)
grew = r2[0][1] > r1[0][1] and r2[0][2] > r1[0][2]
print("--- 7c. TELEMETRY_PROLIFERATION:", "PASS (max_id advanced)" if grew else "NO_GROWTH")

# 9. Correction ledger
cc = q1("SELECT COUNT(*) FROM phase4_classification_corrections")
print("--- 9. CORRECTION_COUNT:", cc, "(expected 10)")

# 10. Effective view
ec = q1("SELECT COUNT(*) FROM v_phase4_effective_telemetry")
tc = q1("SELECT COUNT(*) FROM phase4_inference_telemetry")
print("--- 10. EFFECTIVE_VIEW_COUNT:", ec, "TELEMETRY_COUNT:", tc, "MATCH:", ec == tc)
dups = q1("SELECT COUNT(*) FROM (SELECT id FROM v_phase4_effective_telemetry GROUP BY id HAVING COUNT(*)>1) x")
print("--- 10b. DUPLICATE_IDS:", dups)

# 6. Elapsed time
now_utc = datetime.now(timezone.utc)
q.execute("SELECT prospective_start_utc, qualification_deadline_utc FROM phase4_qualification_clock ORDER BY id LIMIT 1")
s, d = q.fetchone()
elapsed = now_utc - s
remaining = d - now_utc
print("--- 6. ELAPSED: START_UTC=%s NOW_UTC=%s DEADLINE_UTC=%s" % (s.isoformat(), now_utc.isoformat(), d.isoformat()))
print("--- 6b. ELAPSED_HOURS=%.3f REMAINING_HOURS=%.3f" % (elapsed.total_seconds()/3600, remaining.total_seconds()/3600))
print("--- 6c. STATE:", "QUALIFICATION_RUNNING" if now_utc < d else "QUALIFICATION_COMPLETE")

# 11. T0 search
print("--- 11. T0 SEARCH ---")
print("clock_types:", q1("SELECT clock_type FROM phase4_prospective_clock"))
print("qual states:", q1("SELECT DISTINCT qualification_state FROM phase4_qualification_clock"))

# 12. Public warning
w = q1("SELECT COUNT(*) FROM phase4_inference_telemetry WHERE public_warning_state != 'DISABLED'")
print("--- 12. NON_DISABLED_WARNINGS:", w)

# 14. Historical immutability baseline (ids)
print("--- 14. MIN_ID:", q1("SELECT MIN(id), COUNT(*) FROM phase4_inference_telemetry"))
print("--- 14b. corrections IDs:", q1("SELECT COUNT(DISTINCT record_id) FROM phase4_classification_corrections"))

# 17. Timezone reconciliation
print("--- 17. TZ_RECON: start WIB:", s.astimezone(timezone(timedelta(hours=7))).isoformat())
print("--- 17b. TZ_RECON: deadline WIB:", d.astimezone(timezone(timedelta(hours=7))).isoformat())
print("--- 17c. TZ_RECON: deadline +08:", d.astimezone(timezone(timedelta(hours=8))).isoformat())
print("--- 17d. NOTE: authoritative DB value used; NOT 20:22 unless DB says so")

c.close()
EOF

echo ""
echo "########## 16. SHADOW DAEMON JOURNAL (30 min) ##########"
journalctl -u pimes-phase4-shadow.service --since "30 minutes ago" --no-pager 2>/dev/null | tail -15 || echo "no journal"

echo ""
echo "DONE"
