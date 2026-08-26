#!/bin/bash
# PHASE 4.4.8 — FIRST PROSPECTIVE BATCH FORENSIC ACCEPTANCE AUDIT (READ-ONLY)
set -uo pipefail

echo "============================================================"
echo "PHASE 4.4.8 — FIRST PROSPECTIVE BATCH FORENSIC ACCEPTANCE"
echo "============================================================"

echo ""
echo "[[PHASE 1 & 15 — SERVER STATE & DAEMON HEALTH]]"
date -u -Is
date -Is
systemctl show pimes-phase4-shadow.service \
  -p ActiveState \
  -p SubState \
  -p MainPID \
  -p NRestarts \
  -p ExecMainStartTimestamp || true

echo ""
echo "[[DB READ-ONLY QUERIES (SECTIONS 1 - 5, 7 - 14)]]"
sudo -u laws /opt/pimes/venv/bin/python3 - <<'EOF'
import json
import statistics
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

print("--- GOVERNANCE & QUALIFICATION CLOCK ---")
q.execute("SELECT clock_type, prospective_start_utc, initialized_at FROM phase4_prospective_clock ORDER BY id LIMIT 1;")
r_clk = q.fetchone()
print("  prospective_clock:", r_clk)
q.execute("SELECT qualification_state, qualification_deadline_utc, completed_at_utc, evaluated_at_utc, evaluator_version FROM phase4_qualification_clock ORDER BY id LIMIT 1;")
r_ql = q.fetchone()
print("  qualification_clock:", r_ql)

print("--- SECTION 1: FIRST PROSPECTIVE RECORD ---")
q.execute("""
SELECT id, data_class, station, observation_time_utc, ingestion_time_utc, created_at
FROM phase4_inference_telemetry
WHERE data_class = 'LIVE_BMKG_PROSPECTIVE'
ORDER BY id ASC
LIMIT 1;
""")
r_first = q.fetchone()
print("  first_prospective_record =", r_first)

print("--- SECTION 2: PROSPECTIVE RECORD COUNT & SUMMARY ---")
q.execute("""
SELECT COUNT(*), MIN(id), MAX(id),
       MIN(observation_time_utc), MAX(observation_time_utc),
       MIN(ingestion_time_utc), MAX(ingestion_time_utc)
FROM phase4_inference_telemetry
WHERE data_class = 'LIVE_BMKG_PROSPECTIVE';
""")
r_p_sum = q.fetchone()
print("  total_prospective_count =", r_p_sum[0])
print("  min_id =", r_p_sum[1], "max_id =", r_p_sum[2])
print("  min_obs =", r_p_sum[3], "max_obs =", r_p_sum[4])
print("  min_ing =", r_p_sum[5], "max_ing =", r_p_sum[6])

print("--- SECTION 2 & 7: COUNT & TIMESTAMPS BY STATION ---")
q.execute("""
SELECT station, COUNT(*), MIN(observation_time_utc), MAX(observation_time_utc),
       MIN(ingestion_time_utc), MAX(ingestion_time_utc)
FROM phase4_inference_telemetry
WHERE data_class = 'LIVE_BMKG_PROSPECTIVE'
GROUP BY station ORDER BY station;
""")
rows_stn = q.fetchall()
if rows_stn:
    for r in rows_stn: print("  station_summary:", r)
else:
    print("  (no prospective station records)")

print("--- SECTION 1 & 8 & 9 & 10 & 11: ALL PROSPECTIVE RECORDS DETAILED ---")
q.execute("""
SELECT id, station, observation_time_utc, inference_time_utc, ingestion_time_utc,
       model_version, model_sha256, preprocessing_version, preprocessing_sha256,
       input_quality, sample_count, sampling_rate, missing_fraction, laws_probability,
       laws_level, stlaf_active_station_count, stlaf_active_stations, stlaf_state,
       kp, dst, storm_status, network_status, model_state, warning_state,
       operational_eligibility, failure_code, latency_ms, public_warning_state,
       created_at, data_class
FROM phase4_inference_telemetry
WHERE data_class = 'LIVE_BMKG_PROSPECTIVE'
ORDER BY id ASC;
""")
rows_p = q.fetchall()
if rows_p:
    for r in rows_p: print("  prospective_record:", r)
