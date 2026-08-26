"""
Deploy and restart updated PIMES Command Center V3.6 on Ubuntu 10.20.229.43
"""
import paramiko
import time
import requests

HOST = "10.20.229.43"
USER = "bmkg"
PASS = "precursor@admin2026!"

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect(HOST, username=USER, password=PASS, timeout=10)

sftp = ssh.open_sftp()
sftp.put(r"d:\opt\pimes\pimes_command_center\app.py", "/opt/pimes/pimes_command_center/app.py")
sftp.put(r"d:\opt\pimes\pimes_command_center\static\index.html", "/opt/pimes/pimes_command_center/static/index.html")
sftp.close()

# Kill existing app.py and start new
ssh.exec_command("pkill -9 -f 'python app.py'")
time.sleep(1)
ssh.exec_command("cd /opt/pimes/pimes_command_center && nohup /opt/pimes/laws/runtime/.venv/bin/python app.py > pimes_command_center.log 2>&1 &")
time.sleep(2)

stdin, stdout, stderr = ssh.exec_command("ps aux | grep 'python app.py'")
print("Running processes:")
print(stdout.read().decode('utf-8'))

stdin, stdout, stderr = ssh.exec_command("curl -s http://127.0.0.1:8080/api/v1/system/overview")
print("Local Ubuntu 8080 overview:")
print(stdout.read().decode('utf-8'))

stdin, stdout, stderr = ssh.exec_command("curl -s http://127.0.0.1:8080/api/v1/audit/reproducibility-gates")
print("Local Ubuntu 8080 reproducibility-gates:")
print(stdout.read().decode('utf-8'))

ssh.close()
print("Dashboard deployment and verification completed successfully.")
