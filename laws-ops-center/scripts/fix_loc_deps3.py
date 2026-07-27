#!/usr/bin/env python3
"""fix_loc_deps3.py — Install LOC deps via uv or pipx."""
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

# Check available pythons
rc, out, _ = run("which uv 2>/dev/null && uv --version || echo 'no uv'")
print("UV: " + out[:200])

# Try using uv to install
rc, out, err = run("cd /opt/pimes/laws-ops-center && uv add fastapi uvicorn asyncpg pyyaml httpx PyJWT 2>&1 || echo 'uv failed'")
print("UV ADD: rc={} {}".format(rc, out[:500]))

# If that fails, check pipx
if rc != 0:
    rc, out, _ = run("pipx install fastapi uvicorn asyncpg httpx 2>&1")
    print("PIPX: rc={} {}".format(rc, out[:300]))

# Check if uv created a .venv
rc, out, _ = run("ls -la /opt/pimes/laws-ops-center/.venv/bin/python 2>/dev/null || echo 'no venv'")
print("VENV: " + out[:200])

# Change service to use uv-managed python if venv exists
if "no venv" not in out:
    # Update service file
    rc, out, err = run("echo '{}' | sudo -S sed -i 's|/usr/bin/python3|/opt/pimes/laws-ops-center/.venv/bin/python|g' /etc/systemd/system/laws-ops-center.service && echo '{}' | sudo -S systemctl daemon-reload && echo '{}' | sudo -S systemctl restart laws-ops-center".format(pw, pw, pw))
    print("SERVICE UPDATE: rc={} {}".format(rc, err[:200]))
else:
    # Alternative: use pip with --break-system-packages via sudo properly
    rc, out, err = run("sudo -S /usr/bin/python3 -m pip install fastapi uvicorn[standard] asyncpg httpx --break-system-packages <<< '{}' 2>&1".format(pw))
    print("PIP SUDO: rc={} {}".format(rc, out[:400]))

time.sleep(4)
rc, out, _ = run("curl -s http://localhost:9000/api/health")
print("HEALTH: " + out[:200])
rc, out, _ = run("systemctl status laws-ops-center --no-pager --lines=5 2>&1")
print("STATUS:\n" + out[:500])
c.close()
print("DONE")
