#!/usr/bin/env python3
"""Read-only: snapshot + data_class distribution + clock state."""
env = {}
for line in open("/etc/pimes/phase4.env").read().splitlines():
    line = line.strip()
    if not line or line.startswith("#") or "=" not in line:
        continue
    k, _, v = line.partition("=")
    env[k.strip()] = v.strip().strip('"').strip("'")

import psycopg2
c = psycopg2.connect(host=env.get("PGHOST","127.0.0.1"), port=env.get("PGPORT","5432"),
                     user=env.get("PGUSER","laws"), password=env.get("PGPASSWORD",""),
                     dbname=env.get("PGDATABASE","phase4_telemetry"))
q = c.cursor()
q.execute("SET TIME ZONE 'UTC'")
q.execute("SELECT MAX(id), COUNT(*), MAX(ingestion_time_utc) FROM phase4_inference_telemetry")
mx, cnt, ing = q.fetchone()
q.execute("SELECT MAX(id), MAX(ingestion_time_utc) FROM phase4_inference_telemetry WHERE station='HRTBT'")
hmx, hing = q.fetchone()
q.execute("SELECT data_class, COUNT(*) FROM phase4_inference_telemetry GROUP BY data_class ORDER BY data_class")
dist = q.fetchall()
q.execute("SELECT id, clock_type, prospective_start_utc, model_sha256_at_start FROM phase4_prospective_clock ORDER BY id")
clock = q.fetchall()
q.execute("SELECT MAX(observation_time_utc) FROM phase4_inference_telemetry")
mobs = q.fetchone()[0]
c.close()
print("SNAPSHOT_TS_UTC_NOW")
import datetime
print(datetime.datetime.now(datetime.timezone.utc).isoformat())
print("MAX_ID=", mx)
print("TOTAL=", cnt)
print("MAX_INGEST=", ing)
print("MAX_OBS=", mobs)
print("HRTBT_MAX_ID=", hmx)
print("HRTBT_MAX_INGEST=", hing)
print("DATA_CLASS_DIST=", dist)
print("CLOCK=", clock)
