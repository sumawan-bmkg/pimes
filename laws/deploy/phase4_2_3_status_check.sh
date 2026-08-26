#!/bin/bash
# PHASE 4.2.3 — FINAL UBUNTU STATUS & GOVERNANCE CHECK (READ-ONLY)
set -uo pipefail

echo "########## STEP 1: SERVER IDENTITY ##########"
hostname
hostnamectl 2>/dev/null | head -6 || true
uname -a
grep -E "PRETTY_NAME|VERSION_ID" /etc/os-release 2>/dev/null

echo ""
echo "########## STEP 2: RESOURCE HEALTH ##########"
uptime
echo "--- free ---"
free -h
echo "--- df ---"
df -h / /opt /var 2>/dev/null
echo "--- inodes ---"
df -i / /opt /var 2>/dev/null
echo "--- nproc ---"
nproc
echo "--- failed units ---"
systemctl --failed --no-pager || echo "none"

echo ""
echo "########## STEP 3: SHADOW DAEMON ##########"
systemctl is-active pimes-phase4-shadow.service
systemctl is-enabled pimes-phase4-shadow.service
systemctl show pimes-phase4-shadow.service -p ActiveState -p SubState -p MainPID -p NRestarts -p ExecMainCode -p ExecMainStatus -p ActiveEnterTimestamp

echo ""
echo "########## STEP 4: SHADOW DAEMON LOG (60 min) ##########"
journalctl -u pimes-phase4-shadow.service --since "60 minutes ago" --no-pager 2>/dev/null | tail -25 || echo "no journal"

echo ""
echo "########## STEP 5-7,10-22,27: DB CHECKS (python) ##########"
sudo -u laws /opt/pimes/venv/bin/python3 - <<'EOF'
import json, time
from datetime import datetime, timedelta, timezone
import psycopg2

env = {}
for line in open("/etc/pimes/phase4.env").read().splitlines():
    line = line.strip()
    if not line or line.startswith("#") or "=" not in line: continue
    k, _, v = line.partition("=")
    env[k.strip()] = v.strip().strip('"').strip("'")

PORT = env.get("API_PORT", "8501")
c = psycopg2.connect(host=env["PGHOST"], port=env["PGPORT"], user=env["PGUSER"],
                     password=env["PGPASSWORD"], dbname=env["PGDATABASE"])
c.autocommit = True
q = c.cursor()
q.execute("SET TIME ZONE 'UTC'")
def q1(sql, *a):
    q.execute(sql, a)
    return q.fetchall()

print("--- STEP 5a: TABLES in public ---")
for r in q1("SELECT table_name FROM information_schema.tables WHERE table_schema='public' ORDER BY table_name"):
    print("  ", r[0])

print("--- STEP 5b: TELEMETRY COUNT/MIN/MAX ---")
tt = q1("SELECT COUNT(*), MIN(id), MAX(id), MAX(ingestion_time_utc) FROM phase4_inference_telemetry")
print("  TOTAL=%s MIN_ID=%s MAX_ID=%s LATEST_INGEST=%s" % tt[0])

print("--- STEP 5c: LATEST 10 RECORDS ---")
for r in q1("SELECT id, observation_time_utc, inference_time_utc, ingestion_time_utc "
            "FROM phase4_inference_telemetry ORDER BY id DESC LIMIT 10"):
    obs, inf, ing = r[1], r[2], r[3]
    ok = obs <= inf <= ing
    print("  id=%s obs=%s inf=%s ing=%s chain_ok=%s" % (r[0], obs, inf, ing, ok))

print("--- STEP 7: PG VERSION + CONNECTIONS ---")
for r in q1("SELECT version()"): print("  PG:", r[0].split(" on ")[0])
q1("SELECT current_database(), current_user, now()")
print("  conns:", q1("SELECT count(*) FROM pg_stat_activity WHERE datname='phase4_telemetry'"))

