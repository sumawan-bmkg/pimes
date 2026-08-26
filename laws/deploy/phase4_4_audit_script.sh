#!/bin/bash
# PHASE 4.4 — POST-T0 PROSPECTIVE SCIENTIFIC OBSERVATION AUDIT (READ-ONLY)
set -uo pipefail

echo "============================================================"
echo "PHASE 4.4 POST-T0 PROSPECTIVE AUDIT — RAW EVIDENCE COLLECTION"
echo "============================================================"

echo ""
echo "[[STEP 1 — SERVER HEALTH]]"
date -u -Is
date -Is
uptime
free -h
df -h / /opt /var 2>/dev/null || true

echo ""
echo "[[STEP 2 — SHADOW DAEMON]]"
systemctl status pimes-phase4-shadow.service --no-pager -l || true
systemctl show pimes-phase4-shadow.service \
  -p ActiveState \
  -p SubState \
  -p MainPID \
  -p NRestarts \
  -p ActiveEnterTimestamp || true

echo ""
echo "[[STEP 3, 4, 5, 6, 7, 8, 10, 12 — POSTGRESQL READ-ONLY QUERIES]]"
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

print("--- STEP 3: GOVERNANCE CLOCK ---")
q.execute("SELECT clock_type, prospective_start_utc, initialized_at FROM phase4_prospective_clock;")
for r in q.fetchall(): print(" ", r)

print("--- STEP 4: QUALIFICATION CLOCK ---")
q.execute("SELECT qualification_state, qualification_deadline_utc, completed_at_utc, governance_note FROM phase4_qualification_clock;")
for r in q.fetchall(): print(" ", r)

print("--- STEP 5: PRE-T0 SCIENTIFIC RECORDS (MUST BE 0) ---")
q.execute("SELECT COUNT(*) AS pre_t0_scientific FROM phase4_inference_telemetry WHERE ingestion_time_utc < '2026-08-18T05:25:29Z' AND data_class = 'LIVE_BMKG_PROSPECTIVE';")
print("  pre_t0_scientific =", q.fetchone()[0])

print("--- STEP 6: POST-T0 PROSPECTIVE RECORDS ---")
q.execute("SELECT COUNT(*), MIN(ingestion_time_utc), MAX(ingestion_time_utc) FROM phase4_inference_telemetry WHERE ingestion_time_utc >= '2026-08-18T05:25:29Z' AND data_class = 'LIVE_BMKG_PROSPECTIVE';")
r_post = q.fetchone()
print("  prospective_count =", r_post[0])
print("  first_prospective =", r_post[1])
print("  latest_prospective =", r_post[2])

print("--- STEP 7: RECORD DETAIL (IF ANY) ---")
q.execute("SELECT id, observation_time_utc, ingestion_time_utc, station, data_class, model_version, model_sha256, preprocessing_version, laws_probability, laws_level, warning_state, public_warning_state FROM phase4_inference_telemetry WHERE data_class = 'LIVE_BMKG_PROSPECTIVE' ORDER BY id ASC LIMIT 20;")
rows_det = q.fetchall()
if rows_det:
    for r in rows_det: print(" ", r)
else:
    print("  (no LIVE_BMKG_PROSPECTIVE records yet)")

print("--- STEP 8: DATA CONTINUITY & FRESHNESS ---")
q.execute("SELECT COUNT(*) AS total, MAX(ingestion_time_utc) AS latest FROM phase4_inference_telemetry;")
r_cont = q.fetchone()
print("  total_telemetry =", r_cont[0])
print("  latest_ingestion =", r_cont[1])

print("--- STEP 10: MODEL FREEZE (POST-T0 COMBINATIONS) ---")
q.execute("SELECT model_version, left(model_sha256,16), preprocessing_version, preprocessing_sha256, COUNT(*) FROM phase4_inference_telemetry WHERE ingestion_time_utc >= '2026-08-18T05:25:29Z' GROUP BY model_version, left(model_sha256,16), preprocessing_version, preprocessing_sha256;")
for r in q.fetchall(): print(" ", r)

print("--- STEP 12: PUBLIC WARNING STATE (POST-T0) ---")
q.execute("SELECT public_warning_state, COUNT(*) FROM phase4_inference_telemetry WHERE ingestion_time_utc >= '2026-08-18T05:25:29Z' GROUP BY public_warning_state;")
for r in q.fetchall(): print(" ", r)

print("--- ALL DATA_CLASS DISTRIBUTION ---")
q.execute("SELECT data_class, COUNT(*), MIN(ingestion_time_utc), MAX(ingestion_time_utc) FROM phase4_inference_telemetry GROUP BY data_class ORDER BY data_class;")
for r in q.fetchall(): print(" ", r)

c.close()
EOF

echo ""
echo "[[STEP 9 — HASH CHAIN / ACCEPTANCE GATE]]"
sudo -u laws /opt/pimes/venv/bin/python3 /opt/pimes/laws/validation/phase4_2_3_acceptance_gate.py 2>&1 | tail -25 || true

echo ""
echo "[[STEP 11 — THRESHOLD FREEZE]]"
cat /opt/pimes/laws/phase2_thresholds.json 2>/dev/null || true

echo ""
echo "============================================================"
echo "AUDIT SCRIPT COMPLETE"
echo "============================================================"
