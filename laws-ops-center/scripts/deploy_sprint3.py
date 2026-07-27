#!/usr/bin/env python3
"""deploy_sprint3.py — Deploy Sprint 3 (analytics) to production."""
import paramiko, time
from paramiko import AutoAddPolicy

SRV = "10.20.229.43"
USER = "bmkg"
PASS = "precursor@admin2026!"
REMOTE = "/opt/pimes/laws-ops-center"
LOCAL = r"d:\opt\pimes\laws-ops-center"

FILES = [
    "backend/main.py",
    "backend/routes/executive.py",
    "backend/routes/analytics.py",
    "frontend/js/loc.js",
    "frontend/index.html",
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

_, s, _ = c.exec_command("curl -s http://localhost:9000/api/health")
print("Health: " + s.read().decode(errors="replace")[:200])

_, s, _ = c.exec_command("curl -s http://localhost:9000/api/trend/hourly")
print("Hourly: " + s.read().decode(errors="replace")[:300])

_, s, _ = c.exec_command("curl -s http://localhost:9000/api/trend/worker")
print("Worker: " + s.read().decode(errors="replace")[:300])

c.close()
print("DONE")
