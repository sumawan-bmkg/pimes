#!/usr/bin/env python3
"""check_governance_data.py — Check what governance/observations data exists on production."""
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

# Check for observation-related tables in pocc
_, out, _ = run("PGPASSWORD='Precursor@2026!' psql -U bmkg -d pocc -h localhost -c \"\\dt\" 2>&1")
print("=== TABLES ===")
print(out[:1000])

# Check for observations table
_, out, _ = run("PGPASSWORD='Precursor@2026!' psql -U bmkg -d pocc -h localhost -c \"\\d observations\" 2>&1")
print("\n=== OBSERVATIONS TABLE ===")
print(out[:500])

# Check for evidence table
_, out, _ = run("PGPASSWORD='Precursor@2026!' psql -U bmkg -d pocc -h localhost -c \"\\d evidence\" 2>&1")
print("\n=== EVIDENCE TABLE ===")
print(out[:500])

# Check laws runtime dirs
_, out, _ = run("ls /opt/pimes/laws/runtime/validation/pdac/observations/ 2>/dev/null || echo 'no obs dir'")
print("\n=== OBSERVATIONS DIR ===")
print(out[:500])

# Check for ORR/evidence artifacts
_, out, _ = run("ls /opt/pimes/laws/runtime/ 2>/dev/null || echo 'no runtime'")
print("\n=== RUNTIME DIR ===")
print(out[:500])

c.close()
