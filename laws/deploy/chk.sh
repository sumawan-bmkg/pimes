#!/bin/bash
echo "=== SERVER RUNNING CHECK ==="
systemctl is-active pimes-phase4-shadow.service
systemctl show pimes-phase4-shadow.service -p MainPID -p NRestarts -p ActiveEnterTimestamp
sudo -u laws /opt/pimes/venv/bin/python3 -c "
import psycopg2
env = {}
for line in open('/etc/pimes/phase4.env').read().splitlines():
    line = line.strip()
    if not line or line.startswith('#') or '=' not in line: continue
    k, _, v = line.partition('=')
    env[k.strip()] = v.strip().strip('\"').strip(\"'\")
c = psycopg2.connect(host=env['PGHOST'], port=env['PGPORT'], user=env['PGUSER'], password=env['PGPASSWORD'], dbname=env['PGDATABASE'])
q = c.cursor()
q.execute('SELECT clock_type FROM phase4_prospective_clock')
print('clock_type:', q.fetchone()[0])
q.execute('SELECT qualification_state FROM phase4_qualification_clock')
print('qualification_state:', q.fetchone()[0])
q.execute('SELECT data_class, COUNT(*), MAX(ingestion_time_utc) FROM phase4_inference_telemetry GROUP BY data_class')
for r in q.fetchall(): print(' ', r)
"
