#!/bin/bash
# PHASE 4.4.1 — FIRST PROSPECTIVE BATCH VERIFICATION (READ-ONLY)
set -uo pipefail

echo "============================================================"
echo "PHASE 4.4.1 — FIRST PROSPECTIVE BATCH VERIFICATION"
echo "============================================================"

echo ""
echo "[[STEP 1 — SERVER CLOCK]]"
date -u -Is
date -Is

echo ""
echo "[[STEP 2 — DAEMON STATUS]]"
systemctl show pimes-phase4-shadow.service \
  -p ActiveState \
  -p SubState \
  -p MainPID \
  -p NRestarts \
  -p ActiveEnterTimestamp || true

echo ""
echo "[[DB READ-ONLY QUERIES (STEPS 3 - 8, 11 - 13)]]"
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

print("--- STEP 3: PROSPECTIVE CLOCK ---")
q.execute("SELECT clock_type, prospective_start_utc FROM phase4_prospective_clock;")
for r in q.fetchall(): print(" ", r)

print("--- STEP 4: PRE-T0 SCIENTIFIC BOUNDARY CHECK ---")
q.execute("SELECT COUNT(*) FROM phase4_inference_telemetry WHERE ingestion_time_utc < '2026-08-18T05:25:29Z' AND data_class = 'LIVE_BMKG_PROSPECTIVE';")
pre_t0_count = q.fetchone()[0]
print("  pre_t0_prospective_count =", pre_t0_count)

print("--- STEP 5: PROSPECTIVE COUNT ---")
q.execute("SELECT COUNT(*), MIN(ingestion_time_utc), MAX(ingestion_time_utc) FROM phase4_inference_telemetry WHERE data_class = 'LIVE_BMKG_PROSPECTIVE';")
r_prosp = q.fetchone()
print("  prospective_count =", r_prosp[0])
print("  first_ingestion =", r_prosp[1])
print("  latest_ingestion =", r_prosp[2])

print("--- STEP 6: DATA CLASS DISTRIBUTION ---")
q.execute("SELECT data_class, COUNT(*), MIN(ingestion_time_utc), MAX(ingestion_time_utc) FROM phase4_inference_telemetry GROUP BY data_class ORDER BY data_class;")
for r in q.fetchall(): print(" ", r)

print("--- STEP 7 & 13: PROSPECTIVE RECORD DETAILS (IF ANY) ---")
q.execute("SELECT id, observation_time_utc, inference_time_utc, ingestion_time_utc, station, data_class, model_version, model_sha256, preprocessing_version, laws_probability, laws_level, warning_state, public_warning_state FROM phase4_inference_telemetry WHERE data_class = 'LIVE_BMKG_PROSPECTIVE' ORDER BY id ASC LIMIT 10;")
rows_p = q.fetchall()
if rows_p:
    for r in rows_p: print(" ", r)
else:
    print("  (no LIVE_BMKG_PROSPECTIVE records found yet)")

print("--- STEP 11: MODEL FREEZE (POST-T0 RECORDS) ---")
q.execute("SELECT model_version, left(model_sha256,16), preprocessing_version, COUNT(*) FROM phase4_inference_telemetry WHERE ingestion_time_utc >= '2026-08-18T05:25:29Z' GROUP BY model_version, left(model_sha256,16), preprocessing_version;")
for r in q.fetchall(): print(" ", r)

print("--- STEP 12: PUBLIC WARNING STATE (POST-T0 RECORDS) ---")
q.execute("SELECT public_warning_state, COUNT(*) FROM phase4_inference_telemetry WHERE ingestion_time_utc >= '2026-08-18T05:25:29Z' GROUP BY public_warning_state;")
for r in q.fetchall(): print(" ", r)

c.close()
EOF

echo ""
echo "[[STEP 10 — HASH CHAIN / INTEGRITY AUDIT]]"
sudo -u laws /opt/pimes/venv/bin/python3 /opt/pimes/laws/validation/phase4_2_3_acceptance_gate.py 2>&1 | tail -25 || true

echo ""
echo "[[THRESHOLD CHECK]]"
cat /opt/pimes/laws/phase2_thresholds.json 2>/dev/null || true

echo ""
echo "============================================================"
echo "AUDIT SCRIPT COMPLETE"
echo "============================================================"
