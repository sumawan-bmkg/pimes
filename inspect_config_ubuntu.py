"""
Inspect app.config and station mapping on Ubuntu server 10.20.229.43
"""
import paramiko
import sys

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

HOST = "10.20.229.43"
USER = "bmkg"
PASS = "precursor@admin2026!"

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect(HOST, username=USER, password=PASS, timeout=10)

def run_cmd(cmd):
    print(f"=== {cmd} ===")
    stdin, stdout, stderr = ssh.exec_command(cmd)
    out = stdout.read().decode('utf-8', errors='replace')
    err = stderr.read().decode('utf-8', errors='replace')
    if out: print(out)
    if err: print("ERR:", err)

run_cmd("cat /opt/pimes/laws/app/config.py | head -n 60")
run_cmd("cat /opt/pimes/laws/app/config.py | grep -A 35 'STATIONS'")
run_cmd("ls -la /opt/pimes/laws/h5 | head -n 30")
run_cmd("cat /etc/systemd/system/pimes-inference.service || true")
run_cmd("cat /etc/systemd/system/pimes-inference.timer || true")

ssh.close()
