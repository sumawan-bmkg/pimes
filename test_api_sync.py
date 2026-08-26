import time, paramiko

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect('10.20.229.43', username='bmkg', password='precursor@admin2026!', timeout=10)

sftp = ssh.open_sftp()
sftp.put(r'd:\opt\pimes\pimes_command_center\app.py', '/opt/pimes/pimes_command_center/app.py')
sftp.put(r'd:\opt\pimes\pimes_command_center\static\index.html', '/opt/pimes/pimes_command_center/static/index.html')
sftp.put(r'd:\opt\pimes\audit\M601_M900_EVENT_LEVEL_RECONCILIATION\01_CANONICAL_12_COLUMN_EVENT_TABLE.csv', '/opt/pimes/audit/M601_M900_EVENT_LEVEL_RECONCILIATION/01_CANONICAL_12_COLUMN_EVENT_TABLE.csv')
sftp.close()

stdin, stdout, stderr = ssh.exec_command('echo precursor@admin2026! | sudo -S systemctl restart pimes-command-center.service')
stdout.read()

time.sleep(2.5)

stdin, stdout, stderr = ssh.exec_command('curl -s "http://127.0.0.1:8080/api/v1/reconciliation/canonical-events?limit=2"')
print('Canonical events API response:')
print(stdout.read().decode('utf-8'))

ssh.close()