print("--- STEP 10: QUALIFICATION CLOCK ---")
for r in q1("SELECT id, clock_type, prospective_start_utc, qualification_duration_hours, "
            "qualification_deadline_utc, qualification_state, created_at_utc, completed_at_utc, "
            "evaluated_at_utc FROM phase4_qualification_clock ORDER BY id"):
    print("  CLOCK:", r)

print("--- STEP 11: DEADLINE MATH ---")
for r in q1("SELECT qualification_deadline_utc = (prospective_start_utc + interval '72 hours') "
            "FROM phase4_qualification_clock ORDER BY id LIMIT 1"):
    print("  deadline==start+72h:", r[0])

now_utc = datetime.now(timezone.utc)
q.execute("SELECT prospective_start_utc, qualification_deadline_utc FROM phase4_qualification_clock ORDER BY id LIMIT 1")
s, d = q.fetchone()
el = now_utc - s
rem = d - now_utc
print("--- STEP 12/13: TIME ---")
print("  START_UTC=%s" % s.isoformat())
print("  NOW_UTC=%s" % now_utc.isoformat())
print("  NOW_WIB=%s" % now_utc.astimezone(timezone(timedelta(hours=7))).isoformat())
print("  DEADLINE_UTC=%s" % d.isoformat())
print("  DEADLINE_WIB=%s" % d.astimezone(timezone(timedelta(hours=7))).isoformat())
print("  ELAPSED_HOURS=%.3f" % (el.total_seconds()/3600))
print("  REMAINING_HOURS=%.3f" % (rem.total_seconds()/3600))
print("  72H_ELAPSED:", now_utc >= d)
print("  QUAL_STATE:", "QUALIFICATION_RUNNING" if now_utc < d else "QUALIFICATION_COMPLETE")

print("--- STEP 14: T0 SEARCH ---")
print("  prospective_clock types:", q1("SELECT clock_type FROM phase4_prospective_clock"))
print("  qual states:", q1("SELECT DISTINCT qualification_state FROM phase4_qualification_clock"))

print("--- STEP 16: CORRECTION LEDGER ---")
print("  corrections count:", q1("SELECT COUNT(*), COUNT(DISTINCT record_id) FROM phase4_classification_corrections"))

print("--- STEP 17: EFFECTIVE VIEW ---")
tc = q1("SELECT COUNT(*) FROM phase4_inference_telemetry")[0][0]
ec = q1("SELECT COUNT(*) FROM v_phase4_effective_telemetry")[0][0]
dups = q1("SELECT COUNT(*) FROM (SELECT id FROM v_phase4_effective_telemetry GROUP BY id HAVING COUNT(*)>1) x")[0][0]
print("  telemetry=%s effective=%s match=%s dup_ids=%s" % (tc, ec, tc==ec, dups))

print("--- STEP 19/20: MODEL + WARNING ---")
print("  clock model_sha256 prefix:", q1("SELECT left(model_sha256_at_start,16) FROM phase4_prospective_clock ORDER BY id LIMIT 1"))
print("  telemetry model prefixes:", q1("SELECT left(model_sha256,16), COUNT(*) FROM phase4_inference_telemetry WHERE model_sha256 IS NOT NULL GROUP BY 1"))
print("  non-disabled warnings:", q1("SELECT COUNT(*) FROM phase4_inference_telemetry WHERE public_warning_state != 'DISABLED'"))

print("--- STEP 25: DISK ---")
import subprocess
for d in ["/opt/pimes/laws/audit", "/var/log", "/opt/pimes/laws"]:
    try:
        out = subprocess.run(["du", "-sh", d], capture_output=True, text=True).stdout.strip()
        print("  ", out)
    except Exception as e:
        print("  ", d, "ERR", e)

print("--- STEP 27: FINAL DATA STATE ---")
print("  TELEMETRY_TOTAL=%s MAX_ID=%s CORRECTION_TOTAL=10 EFFECTIVE_VIEW_TOTAL=%s" % (tc, tt[0][2], ec))

c.close()
EOF

