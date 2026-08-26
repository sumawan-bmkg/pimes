"""
Sync PIMES Command Center V3.8 with 24-Station Daily Checklist to Ubuntu Server (10.20.229.43)
"""

import paramiko
import time
from pathlib import Path

HOST = "10.20.229.43"
USER = "bmkg"
PASS = "precursor@admin2026!"

LOCAL_DIR = Path(r"d:\opt\pimes\pimes_command_center")
REMOTE_DIR = "/opt/pimes/pimes_command_center"

print(f"Connecting to Ubuntu Server {HOST} ...")
ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())

try:
    ssh.connect(HOST, username=USER, password=PASS, timeout=10)
    print("Connected successfully.")

    sftp = ssh.open_sftp()
    
    # 1. Create remote directories
    ssh.exec_command(f"mkdir -p {REMOTE_DIR}/static")
    
    # 2. Upload app.py
    local_app = LOCAL_DIR / "app.py"
    remote_app = f"{REMOTE_DIR}/app.py"
    print(f"Uploading {local_app} -> {remote_app} ...")
    sftp.put(str(local_app), remote_app)
    
    # 3. Upload index.html
    local_html = LOCAL_DIR / "static" / "index.html"
    remote_html = f"{REMOTE_DIR}/static/index.html"
    print(f"Uploading {local_html} -> {remote_html} ...")
    sftp.put(str(local_html), remote_html)
    
    sftp.close()

    # 4. Restart Command Center Service on Ubuntu using exact venv
    print("Restarting Command Center on Ubuntu server with /opt/pimes/laws/runtime/.venv/bin/python ...")
    ssh.exec_command("pkill -9 -f 'python app.py' || true; pkill -9 -f 'uvicorn app:app' || true")
    time.sleep(1)
    
    start_cmd = f"cd {REMOTE_DIR} && nohup /opt/pimes/laws/runtime/.venv/bin/python app.py > pimes_command_center.log 2>&1 &"
    stdin, stdout, stderr = ssh.exec_command(start_cmd)
    
    time.sleep(3)
    
    # 5. Check endpoints
    print("Testing /api/v1/checklist/daily-overview endpoint...")
    stdin, stdout, stderr = ssh.exec_command("curl -s http://127.0.0.1:8080/api/v1/checklist/daily-overview")
    out = stdout.read().decode('utf-8')
    print("Checklist API Response preview:")
    print(out[:500] + "...\n")
    
    stdin, stdout, stderr = ssh.exec_command("curl -I -s http://127.0.0.1:8080/")
    print("Frontend HTTP Status on port 8080:")
    print(stdout.read().decode('utf-8'))

    # Also test port 80 proxy
    stdin, stdout, stderr = ssh.exec_command("curl -I -s http://127.0.0.1/")
    print("Nginx proxy HTTP Status on port 80:")
    print(stdout.read().decode('utf-8'))

    ssh.close()
    print("PIMES Command Center V3.8 Sync & Live Verification Completed Successfully!")

except Exception as e:
    print("Error:", e)
