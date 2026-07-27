#!/usr/bin/env python3
"""fix_loc_venv.py — Create venv, install deps, update systemd."""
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

def section(title, content):
    print("\n=== {} ===".format(title))
    print(content[:1000])

pw = "precursor@admin2026!"

# 1. Create venv
print("Creating venv...")
rc, out, err = run("cd /opt/pimes/laws-ops-center && python3 -m venv .venv")
section("VENV CREATE", "rc={} {}".format(rc, err[:300] if err else "ok"))

# 2. Install deps in venv
print("Installing deps in venv...")
rc, out, err = run("/opt/pimes/laws-ops-center/.venv/bin/pip install fastapi uvicorn asyncpg pyyaml httpx PyJWT 2>&1")
section("PIP INSTALL", "rc={}\n{}".format(rc, out[:600]))
if err:
    section("PIP ERR", err[:300])

# 3. Verify imports
rc, out, _ = run("/opt/pimes/laws-ops-center/.venv/bin/python -c 'import fastapi, uvicorn, asyncpg, yaml, httpx, jwt; print(\"All imports OK\")' 2>&1")
section("VERIFY", out[:300])

# 4. Update systemd service to use venv python
new_exec = "ExecStart=/opt/pimes/laws-ops-center/.venv/bin/python -m uvicorn backend.main:app --host 0.0.0.0 --port 9000"
cmd = "echo '{}' | sudo -S sed -i 's|ExecStart=.*|{}|g' /etc/systemd/system/laws-ops-center.service".format(pw, new_exec)
rc, out, err = run(cmd)
section("SVC UPDATE", "rc={} {}".format(rc, err[:200]))

rc, out, err = run("echo '{}' | sudo -S systemctl daemon-reload".format(pw))
section("RELOAD", "rc={} {}".format(rc, err[:200]))

# 5. Restart
rc, out, err = run("echo '{}' | sudo -S systemctl restart laws-ops-center".format(pw))
section("RESTART", "rc={} {}".format(rc, err[:200]))

time.sleep(5)

# 6. Health check
rc, out, _ = run("curl -s http://localhost:9000/api/health")
section("HEALTH", out[:300])

rc, out, _ = run("systemctl status laws-ops-center --no-pager --lines=8 2>&1")
section("STATUS", out[:600])

c.close()
print("\n=== DONE ===")
