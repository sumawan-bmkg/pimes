#!/bin/bash
# PHASE 4.4.6 — PASSIVE FIRST-PROSPECTIVE-BATCH WATCH (READ-ONLY)
set -uo pipefail

echo "============================================================"
echo "PHASE 4.4.6 — PASSIVE PROSPECTIVE BATCH WATCH"
echo "============================================================"

echo ""
echo "[[PHASE 1 — AUTHORITATIVE SERVER CLOCK]]"
date -Is
date -u -Is

echo ""
echo "[[PHASE 2 — DAEMON HEALTH]]"
systemctl show pimes-phase4-shadow.service \
  -p ActiveState \
  -p SubState \
  -p MainPID \
  -p NRestarts \
  -p ActiveEnterTimestamp || true

echo ""
echo "[[DB READ-ONLY QUERIES (PHASES 3-16)]]"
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

print("--- PHASE 3: GOVERNANCE CLOCK ---")
q.execute("SELECT clock_type, prospective_start_utc, initialized_at FROM phase4_prospective_clock;")
for r in q.fetchall(): print("  prospective_clock:", r)
q.execute("SELECT qualification_state, qualification_deadline_utc, completed_at_utc, evaluated_at_utc FROM phase4_qualification_clock;")
for r in q.fetchall(): print("  qualification_clock:", r)

print("--- PHASE 4: CHECK FOR FIRST PROSPECTIVE RECORD ---")
q.execute("""
SELECT id, station, observation_time_utc, inference_time_utc, ingestion_time_utc, created_at, data_class
FROM phase4_inference_telemetry
WHERE data_class = 'LIVE_BMKG_PROSPECTIVE'
ORDER BY id ASC
LIMIT 1;
""")
r_first = q.fetchone()
print("  first_prospective_record =", r_first)

print("--- PHASE 7: PROSPECTIVE COUNT & SUMMARY ---")
q.execute("""
SELECT COUNT(*), MIN(id), MAX(id),
       MIN(observation_time_utc), MAX(observation_time_utc),
       MIN(ingestion_time_utc), MAX(ingestion_time_utc)
FROM phase4_inference_telemetry
WHERE data_class = 'LIVE_BMKG_PROSPECTIVE';
""")
r_prosp = q.fetchone()
print("  prospective_count =", r_prosp[0])
print("  first_id =", r_prosp[1], "last_id =", r_prosp[2])
print("  first_obs =", r_prosp[3], "last_obs =", r_prosp[4])
print("  first_ing =", r_prosp[5], "last_ing =", r_prosp[6])

print("--- CLASS DISTRIBUTION & IMMUTABILITY ---")
q.execute("""
SELECT data_class, COUNT(*), MIN(id), MAX(id),
       MIN(ingestion_time_utc), MAX(ingestion_time_utc)
FROM phase4_inference_telemetry
GROUP BY data_class ORDER BY data_class;
""")
for r in q.fetchall(): print("  class_dist:", r)

print("--- PHASE 9: T0 BOUNDARY CHECK (MUST BE 0) ---")
q.execute("SELECT COUNT(*) FROM phase4_inference_telemetry WHERE data_class = 'LIVE_BMKG_PROSPECTIVE' AND ingestion_time_utc < '2026-08-18T05:25:29Z';")
c_ing = q.fetchone()[0]
q.execute("SELECT COUNT(*) FROM phase4_inference_telemetry WHERE data_class = 'LIVE_BMKG_PROSPECTIVE' AND created_at < '2026-08-18T05:25:29Z';")
c_crt = q.fetchone()[0]
print("  pre_t0_ingestion_count =", c_ing)
print("  pre_t0_created_count =", c_crt)

print("--- PHASE 11: MODEL IDENTITY FREEZE ---")
q.execute("""
SELECT model_version, left(model_sha256,16), preprocessing_version, preprocessing_sha256, COUNT(*)
FROM phase4_inference_telemetry
WHERE ingestion_time_utc >= '2026-08-18T05:25:29Z'
GROUP BY model_version, left(model_sha256,16), preprocessing_version, preprocessing_sha256;
""")
for r in q.fetchall(): print("  post_t0_model_combos:", r)

print("--- PHASE 13: PUBLIC WARNING SAFETY ---")
q.execute("""
SELECT public_warning_state, COUNT(*)
FROM phase4_inference_telemetry
WHERE ingestion_time_utc >= '2026-08-18T05:25:29Z'
GROUP BY public_warning_state;
""")
for r in q.fetchall(): print("  post_t0_public_warnings:", r)

print("--- PHASE 15: CORRECTION LEDGER ---")
q.execute("SELECT COUNT(*), COUNT(DISTINCT record_id) FROM phase4_classification_corrections;")
r_corr = q.fetchone()
print("  correction_total =", r_corr[0], "distinct_records =", r_corr[1])

c.close()
EOF

echo ""
echo "[[PHASE 2 — JOURNAL LOG (LAST 2 HOURS)]]"
sudo journalctl -u pimes-phase4-shadow.service --since "2 hours ago" --no-pager -l | grep -E "\[daily\]|cycle=|batch|ERROR|Exception|Traceback" | tail -25 || true

echo ""
echo "[[PHASE 14 & 16 — HASH CHAIN / EFFECTIVE VIEW AUDIT]]"
sudo -u laws /opt/pimes/venv/bin/python3 /opt/pimes/laws/validation/phase4_2_3_acceptance_gate.py 2>&1 | tail -25 || true

echo ""
echo "[[PHASE 12 — THRESHOLD CONFIG CHECK]]"
cat /opt/pimes/laws/phase2_thresholds.json 2>/dev/null || true

echo ""
echo "============================================================"
echo "AUDIT SCRIPT COMPLETE"
echo "============================================================"
