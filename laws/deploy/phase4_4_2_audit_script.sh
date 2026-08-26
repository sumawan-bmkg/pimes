#!/bin/bash
# PHASE 4.4.2 — FIRST NATURAL PROSPECTIVE BATCH MONITORING & FORENSIC AUDIT (READ-ONLY)
set -uo pipefail

echo "============================================================"
echo "PHASE 4.4.2 — FIRST NATURAL PROSPECTIVE BATCH FORENSIC AUDIT"
echo "============================================================"

echo ""
echo "[[PHASE A — PRE-CHECK / SERVER CLOCK]]"
date -u -Is
date -Is

echo ""
echo "[[PHASE A2 — DAEMON STATUS]]"
systemctl show pimes-phase4-shadow.service \
  -p ActiveState \
  -p SubState \
  -p MainPID \
  -p NRestarts \
  -p ActiveEnterTimestamp || true

echo ""
echo "[[DB READ-ONLY QUERIES (PHASES B - L, M - S)]]"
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

print("--- B1: PROSPECTIVE CLOCK ---")
q.execute("SELECT clock_type, prospective_start_utc, initialized_at FROM phase4_prospective_clock;")
for r in q.fetchall(): print(" ", r)

print("--- B2: QUALIFICATION CLOCK ---")
q.execute("SELECT qualification_state, qualification_deadline_utc, completed_at_utc, evaluated_at_utc FROM phase4_qualification_clock;")
for r in q.fetchall(): print(" ", r)

print("--- C: CLASSIFICATION BASELINE / COUNTS ---")
q.execute("SELECT data_class, COUNT(*), MIN(ingestion_time_utc), MAX(ingestion_time_utc) FROM phase4_inference_telemetry GROUP BY data_class ORDER BY data_class;")
for r in q.fetchall(): print(" ", r)

print("--- D: T0 BOUNDARY TEST (PRE-T0 PROSPECTIVE COUNT MUST BE 0) ---")
q.execute("SELECT COUNT(*) FROM phase4_inference_telemetry WHERE ingestion_time_utc < '2026-08-18T05:25:29Z' AND data_class = 'LIVE_BMKG_PROSPECTIVE';")
pre_t0_count = q.fetchone()[0]
print("  pre_t0_prospective_count =", pre_t0_count)

print("--- E & F: PROSPECTIVE MONITORING COUNT ---")
q.execute("SELECT COUNT(*), MIN(ingestion_time_utc), MAX(ingestion_time_utc) FROM phase4_inference_telemetry WHERE data_class = 'LIVE_BMKG_PROSPECTIVE';")
r_prosp = q.fetchone()
print("  prospective_count =", r_prosp[0])
print("  first_prospective_ingestion =", r_prosp[1])
print("  latest_prospective_ingestion =", r_prosp[2])

print("--- H, I, Q, R, S: PROSPECTIVE RECORD DETAILS (IF ANY) ---")
q.execute("""
SELECT id, observation_time_utc, inference_time_utc, ingestion_time_utc, station,
       model_version, model_sha256, preprocessing_version, input_quality, sample_count,
       sampling_rate, missing_fraction, laws_probability, laws_level, stlaf_state,
       kp, dst, storm_status, network_status, model_state, warning_state,
       operational_eligibility, failure_code, public_warning_state, previous_hash, record_hash, data_class
FROM phase4_inference_telemetry
WHERE data_class = 'LIVE_BMKG_PROSPECTIVE'
ORDER BY id ASC LIMIT 20;
""")
rows_p = q.fetchall()
if rows_p:
    for r in rows_p: print(" ", r)
else:
    print("  (no LIVE_BMKG_PROSPECTIVE records found yet)")

print("--- J: MODEL FREEZE (POST-T0 RECORDS) ---")
q.execute("SELECT model_version, left(model_sha256,16), preprocessing_version, preprocessing_sha256, COUNT(*) FROM phase4_inference_telemetry WHERE ingestion_time_utc >= '2026-08-18T05:25:29Z' GROUP BY model_version, left(model_sha256,16), preprocessing_version, preprocessing_sha256;")
for r in q.fetchall(): print(" ", r)

print("--- L: PUBLIC WARNING STATE (POST-T0 RECORDS) ---")
q.execute("SELECT public_warning_state, COUNT(*) FROM phase4_inference_telemetry WHERE ingestion_time_utc >= '2026-08-18T05:25:29Z' GROUP BY public_warning_state;")
for r in q.fetchall(): print(" ", r)

print("--- R: STATION COVERAGE (PROSPECTIVE) ---")
q.execute("SELECT station, COUNT(*), MIN(ingestion_time_utc), MAX(ingestion_time_utc) FROM phase4_inference_telemetry WHERE data_class = 'LIVE_BMKG_PROSPECTIVE' GROUP BY station ORDER BY station;")
rows_stn = q.fetchall()
if rows_stn:
    for r in rows_stn: print(" ", r)
else:
    print("  (no prospective station coverage yet)")

c.close()
EOF

echo ""
echo "[[G: RECENT DAEMON JOURNAL LOG (LAST 30 MIN)]]"
sudo journalctl -u pimes-phase4-shadow.service --since "30 minutes ago" --no-pager -l | tail -20 || true

echo ""
echo "[[O & P: HASH CHAIN / INTEGRITY / EFFECTIVE VIEW AUDIT]]"
sudo -u laws /opt/pimes/venv/bin/python3 /opt/pimes/laws/validation/phase4_2_3_acceptance_gate.py 2>&1 | tail -25 || true

echo ""
echo "[[K: THRESHOLD CONFIG CHECK]]"
cat /opt/pimes/laws/phase2_thresholds.json 2>/dev/null || true

echo ""
echo "============================================================"
echo "AUDIT SCRIPT COMPLETE"
echo "============================================================"
