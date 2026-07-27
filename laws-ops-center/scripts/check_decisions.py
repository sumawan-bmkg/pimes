#!/usr/bin/env python3
"""Check decisions + warnings data."""
import paramiko, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from paramiko import AutoAddPolicy

c = paramiko.SSHClient()
c.set_missing_host_key_policy(AutoAddPolicy())
c.connect("10.20.229.43", username="bmkg", password="precursor@admin2026!")

def run(cmd):
    _, s, e = c.exec_command(cmd)
    rc = s.channel.recv_exit_status()
    return rc, s.read().decode(errors="replace"), e.read().decode(errors="replace")

queries = [
    ("DECISIONS COUNT", "SELECT COUNT(*) FROM decisions"),
    ("DECISIONS SAMPLE", "SELECT decision_uuid, level, probability, confidence, station, created_at FROM decisions ORDER BY created_at DESC LIMIT 5"),
    ("DECISIONS BY LEVEL", "SELECT level, COUNT(*) as cnt FROM decisions GROUP BY level ORDER BY cnt DESC"),
    ("WARNINGS COUNT", "SELECT COUNT(*) FROM warnings"),
    ("WARNINGS SAMPLE", "SELECT warning_id, level, probability, state, stations, issued_at FROM warnings ORDER BY issued_at DESC LIMIT 5"),
    ("WARNINGS BY STATE", "SELECT state, COUNT(*) as cnt FROM warnings GROUP BY state ORDER BY cnt DESC"),
    ("PREDICTIONS COUNT", "SELECT COUNT(*) FROM predictions"),
    ("PREDICTIONS SAMPLE", "SELECT * FROM predictions ORDER BY created_at DESC LIMIT 3"),
    ("FUSED EVENTS COUNT", "SELECT COUNT(*) FROM fused_events"),
    ("EVENTS COUNT", "SELECT COUNT(*) FROM events"),
]

for label, sql in queries:
    _, out, _ = run("PGPASSWORD='Precursor@2026!' psql -U bmkg -d pocc -h localhost -c \"{}\" 2>&1".format(sql))
    print("=== {} ===".format(label))
    print(out[:600])

c.close()
