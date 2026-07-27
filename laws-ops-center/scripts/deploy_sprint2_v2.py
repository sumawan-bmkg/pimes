#!/usr/bin/env python3
"""deploy_sprint2_v2.py — Upload Sprint 2 files + restart LOC."""
import paramiko, time
from paramiko import AutoAddPolicy

SRV = "10.20.229.43"
USER = "bmkg"
PASS = "precursor@admin2026!"
REMOTE = "/opt/pimes/laws-ops-center"
LOCAL = r"d:\opt\pimes\laws-ops-center"

FILES = [
    "backend/routes/executive.py",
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
_, s, e = c.exec_command("echo '{}' | sudo -S systemctl restart laws-ops-center".format(pw))
rc = s.channel.recv_exit_status()
print("Restart rc={}".format(rc))

time.sleep(3)

_, s, _ = c.exec_command("curl -s http://localhost:9000/api/services")
rc = s.channel.recv_exit_status()
print("Services: " + s.read().decode(errors="replace")[:400])

_, s, _ = c.exec_command("curl -s http://localhost:9000/api/executive")
rc = s.channel.recv_exit_status()
print("Executive: " + s.read().decode(errors="replace")[:400])

c.close()
print("DONE")
