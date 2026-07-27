#!/usr/bin/env python3
"""deploy_sprint5.py — Deploy Sprint 5 (stations, timeline, resources, export)."""
import paramiko, time
from paramiko import AutoAddPolicy

SRV = "10.20.229.43"
USER = "bmkg"
PASS = "precursor@admin2026!"
REMOTE = "/opt/pimes/laws-ops-center"
LOCAL = r"d:\opt\pimes\laws-ops-center"

FILES = [
    "backend/main.py",
    "backend/routes/sprint5.py",
    "frontend/js/loc.js",
    "frontend/css/loc.css",
]

c = paramiko.SSHClient()
c.set_missing_host_key_policy(AutoAddPolicy())
c.connect(SRV, username=USER, password=PASS)

sf = c.open_sftp()
for f in FILES:
    local = LOCAL + "\\" + f.replace("/", "\\")
    remote = REMOTE + "/" + f
    sf.put(local, remote)
    print("Uploaded " + f)
sf.close()

pw = PASS
_, s, _ = c.exec_command("echo '{}' | sudo -S systemctl restart laws-ops-center".format(pw))
rc = s.channel.recv_exit_status()
print("Restart rc={}".format(rc))
time.sleep(4)

endpoints = [
    ("stations/health", "/api/stations/health"),
    ("governance/timeline", "/api/governance/timeline"),
    ("resource", "/api/resource"),
    ("export/evidence", "/api/export/evidence"),
    ("stations/TNG", "/api/stations/TNG"),
]
for name, ep in endpoints:
    _, s, _ = c.exec_command("curl -s http://localhost:9000" + ep)
    out = s.read().decode(errors="replace")[:200]
    print("{}: {}".format(name, out[:100]))

c.close()
print("DONE")
