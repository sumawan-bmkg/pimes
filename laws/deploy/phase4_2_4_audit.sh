#!/bin/bash
# PHASE 4.2.4 — TEMPORAL SEMANTICS & FRESHNESS AUDIT (READ-ONLY)
set -uo pipefail

echo "[[C: TIMESTAMP SEMANTICS — LIVE_BMKG records per station]]"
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

print("--- ALL LIVE_BMKG records (id, station, obs, inf, ing, created) ---")
q.execute("""
    SELECT id, station, observation_time_utc, inference_time_utc, ingestion_time_utc, created_at
    FROM phase4_inference_telemetry
    WHERE data_class = 'LIVE_BMKG'
    ORDER BY id
""")
for r in q.fetchall():
    obs, inf, ing = r[2], r[3], r[4]
    o2i = (inf - obs).total_seconds() / 3600
    o2g = (ing - obs).total_seconds() / 3600
    i2g = (ing - inf).total_seconds() / 3600
    print("id=%s stn=%s obs=%s inf=%s ing=%s created=%s | obs->inf=%.2fh obs->ing=%.2fh inf->ing=%.2fh" %
          (r[0], r[1], obs, inf, ing, r[5], o2i, o2g, i2g))

print("--- DATA_CLASS distribution ---")
q.execute("SELECT data_class, COUNT(*) FROM phase4_inference_telemetry GROUP BY 1 ORDER BY 2 DESC")
for r in q.fetchall(): print("  %s=%s" % (r[0], r[1]))

print("--- H: FRESHNESS ---")
now = datetime.now(timezone.utc)
q.execute("SELECT MAX(observation_time_utc), MAX(ingestion_time_utc) FROM phase4_inference_telemetry WHERE data_class='LIVE_BMKG'")
mx_obs, mx_ing = q.fetchone()
print("  NOW_UTC=%s" % now.isoformat())
print("  MAX_LIVE_OBS=%s" % mx_obs)
print("  MAX_LIVE_ING=%s" % mx_ing)
print("  OBSERVATION_FRESHNESS_HOURS=%.3f" % ((now - mx_obs).total_seconds()/3600))
print("  INGESTION_FRESHNESS_HOURS=%.3f" % ((now - mx_ing).total_seconds()/3600))
print("  OBS_TO_ING_LAG_HOURS=%.3f" % ((mx_ing - mx_obs).total_seconds()/3600))

print("--- LATEST 5 SYSTEM_HEARTBEAT (prove live ingest) ---")
q.execute("SELECT id, station, observation_time_utc FROM phase4_inference_telemetry WHERE station='HRTBT' ORDER BY id DESC LIMIT 5")
for r in q.fetchall(): print("  id=%s obs=%s" % (r[0], r[1]))

print("--- QUALIFICATION CLOCK ---")
q.execute("SELECT qualification_state, prospective_start_utc, qualification_deadline_utc, completed_at_utc FROM phase4_qualification_clock ORDER BY id LIMIT 1")
print("  ", q.fetchone())

print("--- T0 / clock types ---")
q.execute("SELECT clock_type FROM phase4_prospective_clock ORDER BY id")
print("  ", q.fetchall())

print("--- LIVE_BMKG obs date distribution ---")
q.execute("SELECT observation_time_utc::date, COUNT(*), MIN(id), MAX(id) FROM phase4_inference_telemetry WHERE data_class='LIVE_BMKG' GROUP BY 1 ORDER BY 1")
for r in q.fetchall(): print("  %s: count=%s ids=%s..%s" % (r[0], r[1], r[2], r[3]))

c.close()
EOF

echo ""
echo "[[B: RAW DATA INVENTORY — SCN/YOG/SBG dirs]]"
find /opt/pimes -maxdepth 4 -type d \( -iname "SCN" -o -iname "YOG" -o -iname "SBG" \) 2>/dev/null | head -10
echo "--- recent .STN/.gz files (last 3 days) ---"
find /opt/pimes -type f \( -iname "*.STN" -o -iname "*.gz" \) -mtime -3 2>/dev/null | head -30

echo ""
echo "[[B2: REMOTE monserver check via fetcher (read-only SSH)]]"
sudo -u laws /opt/pimes/venv/bin/python3 - <<'EOF'
import sys
sys.path.insert(0, "/opt/pimes/laws/audit")
sys.path.insert(0, "/opt/pimes/laws/preprocessing_bundle/data_fetching")
from datetime import datetime, timezone, timedelta

env = {}
for line in open("/etc/pimes/phase4.env").read().splitlines():
    line = line.strip()
    if not line or line.startswith("#") or "=" not in line: continue
    k, _, v = line.partition("=")
    env[k.strip()] = v.strip().strip('"').strip("'")

from geomagnetic_fetcher import GeomagneticDataFetcher
f = GeomagneticDataFetcher(
    ssh_config={"host": env.get("BMKG_HOST","202.90.198.224"),
                "port": int(env.get("BMKG_PORT","4343")),
                "username": env.get("BMKG_USER","precursor"),
                "password": env.get("BMKG_PASSWORD","")},
    prefer_compressed=True, use_local=False)
print("  connect:", f.connect() if hasattr(f, "connect") else "N/A")
try:
    # list remote dir listing for SCN
    from paramiko import SSHClient, AutoAddPolicy
    cl = SSHClient(); cl.set_missing_host_key_policy(AutoAddPolicy())
    cl.connect(env.get("BMKG_HOST","202.90.198.224"), port=int(env.get("BMKG_PORT","4343")),
               username=env.get("BMKG_USER","precursor"), password=env.get("BMKG_PASSWORD",""),
               timeout=15)
    for stn in ["SCN", "YOG", "SBG"]:
        try:
            stdin, stdout, stderr = cl.exec_command(f"ls -la /mdata2/{stn}/ | tail -5")
            print("  --- remote /mdata2/%s (tail) ---" % stn)
            print(stdout.read().decode(errors="replace").strip())
        except Exception as e:
            print("  %s ERR %s" % (stn, e))
    cl.close()
except Exception as e:
    print("  remote ls ERR:", e)
EOF

echo "[[DONE]]"
