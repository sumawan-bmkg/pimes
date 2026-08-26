import sys
import paramiko

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect("10.20.229.43", username="bmkg", password="precursor@admin2026!", timeout=5)

cmds = [
    "cat /etc/systemd/system/pimes-command-center.service",
    "ps aux | grep app.py",
    "grep -n 'daily-reports' /opt/pimes/pimes_command_center/app.py | head -n 10"
]

for cmd in cmds:
    print("=" * 60)
    print("CMD:", cmd)
    stdin, stdout, stderr = ssh.exec_command(cmd)
    print(stdout.read().decode('utf-8', errors='replace').strip())

ssh.close()
