#!/usr/bin/env python3
"""deploy_loc_systemd.py — Set up systemd service for LOC on production."""
import paramiko, time
from paramiko import AutoAddPolicy

SRV = "10.20.229.43"
USER = "bmkg"
PASS = "precursor@admin2026!"
REMOTE = "/opt/pimes/laws-ops-center"

c = paramiko.SSHClient()
c.set_missing_host_key_policy(AutoAddPolicy())
c.connect(SRV, username=USER, password=PASS)


def run(cmd):
    _, s, e = c.exec_command(cmd)
    rc = s.channel.recv_exit_status()
    return rc, s.read().decode(), e.read().decode()


# Service file already exists at /tmp/laws-ops-center.service
# Copy to /etc/systemd/system using sudo with password pipe
pw = PASS

cmds = [
    'echo "{}" | sudo -S cp /tmp/laws-ops-center.service /etc/systemd/system/laws-ops-center.service'.format(pw),
    'echo "{}" | sudo -S systemctl daemon-reload'.format(pw),
    'echo "{}" | sudo -S systemctl enable laws-ops-center'.format(pw),
    'echo "{}" | sudo -S systemctl restart laws-ops-center'.format(pw),
]

for cmd in cmds:
    rc, out, err = run(cmd)
    print("CMD: {}".format(cmd[:60]))
    print("  rc={} out={} err={}".format(rc, out[:100], err[:100]))

time.sleep(4)

rc, out, _ = run("curl -s http://localhost:9000/api/health")
print("\nHealth: {}".format(out[:200]))

rc, out, _ = run('echo "{}" | sudo -S systemctl status laws-ops-center --no-pager --lines=5'.format(pw))
print("Status:\n{}".format(out[:500]))

c.close()
print("DONE")
