import os
import time
import paramiko
from pathlib import Path

def sync_and_restart():
    hostname = '10.20.229.43'
    username = 'bmkg'
    password = 'precursor@admin2026!'

    print(f"Connecting to Ubuntu Server {hostname} ...")
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    ssh.connect(hostname, username=username, password=password, timeout=15)
    print("Connected successfully.")

    # Create remote reports directory
    ssh.exec_command('mkdir -p /opt/pimes/pimes_command_center/static/reports')

    sftp = ssh.open_sftp()
    
    local_app = r"d:\opt\pimes\pimes_command_center\app.py"
    remote_app = "/opt/pimes/pimes_command_center/app.py"
    print(f"Uploading {local_app} -> {remote_app} ...")
    sftp.put(local_app, remote_app)

    local_html = r"d:\opt\pimes\pimes_command_center\static\index.html"
    remote_html = "/opt/pimes/pimes_command_center/static/index.html"
    print(f"Uploading {local_html} -> {remote_html} ...")
    sftp.put(local_html, remote_html)

    # Upload all reports in static/reports/
    local_reports_dir = Path(r"d:\opt\pimes\pimes_command_center\static\reports")
    for f in local_reports_dir.iterdir():
        if f.is_file():
            remote_dest = f"/opt/pimes/pimes_command_center/static/reports/{f.name}"
            print(f"Uploading report {f.name} -> {remote_dest} ...")
            sftp.put(str(f), remote_dest)

    sftp.close()

    print("Restarting Command Center on Ubuntu server with /opt/pimes/laws/runtime/.venv/bin/python ...")
    ssh.exec_command('pkill -9 -f "python app.py" || true; pkill -9 -f "uvicorn app:app" || true')
    time.sleep(1)
    ssh.exec_command('cd /opt/pimes/pimes_command_center && nohup /opt/pimes/laws/runtime/.venv/bin/python app.py > pimes_command_center.log 2>&1 &')
    time.sleep(3)

    print("Testing /api/v1/detections/history endpoint...")
    _, stdout, _ = ssh.exec_command('curl -s http://127.0.0.1:8080/api/v1/detections/history')
    res = stdout.read().decode()
    print("Detections API Response preview:\n" + res[:400] + "...\n")

    print("Testing /api/v1/reports/list endpoint...")
    _, stdout, _ = ssh.exec_command('curl -s http://127.0.0.1:8080/api/v1/reports/list')
    res2 = stdout.read().decode()
    print("Reports API Response preview:\n" + res2[:400] + "...\n")

    print("Testing Frontend HTTP Status on port 8080:")
    _, stdout, _ = ssh.exec_command('curl -I http://127.0.0.1:8080/')
    print(stdout.read().decode())

    ssh.close()
    print("PIMES Command Center V3.8 Detection & Reports Update Synced Successfully!")

if __name__ == "__main__":
    sync_and_restart()
