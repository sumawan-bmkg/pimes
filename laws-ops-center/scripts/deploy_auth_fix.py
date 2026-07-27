#!/usr/bin/env python3
"""Deploy auth middleware fix."""
import paramiko, time, json
from paramiko import AutoAddPolicy

c = paramiko.SSHClient()
c.set_missing_host_key_policy(AutoAddPolicy())
c.connect("10.20.229.43", username="bmkg", password="precursor@admin2026!")

sf = c.open_sftp()
sf.put(r"d:\opt\pimes\laws-ops-center\backend\main.py", "/opt/pimes/laws-ops-center/backend/main.py")
sf.close()
print("Uploaded main.py")

pw = "precursor@admin2026!"
_, s, _ = c.exec_command("echo '{}' | sudo -S systemctl restart laws-ops-center".format(pw))
rc = s.channel.recv_exit_status()
print("Restart rc={}".format(rc))
time.sleep(4)

# 1. Public endpoints (should still work)
_, s, _ = c.exec_command("curl -s http://localhost:9000/api/health")
print("health:", s.read().decode(errors="replace")[:100])
_, s, _ = c.exec_command("curl -s http://localhost:9000/api/config")
print("config:", s.read().decode(errors="replace")[:100])

# 2. Unauthenticated access to protected route (should 401)
_, s, _ = c.exec_command("curl -s -w '\n%{http_code}' http://localhost:9000/api/executive")
print("exec no auth:", s.read().decode(errors="replace")[:200])

# 3. Login (get token with both fields)
_, s, _ = c.exec_command("""curl -s -X POST -H "Content-Type: application/json" -d '{"username":"operator","password":"ops2026"}' http://localhost:9000/api/auth/login""")
login_resp = s.read().decode(errors="replace")
print("login:", login_resp[:200])
try:
    token = json.loads(login_resp).get("access_token", "")
    print("token:", token[:30])
except:
    token = ""

# 4. Authenticated endpoint
if token:
    _, s, _ = c.exec_command('curl -s -H "Authorization: Bearer ' + token + '" http://localhost:9000/api/executive')
    print("exec auth:", s.read().decode(errors="replace")[:200])

# 5. Invalid token
_, s, _ = c.exec_command('curl -s -w "\n%{http_code}" -H "Authorization: Bearer FAKE_TOKEN" http://localhost:9000/api/executive')
print("exec bad token:", s.read().decode(errors="replace")[:200])

c.close()
