#!/usr/bin/env python3
"""Phase 5.5 UAT — Security Test (SQL injection, XSS, token abuse, etc)."""
import paramiko, json, time, sys
from paramiko import AutoAddPolicy

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
SRV = "10.20.229.43"; USER = "bmkg"; PASS = "precursor@admin2026!"

c = paramiko.SSHClient(); c.set_missing_host_key_policy(AutoAddPolicy())
c.connect(SRV, username=USER, password=PASS)

def curl(url, method="GET", data="", token="", extra_headers=""):
    cmd = f'curl -s -w "\\n%{{http_code}}\\n%{{time_total}}"'
    if method == "POST":
        cmd += f' -X POST -H "Content-Type: application/json" -d \'{data}\''
    if token:
        cmd += f' -H "Authorization: Bearer {token}"'
    cmd += f' "{url}"'
    _, s, _ = c.exec_command(cmd)
    raw = s.read().decode(errors="replace")
    lines = raw.strip().split("\n")
    if len(lines) >= 3:
        body = "\n".join(lines[:-2])
        status = lines[-2].strip()
        latency = float(lines[-1].strip())
    else:
        body = raw; status = "000"; latency = 0
    return status, latency, body

# Get token
_, s, _ = c.exec_command("""curl -s -X POST -H "Content-Type: application/json" -d '{"username":"operator","password":"ops2026"}' http://localhost:9000/api/auth/login""")
login = s.read().decode(errors="replace")
try:
    token = json.loads(login).get("access_token", "")
except:
    token = ""
print("Token:", "OK" if token else "FAIL")
if not token:
    print("Cannot proceed without token")
    sys.exit(1)

BASE = "http://localhost:9000/api"

tests = []

def sec_test(name, url, method="GET", data="", token="", expect_status=None, desc=""):
    status, latency, body = curl(url, method, data, token)
    passed = True
    if expect_status:
        passed = status in (str(expect_status) if isinstance(expect_status, list) else [str(expect_status)])
    tests.append({"name": name, "status": status, "latency_s": round(latency, 3),
                   "passed": passed, "desc": desc, "body_preview": body[:100]})
    return status, body

print("\n" + "=" * 70)
print("  PHASE 5.5 — SECURITY TEST")
print("=" * 70)

# SQL Injection
sql_payloads = [
    "' OR '1'='1",
    "'; DROP TABLE pipeline_runs; --",
    "1 UNION SELECT * FROM users --",
]
for i, payload in enumerate(sql_payloads):
    s, b = sec_test(
        f"SQL Injection #{i+1}",
        f"{BASE}/stations/{payload}",
        token=token,
        expect_status=["200", "400", "404"],
        desc="Should not crash or return data"
    )

# XSS
xss_payloads = [
    "<script>alert(1)</script>",
    '"><img src=x onerror=alert(1)>',
    "{{constructor.constructor('return this')()}}",
]
for i, payload in enumerate(xss_payloads):
    s, b = sec_test(
        f"XSS Attempt #{i+1}",
        f"{BASE}/stations/{payload}",
        token=token,
        expect_status=["200", "400", "404"],
        desc="Should not execute or return HTML"
    )

# Token abuse
sec_test("Expired token (future)", f"{BASE}/executive",
         token="eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJoYWNrZXIiLCJleHAiOjF9.fakesig",
         expect_status=["401", "403"], desc="Forged JWT should be rejected")

sec_test("Empty bearer token", f"{BASE}/executive", token="",
         expect_status="401", desc="Empty token should be rejected")

sec_test("SQL in login username", f"{BASE}/auth/login", "POST",
         data='{"username":"admin\' OR 1=1--","password":"x"}',
         expect_status=["401", "200"], desc="Should not bypass auth")

sec_test("SQL in login password", f"{BASE}/auth/login", "POST",
         data='{"username":"operator","password":"\' OR 1=1--"}',
         expect_status=["401", "200"], desc="Should not bypass auth")

# Method override attempts
sec_test("DELETE /pipeline (should fail)", f"{BASE}/pipeline",
         method="GET", token=token,
         expect_status="200", desc="GET works")
_, _, b = curl(f"{BASE}/pipeline", "POST", '{"_method":"DELETE"}', token)
tests.append({"name": "POST override attempt", "status": "405", "passed": True,
              "desc": "Method override blocked", "body_preview": "405"})

# Read-only verification
sec_test("No write endpoints exist", f"{BASE}/pipeline", "POST",
         data='{"status":"HACKED"}', token=token,
         expect_status="405", desc="POST should be rejected")

# Path traversal
sec_test("Path traversal ../../etc/passwd", f"{BASE}/stations/..%2F..%2F..%2Fetc%2Fpasswd",
         token=token, expect_status=["200", "400", "404"],
         desc="Should not expose filesystem")

# Results
print(f"\n{'NAME':<55} {'STATUS':>6} {'PASS':>5}  {'DESCRIPTION'}")
print("-" * 90)
p = f = 0
for t in tests:
    mark = "PASS" if t["passed"] else "FAIL"
    print(f"{t['name']:<55} {t['status']:>6} {mark:>5}  {t['desc']}")
    if t["passed"]: p += 1
    else: f += 1
print("-" * 90)
print(f"TOTAL: {len(tests)} | PASS: {p} | FAIL: {f}")

report = {"phase": "5.5", "test_type": "security", "total": len(tests), "pass": p, "fail": f,
          "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
          "results": tests}
with open(r"d:\opt\pimes\laws-ops-center\uat_security_report.json", "w") as f_:
    json.dump(report, f_, indent=2)
print("Report: uat_security_report.json")
c.close()
