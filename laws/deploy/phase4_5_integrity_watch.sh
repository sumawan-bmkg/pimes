#!/bin/bash
# PHASE 4.5 — PASSIVE INTEGRITY DRIFT WATCH (READ-ONLY)
set -uo pipefail

echo "============================================================"
echo "PHASE 4.5 — PASSIVE INTEGRITY DRIFT WATCH"
echo "============================================================"

echo ""
echo "[[CHECK 11 & 15 — DAEMON HEALTH / SERVER STATE]]"
date -u -Is
systemctl show pimes-phase4-shadow.service \
  -p ActiveState -p SubState -p MainPID -p NRestarts || true

echo ""
echo "[[DB READ-ONLY QUERIES (CHECKS 1-10, 12-14)]]"
sudo -u laws /opt/pimes/venv/bin/python3 - <<'EOF'
import json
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

print("--- CHECK 01: GOVERNANCE STATE ---")
q.execute("SELECT clock_type FROM phase4_prospective_clock ORDER BY id LIMIT 1;")
print("  clock_type =", q.fetchone()[0])
q.execute("SELECT qualification_state, completed_at_utc FROM phase4_qualification_clock ORDER BY id LIMIT 1;")
r = q.fetchone()
print("  qualification_state =", r[0], "| completed_at_utc =", r[1])

print("--- CHECK 02/03/05/14: MODEL / PREPROC / WARNING on prospective records ---")
q.execute("""
SELECT model_version, left(model_sha256,16), preprocessing_version,
       public_warning_state, COUNT(*)
FROM phase4_inference_telemetry
WHERE data_class = 'LIVE_BMKG_PROSPECTIVE'
GROUP BY model_version, left(model_sha256,16), preprocessing_version, public_warning_state;
""")
for r in q.fetchall(): print("  combo:", r)

print("--- CHECK 06: T0 BOUNDARY ---")
q.execute("SELECT COUNT(*) FROM phase4_inference_telemetry WHERE data_class = 'LIVE_BMKG_PROSPECTIVE' AND ingestion_time_utc < '2026-08-18T05:25:29Z';")
print("  pre_t0_ingestion =", q.fetchone()[0])
q.execute("SELECT COUNT(*) FROM phase4_inference_telemetry WHERE data_class = 'LIVE_BMKG_PROSPECTIVE' AND created_at < '2026-08-18T05:25:29Z';")
print("  pre_t0_created =", q.fetchone()[0])

print("--- CHECK 07: HISTORICAL CLASS DISTRIBUTION ---")
q.execute("""
SELECT data_class, COUNT(*)
FROM phase4_inference_telemetry
WHERE data_class IN ('BOOTSTRAP', 'LIVE_BMKG')
GROUP BY data_class;
""")
print("  historical:", q.fetchall())

print("--- CHECK 09: CORRECTION LEDGER ---")
q.execute("SELECT COUNT(*), COUNT(DISTINCT record_id) FROM phase4_classification_corrections;")
r = q.fetchone()
print("  corrections:", r[0], "distinct:", r[1])

print("--- CHECK 10: EFFECTIVE VIEW ---")
q.execute("SELECT COUNT(*) FROM phase4_inference_telemetry;")
base = q.fetchone()[0]
q.execute("SELECT COUNT(*) FROM v_phase4_effective_telemetry;")
eff = q.fetchone()[0]
q.execute("""
SELECT COUNT(*) FROM (
  SELECT id FROM v_phase4_effective_telemetry GROUP BY id HAVING COUNT(*) > 1
) dup;
""")
dups = q.fetchone()[0]
print(f"  base_rows = {base} | effective_rows = {eff} | duplicates = {dups}")

print("--- CHECK 12: PROSPECTIVE COHORT (DESCRIPTIVE ONLY) ---")
q.execute("""
SELECT COUNT(*), COUNT(DISTINCT station),
       MIN(observation_time_utc), MAX(observation_time_utc),
       MIN(ingestion_time_utc), MAX(ingestion_time_utc)
FROM phase4_inference_telemetry
WHERE data_class = 'LIVE_BMKG_PROSPECTIVE';
""")
r = q.fetchone()
print("  count =", r[0], "| stations =", r[1])
print("  obs_range =", r[2], "->", r[3])
print("  ing_range =", r[4], "->", r[5])

q.execute("""
SELECT station, COUNT(*), MIN(observation_time_utc), MAX(observation_time_utc)
FROM phase4_inference_telemetry
WHERE data_class = 'LIVE_BMKG_PROSPECTIVE'
GROUP BY station ORDER BY station;
""")
for s in q.fetchall(): print("  station:", s)

q.execute("""
SELECT TO_CHAR(observation_time_utc, 'YYYY-MM-DD') AS obs_date, COUNT(*)
FROM phase4_inference_telemetry
WHERE data_class = 'LIVE_BMKG_PROSPECTIVE'
GROUP BY obs_date ORDER BY obs_date;
""")
print("  daily:", q.fetchall())

print("--- CHECK 13: H-1 TEMPORAL CONTRACT (latest records) ---")
q.execute("""
SELECT station, observation_time_utc, ingestion_time_utc,
       EXTRACT(EPOCH FROM (ingestion_time_utc - observation_time_utc))/3600.0 AS lag_h
FROM phase4_inference_telemetry
WHERE data_class = 'LIVE_BMKG_PROSPECTIVE'
ORDER BY id DESC LIMIT 3;
""")
for r in q.fetchall(): print("  lag:", r)

c.close()
EOF

echo ""
echo "[[CHECK 08 — HASH CHAIN & INTEGRITY GATE]]"
sudo -u laws /opt/pimes/venv/bin/python3 /opt/pimes/laws/validation/phase4_2_3_acceptance_gate.py 2>&1 | tail -20 || true

echo ""
echo "[[CHECK 04 — THRESHOLD CONFIG]]"
cat /opt/pimes/laws/phase2_thresholds.json 2>/dev/null || true

echo ""
echo "============================================================"
echo "WATCH CHECK COMPLETE"
echo "============================================================"
