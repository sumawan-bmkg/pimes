"""
Inspect station configuration and schedulers on Ubuntu server 10.20.229.43
"""
import paramiko

HOST = "10.20.229.43"
USER = "bmkg"
PASS = "precursor@admin2026!"

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect(HOST, username=USER, password=PASS, timeout=10)

def run_cmd(cmd):
    print(f"=== {cmd} ===")
    stdin, stdout, stderr = ssh.exec_command(cmd)
    out = stdout.read().decode('utf-8')
    err = stderr.read().decode('utf-8')
    if out: print(out)
    if err: print("ERR:", err)

run_cmd("ls -la /opt/pimes/laws/runtime")
run_cmd("ls -la /opt/pimes/h5")
run_cmd("cat /opt/pimes/laws/inference_v95.py | head -n 40")
run_cmd("systemctl status pimes-inference.service --no-pager || true")
run_cmd("systemctl status pimes-inference.timer --no-pager || true")
run_cmd("systemctl status pimes-phase4-shadow.service --no-pager || true")

ssh.close()
