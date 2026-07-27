#!/usr/bin/env python3
"""verify_loc.py — Check LOC endpoints on production."""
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

# Executive API
rc, out, _ = run("curl -s http://localhost:9000/api/executive")
print("=== EXECUTIVE ===")
print(out[:500])

# Pipeline API
rc, out, _ = run("curl -s http://localhost:9000/api/pipeline")
print("\n=== PIPELINE ===")
print(out[:500])

# Index page
rc, out, _ = run("curl -s -o /dev/null -w '%{http_code}' http://localhost:9000/")
print("\n=== INDEX HTTP ===")
print(out[:100])

# Health
rc, out, _ = run("curl -s http://localhost:9000/api/health")
print("\n=== HEALTH ===")
print(out[:200])

c.close()
print("\n=== DONE ===")
