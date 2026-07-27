#!/usr/bin/env python3
"""Check full predictions data columns."""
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

# Get full predictions rows
_, out, _ = run("PGPASSWORD='Precursor@2026!' psql -U bmkg -d pocc -h localhost -x -c \"SELECT * FROM predictions ORDER BY created_at DESC LIMIT 3\" 2>&1")
print("PREDICTIONS FULL:\n", out[:1500])

# Get triggered_rules example
_, out, _ = run("PGPASSWORD='Precursor@2026!' psql -U bmkg -d pocc -h localhost -x -c \"SELECT decision_uuid, triggered_rules FROM decisions LIMIT 2\" 2>&1")
print("\nTRIGGERED RULES:\n", out[:500])

c.close()
