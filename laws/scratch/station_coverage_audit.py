#!/usr/bin/env python3
import psycopg2
env = {}
for line in open('/etc/pimes/phase4.env').read().splitlines():
    line = line.strip()
    if not line or line.startswith('#') or '=' not in line:
        continue
    k, _, v = line.partition('=')
    env[k.strip()] = v.strip().strip('"').strip("'")
c = psycopg2.connect(host=env['PGHOST'], port=env['PGPORT'], user=env['PGUSER'],
                     password=env['PGPASSWORD'], dbname=env['PGDATABASE'])
c.autocommit = True
q = c.cursor()
q.execute("SET TIME ZONE 'UTC'")

print('--- DB STATION COVERAGE (all real data classes) ---')
q.execute("""
SELECT station, data_class, COUNT(*),
       MIN(observation_time_utc)::date, MAX(observation_time_utc)::date
FROM phase4_inference_telemetry
WHERE station != 'HRTBT'
GROUP BY station, data_class
ORDER BY station, data_class
""")
for r in q.fetchall():
    print(r)

print('--- PROSPECTIVE STATIONS ---')
q.execute("""
SELECT station, COUNT(*), MIN(observation_time_utc), MAX(observation_time_utc)
FROM phase4_inference_telemetry
WHERE data_class = 'LIVE_BMKG_PROSPECTIVE'
GROUP BY station ORDER BY station
""")
for r in q.fetchall():
    print(r)

print('--- LIVE_BMKG DATES ---')
q.execute("""
SELECT observation_time_utc::date AS d,
       COUNT(DISTINCT station) AS n_stations,
       STRING_AGG(station, ',' ORDER BY station) AS stations
FROM phase4_inference_telemetry
WHERE data_class = 'LIVE_BMKG'
GROUP BY d ORDER BY d
""")
for r in q.fetchall():
    print(r)

print('--- DATA/RAW DIRECTORY SIZE ---')
import subprocess
result = subprocess.run(['find', '/opt/pimes/data/raw', '-maxdepth', '3',
                        '-name', '*.hdf5', '-o', '-name', '*.h5', '-o', '-name', '*.IAGA'],
                       capture_output=True, text=True)
files = [f for f in result.stdout.strip().split('\n') if f]
print('raw files found:', len(files))
for f in files[:20]:
    print(' ', f)

c.close()
