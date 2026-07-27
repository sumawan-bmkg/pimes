#!/usr/bin/env python3
"""diag_loc.py — Debug LOC on production."""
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
    print(content[:1000])


rc, out, err = run("cat /etc/systemd/system/laws-ops-center.service 2>/dev/null || echo MISSING")
section("SERVICE FILE", out)

rc, out, _ = run("systemctl status laws-ops-center --no-pager 2>&1 || journalctl -u laws-ops-center --no-pager -n 20 2>&1")
section("SERVICE STATUS", out)

rc, out, _ = run("ls -la /opt/pimes/laws-ops-center/backend/")
section("BACKEND FILES", out)

rc, out, _ = run("cat /opt/pimes/laws-ops-center/loc.yaml 2>/dev/null || echo MISSING")
section("CONFIG", out)

rc, out, _ = run("command -v python3 && python3 --version")
section("PYTHON", out)

rc, out, _ = run("pip3 list 2>/dev/null | grep -i -E 'fastapi|uvicorn|asyncpg|pyyaml|httpx|jwt'")
section("DEPS", out)

rc, out, _ = run("cd /opt/pimes/laws-ops-center && python3 -c 'import sys; sys.path.insert(0,\"backend\"); from main import app; print(\"OK: app imported\")' 2>&1")
section("IMPORT TEST", out)

c.close()
print("\n=== DONE ===")
