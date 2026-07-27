#!/usr/bin/env python3
"""fix_loc_deps.py — Install LOC deps to system python3."""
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


def section(title, content):
    print("\n=== {} ===".format(title))
    print(content[:800])


# Install deps to system python3
print("Installing deps to system python3...")
pw = "precursor@admin2026!"

# Use pip with system python3
rc, out, err = run("echo '{}' | sudo -S /usr/bin/python3 -m pip install fastapi uvicorn[standard] asyncpg pyyaml httpx PyJWT --break-system-packages 2>&1".format(pw))
section("PIP INSTALL", "rc={}\n{}".format(rc, out[:800]))
if err:
    section("PIP ERR", err[:400])

# Verify
rc, out, _ = run("/usr/bin/python3 -c 'import fastapi, uvicorn, asyncpg, yaml, httpx, jwt; print(\"All imports OK\")' 2>&1")
section("VERIFY IMPORTS", out)

# Restart service
rc, out, err = run("echo '{}' | sudo -S systemctl restart laws-ops-center".format(pw))
section("RESTART", "rc={}\n{}".format(rc, err[:200] if err else "ok"))

import time
time.sleep(4)

# Health check
rc, out, _ = run("curl -s http://localhost:9000/api/health")
section("HEALTH", out[:300])

# Status
rc, out, _ = run("systemctl status laws-ops-center --no-pager --lines=5 2>&1")
section("STATUS", out[:500])

c.close()
print("\n=== DONE ===")
