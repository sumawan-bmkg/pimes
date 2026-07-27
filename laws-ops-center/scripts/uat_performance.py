#!/usr/bin/env python3
"""Phase 5.5 UAT — Performance Test. Hit each endpoint 3x, report avg latency."""
import paramiko, json, time, sys
from paramiko import AutoAddPolicy

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
SRV = "10.20.229.43"; USER = "bmkg"; PASS = "precursor@admin2026!"

c = paramiko.SSHClient(); c.set_missing_host_key_policy(AutoAddPolicy())
c.connect(SRV, username=USER, password=PASS)

_, s, _ = c.exec_command("""curl -s -X POST -H "Content-Type: application/json" -d '{"username":"operator","password":"ops2026"}' http://localhost:9000/api/auth/login""")
try: token = json.loads(s.read().decode(errors="replace")).get("access_token", "")
except: token = ""

def avg_latency(url, token="", n=3):
    total = 0
    for _ in range(n):
        cmd = f'curl -s -w "%{{time_total}}"'
        if token: cmd += f' -H "Authorization: Bearer {token}"'
        cmd += f' "{url}"'
        _, s, _ = c.exec_command(cmd)
        raw = s.read().decode(errors="replace")
        lines = raw.strip().split("\n")
        if lines:
            try: total += float(lines[-1])
            except: pass
    return round(total / n * 1000, 1)  # ms

BASE = "http://localhost:9000"
TARGETS = {
    "Public": [
        ("GET /health", f"{BASE}/api/health", ""),
        ("GET /config", f"{BASE}/api/config", ""),
    ],
    "Auth": [
        ("POST /auth/login", f"{BASE}/api/auth/login", ""),
    ],
    "Protected": [
        ("GET /executive", f"{BASE}/api/executive", token),
        ("GET /executive/mini", f"{BASE}/api/executive/mini", token),
        ("GET /pipeline", f"{BASE}/api/pipeline", token),
        ("GET /services", f"{BASE}/api/services", token),
        ("GET /trend/hourly", f"{BASE}/api/trend/hourly", token),
        ("GET /trend/daily", f"{BASE}/api/trend/daily", token),
        ("GET /trend/worker", f"{BASE}/api/trend/worker", token),
        ("GET /trend/sla", f"{BASE}/api/trend/sla", token),
        ("GET /governance/summary", f"{BASE}/api/governance/summary", token),
        ("GET /governance/evidence", f"{BASE}/api/governance/evidence", token),
        ("GET /governance/observations", f"{BASE}/api/governance/observations", token),
        ("GET /governance/decisions", f"{BASE}/api/governance/decisions", token),
        ("GET /governance/timeline", f"{BASE}/api/governance/timeline", token),
        ("GET /stations/health", f"{BASE}/api/stations/health", token),
        ("GET /stations/TNG", f"{BASE}/api/stations/TNG", token),
        ("GET /resource", f"{BASE}/api/resource", token),
        ("GET /export/evidence", f"{BASE}/api/export/evidence", token),
    ],
}

print("=" * 70)
print("  PHASE 5.5 — PERFORMANCE TEST")
print("=" * 70)
print(f"\n{'CATEGORY':<15} {'ENDPOINT':<35} {'AVG (ms)':>9} {'LIMIT':>8} {'STATUS':<6}")
print("-" * 73)

limits = {"executive": 500, "pipeline": 500, "governance": 500, "stations": 500, "export": 2000, "default": 500}
results = []
pass_p = fail_p = 0

for cat, eps in TARGETS.items():
    for name, url, tok in eps:
        lat = avg_latency(url, tok)
        # Determine limit
        limit = 500
        for key, l in limits.items():
            if key in name.lower():
                limit = l
                break
        status = "PASS" if lat <= limit else "FAIL"
        print(f"{cat:<15} {name:<35} {lat:>8.1f}ms {limit:>7}ms {status:<6}")
        results.append({"name": name, "avg_ms": lat, "limit_ms": limit, "status": status})
        if status == "PASS": pass_p += 1
        else: fail_p += 1

print("-" * 73)
print(f"TOTAL: {len(results)}  |  PASS: {pass_p}  |  FAIL: {fail_p}")

report = {"phase": "5.5", "test_type": "performance", "total": len(results),
          "pass": pass_p, "fail": fail_p,
          "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
          "results": results}
with open(r"d:\opt\pimes\laws-ops-center\uat_performance_report.json", "w") as f:
    json.dump(report, f, indent=2)
print("Report: uat_performance_report.json")
c.close()