else:
    print("  (no LIVE_BMKG_PROSPECTIVE records found)")

print("--- SECTION 3 & 4: T0 BOUNDARY & RETROACTIVE CLASSIFICATION CHECKS ---")
q.execute("SELECT COUNT(*) FROM phase4_inference_telemetry WHERE data_class = 'LIVE_BMKG_PROSPECTIVE' AND ingestion_time_utc < '2026-08-18T05:25:29Z';")
c_ing_pre = q.fetchone()[0]
q.execute("SELECT COUNT(*) FROM phase4_inference_telemetry WHERE data_class = 'LIVE_BMKG_PROSPECTIVE' AND created_at < '2026-08-18T05:25:29Z';")
c_crt_pre = q.fetchone()[0]
print("  pre_t0_ingestion_count =", c_ing_pre)
print("  pre_t0_created_count =", c_crt_pre)

print("--- SECTION 5: HISTORICAL CLASS DISTRIBUTION & IMMUTABILITY ---")
q.execute("""
SELECT data_class, COUNT(*), MIN(id), MAX(id),
       MIN(ingestion_time_utc), MAX(ingestion_time_utc)
FROM phase4_inference_telemetry
GROUP BY data_class ORDER BY data_class;
""")
for r in q.fetchall(): print("  class_dist:", r)

print("--- SECTION 9: MODEL IDENTITY (POST-T0 RECORDS) ---")
q.execute("""
SELECT model_version, left(model_sha256,16), preprocessing_version, preprocessing_sha256, COUNT(*)
FROM phase4_inference_telemetry
WHERE ingestion_time_utc >= '2026-08-18T05:25:29Z'
GROUP BY model_version, left(model_sha256,16), preprocessing_version, preprocessing_sha256;
""")
for r in q.fetchall(): print("  post_t0_model_combos:", r)

print("--- SECTION 11: PUBLIC WARNING SAFETY (POST-T0 RECORDS) ---")
q.execute("""
SELECT public_warning_state, COUNT(*)
FROM phase4_inference_telemetry
WHERE ingestion_time_utc >= '2026-08-18T05:25:29Z'
GROUP BY public_warning_state;
""")
for r in q.fetchall(): print("  post_t0_public_warnings:", r)

print("--- SECTION 13: CORRECTION LEDGER ---")
q.execute("SELECT COUNT(*), COUNT(DISTINCT record_id) FROM phase4_classification_corrections;")
r_corr = q.fetchone()
print("  correction_total =", r_corr[0], "distinct_records =", r_corr[1])

c.close()
EOF

echo ""
echo "[[SECTION 6 — SYSTEMD JOURNAL LOG (LAST 6 HOURS) FOR NATURALITY & PROVENANCE]]"
sudo journalctl -u pimes-phase4-shadow.service --since "6 hours ago" --no-pager -l | grep -E "\[daily\]|batch|inference|LIVE_BMKG|ERROR|Exception|Traceback|--date|replay|backfill" | tail -35 || true

echo ""
echo "[[SECTION 12 & 14 — HASH CHAIN & EFFECTIVE VIEW INTEGRITY GATE]]"
sudo -u laws /opt/pimes/venv/bin/python3 /opt/pimes/laws/validation/phase4_2_3_acceptance_gate.py 2>&1 | tail -25 || true

echo ""
echo "[[SECTION 10 — THRESHOLD CONFIG CHECK]]"
cat /opt/pimes/laws/phase2_thresholds.json 2>/dev/null || true

echo ""
echo "============================================================"
echo "AUDIT SCRIPT COMPLETE"
echo "============================================================"
