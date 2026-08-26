"""
Verify active timers and services on Ubuntu server 10.20.229.43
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

run_cmd("systemctl list-timers --no-pager")
run_cmd("systemctl status pimes-daily-cycle.timer --no-pager")
run_cmd("tail -n 15 /opt/pimes/laws/logs/daily_cycle.log || true")

ssh.close()
