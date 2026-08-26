import psycopg2
from pathlib import Path

env = {}
for line in open("/etc/pimes/phase4.env").read().splitlines():
    line = line.strip()
    if not line or line.startswith("#") or "=" not in line: continue
    k, _, v = line.partition("=")
    env[k.strip()] = v.strip().strip('"').strip("'")

c = psycopg2.connect(host=env["PGHOST"], port=env["PGPORT"], user=env["PGUSER"],
                     password=env["PGPASSWORD"], dbname=env["PGDATABASE"])
cur = c.cursor()
cur.execute("SET TIME ZONE 'UTC'")

print("--- Data Class Counts for station != 'HRTBT' ---")
cur.execute("SELECT data_class, COUNT(*), MIN(observation_time_utc), MAX(observation_time_utc) FROM phase4_inference_telemetry WHERE station != 'HRTBT' GROUP BY data_class")
for r in cur.fetchall():
    print(r)

print("--- Top 10 Latest Non-Heartbeat Records ---")
cur.execute("SELECT id, station, observation_time_utc, ingestion_time_utc, data_class FROM phase4_inference_telemetry WHERE station != 'HRTBT' ORDER BY observation_time_utc DESC LIMIT 10")
for r in cur.fetchall():
    print(r)

print("--- Prospective clock rows ---")
cur.execute("SELECT * FROM phase4_prospective_clock")
for r in cur.fetchall():
    print(r)

c.close()
