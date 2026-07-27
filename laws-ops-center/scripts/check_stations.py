#!/usr/bin/env python3
"""Check stations data for map."""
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
    ("STATIONS FROM PREDICTIONS", "SELECT DISTINCT station FROM predictions ORDER BY station"),
    ("STATIONS FROM DECISIONS", "SELECT DISTINCT station FROM decisions ORDER BY station"),
    ("STATIONS FROM PIPELINE", "SELECT DISTINCT worker FROM pipeline_runs ORDER BY worker"),
    # Check if there's a stations table
    ("TABLES", "\\dt"),
    # Check predictions schema for more detail
    ("PREDICTIONS PER STATION", "SELECT station, COUNT(*) as cnt FROM predictions GROUP BY station ORDER BY cnt DESC"),
]

for label, sql in queries:
    _, out, _ = run("PGPASSWORD='Precursor@2026!' psql -U bmkg -d pocc -h localhost -c \"{}\" 2>&1".format(sql))
    print("=== {} ===".format(label))
    print(out[:400])

# Also check what raw data directories exist
_, out, _ = run("ls /opt/pimes/data/raw/ 2>/dev/null | head -20")
print("\n=== RAW DIRS ===")
print(out[:500])

# Check CPU/mem/disk on server
_, out, _ = run("top -bn1 | head -5")
print("\n=== CPU/MEM ===")
print(out[:300])
_, out, _ = run("df -h / 2>/dev/null")
print("\n=== DISK ===")
print(out[:300])

c.close()
