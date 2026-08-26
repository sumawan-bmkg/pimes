"""
Inspect apps, collectors, and shadow runners on Ubuntu server 10.20.229.43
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

run_cmd("ls -la /opt/pimes/apps || true")
run_cmd("cat /opt/pimes/apps/run_all_stations.py | head -n 40 || true")
run_cmd("ls -la /opt/pimes/pocc/collector || true")
run_cmd("ls -la /opt/pimes/phase4_deployment || true")
run_cmd("systemctl status pimes-phase4-shadow.service --no-pager || true")

ssh.close()
