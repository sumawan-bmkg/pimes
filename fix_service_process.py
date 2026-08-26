import sys
import paramiko

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect("10.20.229.43", username="bmkg", password="precursor@admin2026!", timeout=5)

# Kill any existing app.py or uvicorn
print("Terminating old python/uvicorn processes...")
stdin, stdout, stderr = ssh.exec_command("pkill -9 -f 'python app.py' || true; pkill -9 -f 'uvicorn' || true")
stdout.read()

# Restart systemd service
print("Restarting pimes-command-center.service via systemd...")
stdin, stdout, stderr = ssh.exec_command("echo precursor@admin2026! | sudo -S systemctl restart pimes-command-center.service")
print("Restart output:", stdout.read().decode())

# Wait 2 seconds
import time
time.sleep(2)

# Check active process and curl API
stdin, stdout, stderr = ssh.exec_command("curl -s http://127.0.0.1:8080/api/v1/daily-reports/latest")
out_api = stdout.read().decode().strip()
print("API TEST /api/v1/daily-reports/latest:")
print(out_api[:400])

ssh.close()
