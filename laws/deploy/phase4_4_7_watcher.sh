#!/bin/bash
# PHASE 4.4.7 — LIGHTWEIGHT PASSIVE GOVERNANCE WATCHER (READ-ONLY)
set -uo pipefail

echo "============================================================"
echo "PHASE 4.4.7 — LIGHTWEIGHT PASSIVE GOVERNANCE WATCHER"
echo "============================================================"

echo ""
echo "[[CHECK 1 — DAEMON STATE]]"
date -u -Is
systemctl show pimes-phase4-shadow.service \
  -p ActiveState \
  -p SubState \
  -p MainPID \
  -p NRestarts || true

echo ""
echo "[[DB READ-ONLY QUERIES (CHECKS 2-5 & 7)]]"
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

print("--- CHECK 2: CLOCK ---")
q.execute("SELECT clock_type FROM phase4_prospective_clock ORDER BY id LIMIT 1;")
r_clock = q.fetchone()
print("  clock_type =", r_clock[0] if r_clock else None)

print("--- CHECK 3: QUALIFICATION ---")
q.execute("SELECT qualification_state FROM phase4_qualification_clock ORDER BY id LIMIT 1;")
r_qual = q.fetchone()
print("  qualification_state =", r_qual[0] if r_qual else None)

print("--- CHECK 4: PROSPECTIVE COUNT ---")
q.execute("""
SELECT COUNT(*), MIN(id), MAX(id),
       MIN(observation_time_utc), MAX(observation_time_utc),
       MIN(ingestion_time_utc), MAX(ingestion_time_utc)
FROM phase4_inference_telemetry
WHERE data_class = 'LIVE_BMKG_PROSPECTIVE';
""")
r_p = q.fetchone()
print("  prospective_count =", r_p[0])
print("  min_id =", r_p[1], "max_id =", r_p[2])
print("  min_obs =", r_p[3], "max_obs =", r_p[4])
print("  min_ing =", r_p[5], "max_ing =", r_p[6])

print("--- CHECK 5: PUBLIC WARNING ---")
q.execute("""
SELECT public_warning_state, COUNT(*)
FROM phase4_inference_telemetry
WHERE data_class = 'LIVE_BMKG_PROSPECTIVE'
GROUP BY public_warning_state;
""")
r_pw = q.fetchall()
print("  public_warning_groups =", r_pw if r_pw else "NO_PROSPECTIVE_RECORDS")

print("--- CHECK 7: T0 BOUNDARY ---")
q.execute("SELECT COUNT(*) FROM phase4_inference_telemetry WHERE data_class = 'LIVE_BMKG_PROSPECTIVE' AND ingestion_time_utc < '2026-08-18T05:25:29Z';")
c_ing = q.fetchone()[0]
q.execute("SELECT COUNT(*) FROM phase4_inference_telemetry WHERE data_class = 'LIVE_BMKG_PROSPECTIVE' AND created_at < '2026-08-18T05:25:29Z';")
c_crt = q.fetchone()[0]
print("  pre_t0_ingestion_count =", c_ing)
print("  pre_t0_created_count =", c_crt)

c.close()
EOF

echo ""
echo "[[CHECK 6 — HASH CHAIN / INTEGRITY GATE]]"
sudo -u laws /opt/pimes/venv/bin/python3 /opt/pimes/laws/validation/phase4_2_3_acceptance_gate.py 2>&1 | tail -15 || true

echo ""
echo "============================================================"
echo "WATCHER CHECK COMPLETE"
echo "============================================================"
