"""
ERB Operational Consistency — evaluates burn-in health, leaks, stability.
Read-only. No RuntimeKernel modification.
"""
import os, json
RUNTIME = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ERB_DIR = os.path.join(RUNTIME, "validation", "reports")
EVIDENCE_PATH = os.path.join(ERB_DIR, "ERB_EVIDENCE.json")
REPORT_PATH = os.path.join(ERB_DIR, "OPERATIONAL_CONSISTENCY_REPORT.md")
BURNIN = os.path.join(RUNTIME, "validation", "burnin")

CHECKS = []

def check(v, msg, detail=""):
    CHECKS.append((v, msg, detail))

with open(EVIDENCE_PATH) as f: ev = json.load(f)
s = ev.get("sources", {})
csv_info = s.get("burnin_csv", {})
trend = s.get("trend_data", {}).get("content", {})
gate = s.get("readiness_gate", {}).get("content", "")

# 1. Burn-in cycles
lines = csv_info.get("lines", 0)
check(lines > 0, "Burn-in CSV has data: %d cycles" % lines)
check(csv_info.get("exists", False), "Burn-in CSV file exists")

# 2. No crashes
if lines > 0:
    rows = csv_info.get("last_rows", [])
    error_free = all("NONE" in r for r in rows[1:])
    check(error_free, "No errors in recent cycles",
          "Last %d cycles all NONE" % (len(rows)-1) if error_free else "Error detected")

# 3. Memory leak detection
if trend and "metrics" in trend:
    rams = trend["metrics"].get("ram_mb", [])
    if len(rams) >= 2:
        delta = abs(rams[-1] - rams[0])
        check(delta < 50, "No memory leak (RAM delta: %.0f MB)" % delta,
              "Start: %.0f, End: %.0f" % (rams[0], rams[-1]))
    threads = trend["metrics"].get("threads", [])
    if len(threads) >= 2:
        t_delta = abs(threads[-1] - threads[0])
        check(t_delta <= 5, "No thread leak (delta: %d)" % t_delta)
    fds = trend["metrics"].get("fds", [])
    if len(fds) >= 2:
        f_delta = abs(fds[-1] - fds[0])
        check(f_delta <= 10, "No FD leak (delta: %d)" % f_delta)

# 4. Pipeline timing consistency
if trend and "metrics" in trend:
    times = trend["metrics"].get("total_s", [])
    if len(times) >= 2:
        avg = sum(times) / len(times)
        mx = max(times)
        check(mx < avg * 2, "Pipeline timing stable (max: %.1fs, avg: %.1fs)" % (mx, avg))

# 5. Cycle directory integrity
cycle_dirs = sorted([d for d in os.listdir(BURNIN) if d.startswith("cycle_")])
check(len(cycle_dirs) > 0, "Cycle directories exist: %d" % len(cycle_dirs))
for cd in cycle_dirs:
    cd_path = os.path.join(BURNIN, cd)
    if os.path.isdir(cd_path):
        files = os.listdir(cd_path)
        check(len(files) >= 10, "%s: %d artifacts" % (cd, len(files)))

# 6. Readiness gate verdict
check("READY" in gate or "RC1" in gate, "Readiness gate: PASS/RC1",
      gate[:200] if gate else "gate not found")

with open(REPORT_PATH, "w") as f:
    f.write("# OPERATIONAL CONSISTENCY REPORT\n\n")
    f.write("| Verdict | Check | Detail |\n|--------|-------|--------|\n")
    passed = sum(1 for v,_,_ in CHECKS if v)
    for v, m, d in CHECKS:
        f.write("| %s | %s | %s |\n" % ("PASS" if v else "REVIEW", m, d))
    total = len(CHECKS)
    score = (passed / total * 100) if total > 0 else 0
    f.write("\n**Score:** %d/%d (%.1f%%)\n" % (passed, total, score))
    f.write("**Verdict:** %s\n" % ("OPERATIONALLY CONSISTENT" if score >= 80 else "OPERATIONAL ISSUES"))

print("[ERB] Operational -> %s" % REPORT_PATH)
print("[ERB] Score: %d/%d" % (passed, total))
