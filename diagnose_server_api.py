import paramiko

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect("10.20.229.43", username="bmkg", password="precursor@admin2026!", timeout=5)

cmds = [
    "curl -s http://127.0.0.1:8080/api/v1/daily-reports/latest",
    "curl -s http://127.0.0.1:8080/api/v1/daily-reports/2026-08-25",
    "curl -s http://127.0.0.1:8080/api/v1/daily-reports/available-dates",
    "ls -la /opt/pimes/pimes_command_center/data/",
    "systemctl status pimes-command-center.service --no-pager"
]

for cmd in cmds:
    print("=" * 60)
    print("CMD:", cmd)
    stdin, stdout, stderr = ssh.exec_command(cmd)
    out = stdout.read().decode().strip()
    err = stderr.read().decode().strip()
    print("OUT:\n", out[:500])
    if err:
        print("ERR:\n", err[:500])

ssh.close()
