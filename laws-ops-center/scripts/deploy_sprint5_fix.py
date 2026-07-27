#!/usr/bin/env python3
"""Quick deploy fixed sprint5.py only."""
import paramiko, time
from paramiko import AutoAddPolicy

c = paramiko.SSHClient()
c.set_missing_host_key_policy(AutoAddPolicy())
c.connect("10.20.229.43", username="bmkg", password="precursor@admin2026!")

sf = c.open_sftp()
sf.put(r"d:\opt\pimes\laws-ops-center\backend\routes\sprint5.py", "/opt/pimes/laws-ops-center/backend/routes/sprint5.py")
sf.close()
print("Uploaded sprint5.py")

pw = "precursor@admin2026!"
c.exec_command("echo '{}' | sudo -S systemctl restart laws-ops-center".format(pw))
time.sleep(4)

_, s, _ = c.exec_command("curl -s http://localhost:9000/api/resource")
print("resource:", s.read().decode(errors="replace")[:200])

_, s, _ = c.exec_command("curl -s http://localhost:9000/api/export/evidence")
print("export:", s.read().decode(errors="replace")[:200])

c.close()
print("DONE")
