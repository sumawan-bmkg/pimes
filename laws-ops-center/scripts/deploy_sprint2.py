#!/usr/bin/env python3
"""Add services endpoint to LOC backend, update frontend for Sprint 2."""
import paramiko, sys, time, os
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from paramiko import AutoAddPolicy

SRV = "10.20.229.43"
USER = "bmkg"
PASS = "precursor@admin2026!"
REMOTE = "/opt/pimes/laws-ops-center"
LOCAL = r"d:\opt\pimes\laws-ops-center"

# Files to update
UPLOAD_FILES = [
    "backend/routes/executive.py",
    "frontend/js/loc.js",
    "frontend/css/loc.css",
]

c = paramiko.SSHClient()
c.set_missing_host_key_policy(AutoAddPolicy())
c.connect(SRV, username=USER, password=PASS)

def run(cmd):
    _, s, e = c.exec_command(cmd)
    rc = s.channel.recv_exit_status()
    return rc, s.read().decode(errors="replace"), e.read().decode(errors="replace")

def upload(local, remote):
    remote = REMOTE + "/" + f.replace("\\", "/")
    sftp.put(local, remote)
    sftp.close()
    print("  Uploaded " + os.path.basename(local))

# Upload updated files
for f in UPLOAD_FILES:
    upload(os.path.join(LOCAL, f), os.path.join(REMOTE, f))

print("Files uploaded")

# Restart service
pw = PASS
run("echo '{}' | sudo -S systemctl restart laws-ops-center".format(pw))
time.sleep(3)

# Health check
rc, out, _ = run("curl -s http://localhost:9000/api/health")
print("Health: " + out[:200])

rc, out, _ = run("curl -s http://localhost:9000/api/executive")
print("Executive: " + out[:300])

rc, out, _ = run("curl -s http://localhost:9000/api/services")
print("Services: " + out[:300])

c.close()
print("DONE")
