#!/bin/bash
# PHASE 4.4.4 — FIRST NATURAL PROSPECTIVE BATCH FORENSIC AUDIT (READ-ONLY)
set -uo pipefail

echo "============================================================"
echo "PHASE 4.4.4 — NATURAL PROSPECTIVE BATCH FORENSIC AUDIT"
echo "============================================================"

echo ""
echo "[[PHASE 1 — BASELINE CAPTURE / SERVER CLOCK & DAEMON]]"
date -u -Is
date -Is
systemctl show pimes-phase4-shadow.service \
  -p ActiveState \
  -p SubState \
  -p MainPID \
  -p NRestarts \
  -p ActiveEnterTimestamp || true

echo ""
echo "[[DB READ-ONLY QUERIES (PHASES 2 - 17, 19)]]"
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

print("--- PHASE 2: GOVERNANCE & QUALIFICATION CLOCK ---")
q.execute("SELECT clock_type, prospective_start_utc, initialized_at FROM phase4_prospective_clock;")
for r in q.fetchall(): print("  prospective:", r)
q.execute("SELECT qualification_state, qualification_deadline_utc, completed_at_utc, evaluator_version FROM phase4_qualification_clock;")
for r in q.fetchall(): print("  qualification:", r)

print("--- PHASE 3: PROSPECTIVE BASELINE & BASELINE CLASS DISTRIBUTION ---")
q.execute("SELECT COUNT(*), MIN(id), MAX(id), MIN(ingestion_time_utc), MAX(ingestion_time_utc) FROM phase4_inference_telemetry WHERE data_class = 'LIVE_BMKG_PROSPECTIVE';")
r_prosp_base = q.fetchone()
print("  prospective_count =", r_prosp_base[0], "first_id =", r_prosp_base[1], "last_id =", r_prosp_base[2], "first_ing =", r_prosp_base[3], "last_ing =", r_prosp_base[4])

q.execute("SELECT data_class, COUNT(*), MIN(id), MAX(id), MIN(ingestion_time_utc), MAX(ingestion_time_utc) FROM phase4_inference_telemetry GROUP BY data_class ORDER BY data_class;")
for r in q.fetchall(): print("  class_dist:", r)

print("--- PHASE 4 & 14: T0 BOUNDARY BASELINE (MUST BE 0) ---")
q.execute("SELECT COUNT(*) FROM phase4_inference_telemetry WHERE ingestion_time_utc < '2026-08-18T05:25:29Z' AND data_class = 'LIVE_BMKG_PROSPECTIVE';")
pre_t0_ing_count = q.fetchone()[0]
q.execute("SELECT COUNT(*) FROM phase4_inference_telemetry WHERE data_class = 'LIVE_BMKG_PROSPECTIVE' AND created_at < '2026-08-18T05:25:29Z';")
pre_t0_crt_count = q.fetchone()[0]
print("  pre_t0_ingestion_count =", pre_t0_ing_count)
print("  pre_t0_created_count =", pre_t0_crt_count)

print("--- PHASE 6, 8, 9: FIRST RECORD DETAILS & CONTENT (IF ANY) ---")
q.execute("""
SELECT id, station, observation_time_utc, inference_time_utc, ingestion_time_utc,
       model_version, model_sha256, preprocessing_version, preprocessing_sha256,
       input_quality, sample_count, sampling_rate, missing_fraction, laws_probability,
       laws_level, stlaf_active_station_count, stlaf_active_stations, stlaf_state,
       kp, dst, storm_status, network_status, model_state, warning_state,
       operational_eligibility, failure_code, latency_ms, public_warning_state,
       previous_hash, record_hash, created_at, data_class
FROM phase4_inference_telemetry
WHERE data_class = 'LIVE_BMKG_PROSPECTIVE'
ORDER BY id ASC;
""")
rows_p = q.fetchall()
if rows_p:
    for r in rows_p: print(" ", r)
else:
    print("  (no LIVE_BMKG_PROSPECTIVE records found yet)")

print("--- PHASE 10: MODEL INTEGRITY (PROSPECTIVE RECORDS) ---")
q.execute("SELECT model_version, left(model_sha256,16), preprocessing_version, preprocessing_sha256, COUNT(*) FROM phase4_inference_telemetry WHERE data_class = 'LIVE_BMKG_PROSPECTIVE' GROUP BY model_version, left(model_sha256,16), preprocessing_version, preprocessing_sha256;")
rows_m = q.fetchall()
if rows_m:
    for r in rows_m: print(" ", r)
else:
    print("  (no prospective records for model check; checking post-T0 heartbeats below)")

q.execute("SELECT model_version, left(model_sha256,16), preprocessing_version, preprocessing_sha256, COUNT(*) FROM phase4_inference_telemetry WHERE ingestion_time_utc >= '2026-08-18T05:25:29Z' GROUP BY model_version, left(model_sha256,16), preprocessing_version, preprocessing_sha256;")
for r in q.fetchall(): print("  post-T0 all records:", r)

print("--- PHASE 12: PUBLIC WARNING SAFETY (PROSPECTIVE RECORDS) ---")
q.execute("SELECT public_warning_state, COUNT(*) FROM phase4_inference_telemetry WHERE data_class = 'LIVE_BMKG_PROSPECTIVE' GROUP BY public_warning_state;")
rows_w = q.fetchall()
if rows_w:
    for r in rows_w: print(" ", r)
else:
    print("  (no prospective records for warning check; checking post-T0 heartbeats below)")

q.execute("SELECT public_warning_state, COUNT(*) FROM phase4_inference_telemetry WHERE ingestion_time_utc >= '2026-08-18T05:25:29Z' GROUP BY public_warning_state;")
for r in q.fetchall(): print("  post-T0 all warnings:", r)

print("--- PHASE 8 & 13: STATION COVERAGE (PROSPECTIVE) ---")
q.execute("SELECT station, COUNT(*), MIN(observation_time_utc), MAX(observation_time_utc), MIN(ingestion_time_utc), MAX(ingestion_time_utc) FROM phase4_inference_telemetry WHERE data_class = 'LIVE_BMKG_PROSPECTIVE' GROUP BY station ORDER BY station;")
rows_stn = q.fetchall()
if rows_stn:
    for r in rows_stn: print(" ", r)
else:
    print("  (no prospective station coverage yet)")

print("--- PHASE 16: CORRECTION LEDGER COUNT ---")
q.execute("SELECT COUNT(*), COUNT(DISTINCT record_id) FROM phase4_classification_corrections;")
r_corr = q.fetchone()
print("  correction_total =", r_corr[0], "distinct_records =", r_corr[1])

c.close()
EOF

echo ""
echo "[[PHASE 7 & 18 — DAEMON PROVENANCE & HEALTH (LAST 2 HOURS LOG)]]"
sudo journalctl -u pimes-phase4-shadow.service --since "2 hours ago" --no-pager -l | tail -25 || true

echo ""
echo "[[PHASE 15 & 17 — HASH CHAIN / EFFECTIVE VIEW AUDIT]]"
sudo -u laws /opt/pimes/venv/bin/python3 /opt/pimes/laws/validation/phase4_2_3_acceptance_gate.py 2>&1 | tail -25 || true

echo ""
echo "[[PHASE 11 — THRESHOLD INTEGRITY CHECK]]"
cat /opt/pimes/laws/phase2_thresholds.json 2>/dev/null || true

echo ""
echo "============================================================"
echo "AUDIT SCRIPT COMPLETE"
echo "============================================================"
