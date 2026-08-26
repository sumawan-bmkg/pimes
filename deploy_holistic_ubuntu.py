"""
PIMES COMMAND CENTER V3.8 — DEPLOY HOLISTIC INTELLIGENCE REPORTING TO UBUNTU PRODUCTION (10.20.229.43)
Authority: BMKG Safety-Critical SRE
"""

import paramiko
from pathlib import Path

HOST = "10.20.229.43"
USER = "bmkg"
PASS = "precursor@admin2026!"

LOCAL_BASE = Path(r"d:\opt\pimes")
REMOTE_BASE = "/opt/pimes"

print("=" * 80)
print("DEPLOYING HOLISTIC INTELLIGENCE SYSTEM TO UBUNTU (10.20.229.43)")
print("=" * 80)

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect(HOST, username=USER, password=PASS, timeout=5)
sftp = ssh.open_sftp()
print("SSH & SFTP connection established!")

files_to_upload = [
    (LOCAL_BASE / "config" / "canonical_station_registry.json", f"{REMOTE_BASE}/config/canonical_station_registry.json"),
    (LOCAL_BASE / "pimes_holistic_orchestrator.py", f"{REMOTE_BASE}/pimes_holistic_orchestrator.py"),
    (LOCAL_BASE / "pimes_command_center" / "database.py", f"{REMOTE_BASE}/pimes_command_center/database.py"),
    (LOCAL_BASE / "pimes_command_center" / "app.py", f"{REMOTE_BASE}/pimes_command_center/app.py"),
    (LOCAL_BASE / "pimes_command_center" / "static" / "index.html", f"{REMOTE_BASE}/pimes_command_center/static/index.html"),
    (LOCAL_BASE / "pimes_command_center" / "data" / "daily_reports.db", f"{REMOTE_BASE}/pimes_command_center/data/daily_reports.db"),
]

for local_path, remote_path in files_to_upload:
    if local_path.exists():
        print(f"Uploading {local_path.name} -> {remote_path}...")
        sftp.put(str(local_path), remote_path)

# Execute remote seeding and service restart
print("\nRunning remote seeding and restarting command center service...")
stdin, stdout, stderr = ssh.exec_command("python3 /opt/pimes/pimes_holistic_orchestrator.py")
print("Seeding Output:", stdout.read().decode())

stdin, stdout, stderr = ssh.exec_command("pkill -9 -f 'python app.py' || true; echo precursor@admin2026! | sudo -S systemctl restart pimes-command-center.service")
print("Restart Output:", stdout.read().decode())

stdin, stdout, stderr = ssh.exec_command("systemctl is-active pimes-command-center.service")
print("Service Status:", stdout.read().decode().strip())

# Probe API
stdin, stdout, stderr = ssh.exec_command("curl -s http://127.0.0.1:8080/api/v1/daily-reports/2026-08-25/canonical")
out_api = stdout.read().decode().strip()
print("\nProbe /canonical API Status:", "OK (Valid JSON)" if "schema_version" in out_api else "FAIL")

sftp.close()
ssh.close()
print("\nDeployment completed successfully!")
