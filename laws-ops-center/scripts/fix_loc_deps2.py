#!/usr/bin/env python3
"""fix_loc_deps2.py — Install LOC deps with --user flag."""
import paramiko, sys, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from paramiko import AutoAddPolicy

c = paramiko.SSHClient()
c.set_missing_host_key_policy(AutoAddPolicy())
c.connect("10.20.229.43", username="bmkg", password="precursor@admin2026!")

def run(cmd):
    _, s, e = c.exec_command(cmd)
    rc = s.channel.recv_exit_status()
    return rc, s.read().decode(errors="replace"), e.read().decode(errors="replace")

pw = "precursor@admin2026!"

# Install as user (no sudo needed)
rc, out, err = run("pip install fastapi uvicorn[standard] asyncpg httpx --user 2>&1")
print("PIP INSTALL rc={}".format(rc))
print(out[:800])
if err: print("ERR: " + err[:300])

# Verify
rc, out, _ = run("/usr/bin/python3 -c 'import fastapi, uvicorn, asyncpg, yaml, httpx, jwt; print(\"OK\")' 2>&1")
print("VERIFY: " + out[:200])

# Restart
rc, out, err = run("echo '{}' | sudo -S systemctl restart laws-ops-center".format(pw))
print("RESTART rc={}".format(rc))

time.sleep(4)

# Health
rc, out, _ = run("curl -s http://localhost:9000/api/health")
print("HEALTH: " + out[:200])

# Status
rc, out, _ = run("systemctl status laws-ops-center --no-pager --lines=5 2>&1")
print("STATUS:\n" + out[:500])

c.close()
print("DONE")
