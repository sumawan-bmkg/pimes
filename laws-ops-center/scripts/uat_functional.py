#!/usr/bin/env python3
"""Phase 5.5 UAT — Functional Test (pure Python, no bash)."""
import paramiko, json, time, sys, re
from paramiko import AutoAddPolicy

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
SRV = "10.20.229.43"; USER = "bmkg"; PASS = "precursor@admin2026!"

c = paramiko.SSHClient(); c.set_missing_host_key_policy(AutoAddPolicy())
c.connect(SRV, username=USER, password=PASS)

def run_cmd(cmd):
    """Execute shell command on remote, return stdout."""
    _, s, e = c.exec_command(cmd)
    rc = s.channel.recv_exit_status()
    return s.read().decode(errors="replace"), e.read().decode(errors="replace"), rc

def curl(url, method="GET", data="", token="", extra_headers=""):
    """Execute curl on remote, return (http_status, latency_s, body)."""
    cmd = f'curl -s -w "\\n%{{http_code}}\\n%{{time_total}}"'
    if method == "POST":
        cmd += f' -X POST -H "Content-Type: application/json" -d \'{data}\''
    if token:
        cmd += f' -H "Authorization: Bearer {token}"'
    cmd += f' "{url}"'
    out, err, rc = run_cmd(cmd)
    lines = out.strip().split("\n")
    if len(lines) >= 3:
        body = "\n".join(lines[:-2])
        status = lines[-2].strip()
        latency = float(lines[-1].strip())
    else:
        body = out; status = str(rc); latency = 0
    return status, latency, body

results = []

def test(name, url, method="GET", data="", token="", expect_401=False):
    status, latency, body = curl(url, method, data, token)
    try:
        json.loads(body)
        json_ok = True
    except Exception:
        json_ok = False
    
    if expect_401:
        print(f"[AUTH-CHECK] {name}: status={status}, expected 401")
        verdict = "PASS" if status in ("401", "403") else "FAIL"
    else:
        # PASS if 2xx
        s_int = int(status) if status.isdigit() else 0
        if 200 <= s_int < 300:
            verdict = "PASS"
        elif s_int == 0:
            verdict = "FAIL (no response)"
        else:
            verdict = f"FAIL (HTTP {status})"
    
    results.append({
        "name": name, "status": status, "latency_s": round(latency, 3),
        "json_valid": json_ok, "verdict": verdict,
        "body_preview": body[:150],
    })
    return status, body

print("=" * 70)
print("  PHASE 5.5 — UAT FUNCTIONAL TEST")
print("=" * 70)

# 1. Public endpoints
test("1. GET /health", "http://localhost:9000/api/health")
test("2. GET /config", "http://localhost:9000/api/config")

# 2. Auth — login
status, body = test("3. POST /auth/login (valid)", "http://localhost:9000/api/auth/login",
                   "POST", '{"username":"operator","password":"ops2026"}')
try:
    token = json.loads(body).get("access_token", "")
except Exception:
    token = ""
print(f"   Token obtained: {'YES' if token else 'NO'}")

# 3. Unauthenticated access checks
test("4. No token /executive (expect 401)", "http://localhost:9000/api/executive", expect_401=True)
test("5. No token /pipeline (expect 401)", "http://localhost:9000/api/pipeline", expect_401=True)
test("6. No token /governance/evidence (expect 401)", "http://localhost:9000/api/governance/evidence", expect_401=True)
test("7. Invalid token /executive", "http://localhost:9000/api/executive", token="INVALID_TOKEN_XYZ", expect_401=True)

# 4. Authenticated endpoints (if token available)
if token:
    auth_eps = [
        "executive", "executive/mini", "pipeline", "services",
        "trend/hourly", "trend/daily", "trend/worker", "trend/sla",
        "governance/summary", "governance/evidence", "governance/observations",
        "governance/decisions", "governance/timeline",
        "stations/health", "stations/TNG", "resource", "export/evidence",
    ]
    for i, ep in enumerate(auth_eps, 8):
        test(f"{i}. GET /{ep}", f"http://localhost:9000/api/{ep}", token=token)

    # Edge cases
    next_i = len(auth_eps) + 8
    test(f"{next_i}. GET /stations/NONEXIST", "http://localhost:9000/api/stations/NONEXIST", token=token)
    next_i += 1
    test(f"{next_i}. POST /pipeline (read-only)", "http://localhost:9000/api/pipeline",
         method="POST", data='{"test":"injection"}', token=token)
else:
    print("\n[!] No token — skipping authenticated endpoints")

# ── RESULTS ──
print(f"\n{'':─^70}")
print(f"{'RESULT SUMMARY':^70}")
print(f"{'':─^70}")
print(f"{'#':<3} {'NAME':<45} {'HTTP':>4} {'TIME':>7} {'JSON':>4} {'VERDICT':<10}")
print(f"{'':─<70}")
pass_count = 0; fail_count = 0
for r in results:
    label = r['name'].split('. ', 1)[1] if '. ' in r['name'] else r['name']
    print(f"{r['name'].split('.')[0]:<3} {label:<45} {r['status']:>4} {r['latency_s']:>6.3f}s {'Y' if r['json_valid'] else 'N':>4} {r['verdict']:<10}")
    if 'PASS' in r['verdict']:
        pass_count += 1
    else:
        fail_count += 1
print(f"{'':─<70}")
print(f"  TOTAL: {len(results)}  |  PASS: {pass_count}  |  FAIL: {fail_count}")

report = {
    "phase": "5.5", "test_type": "functional",
    "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    "total": len(results), "pass": pass_count, "fail": fail_count,
    "results": [
        {"name": r["name"], "status": r["status"], "latency_s": r["latency_s"],
         "json_valid": r["json_valid"], "verdict": r["verdict"]}
        for r in results
    ]
}
rpath = r"d:\opt\pimes\laws-ops-center\uat_functional_report.json"
with open(rpath, "w") as f:
    json.dump(report, f, indent=2)
print(f"\nReport: {rpath}")
c.close()