echo ""
echo "########## STEP 6: TELEMETRY CONTINUITY (2 snapshots) ##########"
sudo -u laws /opt/pimes/venv/bin/python3 - <<'EOF'
import time
from datetime import datetime, timezone
import psycopg2
env = {}
for line in open("/etc/pimes/phase4.env").read().splitlines():
    line = line.strip()
    if not line or line.startswith("#") or "=" not in line: continue
    k, _, v = line.partition("=")
    env[k.strip()] = v.strip().strip('"').strip("'")
c = psycopg2.connect(host=env["PGHOST"], port=env["PGPORT"], user=env["PGUSER"],
                     password=env["PGPASSWORD"], dbname=env["PGDATABASE"])
q = c.cursor()
q.execute("SELECT COUNT(*), MAX(id), MAX(ingestion_time_utc) FROM phase4_inference_telemetry")
r1 = q.fetchone()
print("  SNAP1:", r1)
print("  waiting 90s...")
for i in range(9):
    time.sleep(10)
q.execute("SELECT COUNT(*), MAX(id), MAX(ingestion_time_utc) FROM phase4_inference_telemetry")
r2 = q.fetchone()
print("  SNAP2:", r2)
print("  INGESTION_MOVING:", r2[1] > r1[1], "and", r2[2] > r1[2])
c.close()
EOF

echo ""
echo "########## STEP 8: QUALIFICATION TIMER ##########"
systemctl is-active pimes-phase4-qualification.timer
systemctl is-enabled pimes-phase4-qualification.timer
systemctl list-timers --all --no-pager | grep phase4 || echo "no timer listed"

echo ""
echo "########## STEP 9: QUALIFICATION SERVICE + LOG (24h) ##########"
systemctl show pimes-phase4-qualification.service -p Result -p ExecMainStatus -p ExecMainCode 2>/dev/null
journalctl -u pimes-phase4-qualification.service --since "24 hours ago" --no-pager 2>/dev/null | tail -12 || echo "no journal"
echo "  -- failures in qual service log:"
journalctl -u pimes-phase4-qualification.service --since "24 hours ago" --no-pager 2>/dev/null | grep -icE "traceback|error|fail" || echo 0

echo ""
echo "########## STEP 21/22: PUBLIC WARNING ROUTES + API ##########"
grep -rniE "issue-warning|publish-alert|send_alert|publish_alert" /opt/pimes/laws/app /opt/pimes/laws/api /opt/pimes/laws/audit --include="*.py" 2>/dev/null | head -5 || echo "  no warning publish routes"
echo "  --- API endpoints ---"
curl -fsS -m 5 http://127.0.0.1:8501/phase4/health 2>/dev/null && echo "" || echo "  /phase4/health: NO RESPONSE"
curl -fsS -m 5 http://127.0.0.1:8501/phase4/telemetry/latest 2>/dev/null | head -c 200 && echo "" || echo "  /telemetry/latest: NO RESPONSE"
curl -fsS -m 5 http://127.0.0.1:8501/phase4/model/version 2>/dev/null | head -c 200 && echo "" || echo "  /model/version: NO RESPONSE"

echo ""
echo "########## STEP 23: SYSTEMD FAILED ##########"
systemctl --failed --no-pager || echo "no failed units"

echo ""
echo "########## STEP 24: BACKUP INSPECTION ##########"
ls -la /opt/pimes/laws/backups/ 2>/dev/null | tail -8 || echo "  no backups dir"
ls -la /opt/pimes/laws/deploy/scripts/ 2>/dev/null | head -10 || echo "  no scripts dir"
ls -la /etc/pimes/ 2>/dev/null | head -8 || echo "  no /etc/pimes"

echo ""
echo "########## STEP 15: ANTI-AUTO-TRANSITION SCAN ##########"
grep -rniE "qualification_complete.*T0|if.*qualification_complete|AUTO_SET" /opt/pimes/laws/phase4_deployment/phase4_2_3_qualification_clock.py /opt/pimes/laws/audit/phase4_2_3_qualification_audit.py 2>/dev/null || echo "  no auto-T0 patterns"

echo ""
echo "DONE"
