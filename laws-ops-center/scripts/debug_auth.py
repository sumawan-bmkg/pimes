#!/usr/bin/env python3
"""Debug auth middleware."""
import paramiko, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from paramiko import AutoAddPolicy

c = paramiko.SSHClient()
c.set_missing_host_key_policy(AutoAddPolicy())
c.connect("10.20.229.43", username="bmkg", password="precursor@admin2026!")

def run(cmd):
    _, s, _ = c.exec_command(cmd)
    return s.read().decode(errors="replace")

# Test login
import json
login_data = json.dumps({"username": "operator", "password": "ops2026"})
print("LOGIN DATA:", login_data)

_, s, _ = c.exec_command(
    'curl -s -X POST -H "Content-Type: application/json" '
    "-d '" + login_data + "' "
    "http://localhost:9000/api/auth/login"
)
login_resp = s.read().decode(errors="replace")
print("LOGIN RESPONSE:", login_resp[:500])

# Check if token is there
try:
    token = json.loads(login_resp).get("access_token", "")
    print("TOKEN:", token[:50] if token else "EMPTY")
except Exception as e:
    print("TOKEN PARSE ERROR:", e)
    token = ""

# Test unauthenticated access
_, s, _ = c.exec_command("curl -s -w '\\n%{http_code}' http://localhost:9000/api/executive")
print("EXEC (no auth):", s.read().decode(errors="replace")[:300])

# Check auth.py source
_, s, _ = c.exec_command("cat /opt/pimes/laws-ops-center/backend/auth.py")
print("AUTH.PY:\n", s.read().decode(errors="replace")[:1000])

# Check main.py auth middleware
_, s, _ = c.exec_command("cat /opt/pimes/laws-ops-center/backend/main.py | head -90")
print("MAIN.PY:\n", s.read().decode(errors="replace")[:1500])

c.close()
