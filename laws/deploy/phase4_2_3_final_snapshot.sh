#!/bin/bash
# PHASE 4.2.3 — FINAL POST-DEADLINE READ-ONLY INTEGRITY SNAPSHOT (12 POINTS)
# Triggered at 2026-08-18T04:21:43Z, deadline 2026-08-18T04:12:56.747677Z passed.
set -uo pipefail

echo "[[POINT 2/3/5/6/7/8/10/11: DB SNAPSHOT]]"
sudo -u laws /opt/pimes/venv/bin/python3 - <<'EOF'
import json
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
c.autocommit = True
q = c.cursor()
q.execute("SET TIME ZONE 'UTC'")

print("--- POINT 1/2: QUALIFICATION CLOCK ---")
q.execute("SELECT qualification_state, prospective_start_utc, qualification_deadline_utc, "
          "completed_at_utc, evaluated_at_utc FROM phase4_qualification_clock ORDER BY id LIMIT 1")
r = q.fetchone()
print("  state=%s start=%s deadline=%s completed=%s evaluated=%s" % r)
now = datetime.now(timezone.utc)
print("  NOW_UTC=%s" % now.isoformat())
print("  DEADLINE_PASSED:", now >= r[2])

print("--- POINT 3: TELEMETRY (count, max_id, latest ingest) ---")
q.execute("SELECT COUNT(*), MAX(id), MAX(ingestion_time_utc) FROM phase4_inference_telemetry")
print("  ", q.fetchone())
q.execute("SELECT id, station, observation_time_utc FROM phase4_inference_telemetry ORDER BY id DESC LIMIT 3")
for x in q.fetchall(): print("  last:", x)

print("--- POINT 6: CORRECTION LEDGER ---")
q.execute("SELECT COUNT(*), COUNT(DISTINCT record_id) FROM phase4_classification_corrections")
print("  ", q.fetchone())

print("--- POINT 7: EFFECTIVE VIEW ---")
tc = q.execute("SELECT COUNT(*) FROM phase4_inference_telemetry") or q.fetchone()[0]
q.execute("SELECT COUNT(*) FROM phase4_inference_telemetry"); tc = q.fetchone()[0]
q.execute("SELECT COUNT(*) FROM v_phase4_effective_telemetry"); ec = q.fetchone()[0]
q.execute("SELECT COUNT(*) FROM (SELECT id FROM v_phase4_effective_telemetry GROUP BY id HAVING COUNT(*)>1) x")
dups = q.fetchone()[0]
print("  telemetry=%s effective=%s match=%s dups=%s" % (tc, ec, tc == ec, dups))

print("--- POINT 8/9: MODEL + THRESHOLDS ---")
q.execute("SELECT left(model_sha256_at_start,16) FROM phase4_prospective_clock ORDER BY id LIMIT 1")
print("  model_sha prefix:", q.fetchone()[0])
q.execute("SELECT COUNT(*) FROM phase4_inference_telemetry WHERE model_sha256 IS NOT NULL AND left(model_sha256,16) != left((SELECT model_sha256_at_start FROM phase4_prospective_clock ORDER BY id LIMIT 1),16)")
print("  model_sha mismatches:", q.fetchone()[0])
import json as _j
try:
    t = _j.load(open("/opt/pimes/laws/phase2_thresholds.json"))
    print("  thresholds:", t.get("thresholds"))
except Exception as e:
    print("  thresholds ERR:", e)

print("--- POINT 10: T0 ---")
q.execute("SELECT clock_type FROM phase4_prospective_clock ORDER BY id")
print("  clock_types:", q.fetchall())
q.execute("SELECT DISTINCT qualification_state FROM phase4_qualification_clock")
print("  qual states:", q.fetchall())

print("--- POINT 11: PUBLIC WARNING ---")
q.execute("SELECT COUNT(*) FROM phase4_inference_telemetry WHERE public_warning_state != 'DISABLED'")
print("  non-disabled warnings:", q.fetchone()[0])

print("--- POINT 12: HISTORICAL IMMUTABILITY ---")
q.execute("SELECT MIN(id), COUNT(*) FROM phase4_inference_telemetry")
print("  min_id/count:", q.fetchone())
c.close()
EOF

echo ""
echo "[[POINT 4: DAEMON NRestarts]]"
systemctl show pimes-phase4-shadow.service -p NRestarts -p MainPID -p ActiveState -p ActiveEnterTimestamp

echo ""
echo "[[POINT 5: ACCEPTANCE GATE (hash chain Q11 + all)]]"
sudo -u laws /opt/pimes/venv/bin/python3 /opt/pimes/laws/validation/phase4_2_3_acceptance_gate.py 2>&1 | tail -25

echo ""
echo "[[QUALIFICATION SERVICE LATEST RUN]]"
journalctl -u pimes-phase4-qualification.service --since "1 hour ago" --no-pager 2>/dev/null | tail -12

echo "[[DONE]]"
