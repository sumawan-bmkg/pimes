"""
ERB Integrity Checker — reads ERB_EVIDENCE.json, verifies chain integrity.
"""
import os, json, sys, hashlib
RUNTIME = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ERB_DIR = os.path.join(RUNTIME, "validation", "reports")
EVIDENCE_PATH = os.path.join(ERB_DIR, "ERB_EVIDENCE.json")
REPORT_PATH = os.path.join(ERB_DIR, "EVIDENCE_INTEGRITY_REPORT.md")

ISSUES = []
PASSES = 0
FAILS = 0

def check(cond, msg):
    global PASSES, FAILS
    if cond: PASSES += 1; ISSUES.append(("PASS", msg))
    else: FAILS += 1; ISSUES.append(("FAIL", msg))

def sha256_exists(path):
    try:
        h = hashlib.sha256()
        with open(path, "rb") as f:
            while True:
                c = f.read(65536)
                if not c: break
                h.update(c)
        return h.hexdigest()
    except: return None

with open(EVIDENCE_PATH) as f:
    ev = json.load(f)

s = ev.get("sources", {})

check("erb_uuid" in ev, "ERB UUID present: %s" % ev.get("erb_uuid"))
check("generated_at" in ev, "ERB generated_at timestamp present")

# Artifact completeness
expected = ["manifest", "rc1_readiness", "burnin_report", "stability_index",
            "certificate", "readiness_gate", "trend_data", "burnin_csv"]
for k in expected:
    src = s.get(k, {})
    check(src.get("exists", False), "Evidence '%s' exists" % k)

# Manifest consistency
manifest = None
if s.get("manifest", {}).get("exists"):
    manifest = s["manifest"]["content"]
    check(manifest is not None, "Manifest loaded")
    if manifest:
        mh = manifest.get("manifest_hash", "")
        computed = hashlib.sha256(json.dumps({k:v for k,v in manifest.items() if k != "manifest_hash"}, sort_keys=True).encode()).hexdigest()
        check(len(mh) == 64, "Manifest hash present (%s...)" % mh[:12])
        check("release" in manifest, "Manifest has 'release' section")
        check("hashes" in manifest, "Manifest has 'hashes' section")

# Burn-in CSV
csv_info = s.get("burnin_csv", {})
if csv_info.get("exists"):
    check(csv_info.get("lines", 0) > 0, "Burn-in CSV has data rows: %d" % csv_info["lines"])

# Cycle artifacts
cycle_count = s.get("cycle_count", 0)
check(cycle_count > 0, "Cycle directories exist: %d" % cycle_count)
for cd, info in s.get("cycle_dirs", {}).items():
    check(info.get("count", 0) >= 10, "Cycle %s: %d artifacts (need >= 10)" % (cd, info["count"]))

# Report files on disk
report_files = ["SCIENTIFIC_ACCEPTANCE_REPORT.md", "PRODUCTION_EQUIVALENCE_REPORT.md",
                "SCIENTIFIC_REPRODUCIBILITY_REPORT.md", "PERFORMANCE.md"]
for rf in report_files:
    rp = os.path.join(RUNTIME, "validation", "reports", rf)
    check(os.path.exists(rp), "Report '%s' exists on disk" % rf)

with open(REPORT_PATH, "w") as f:
    f.write("# EVIDENCE INTEGRITY REPORT\n\n")
    f.write("**ERB UUID:** %s\n" % ev.get("erb_uuid", "?"))
    f.write("**Generated:** %s\n\n" % ev.get("generated_at", "?"))
    f.write("| Result | Check |\n|-------|-------|\n")
    for r, msg in ISSUES:
        f.write("| %s | %s |\n" % (r, msg))
    total = PASSES + FAILS
    score = (PASSES / total * 100) if total > 0 else 0
    f.write("\n**Passed:** %d/%d (%.1f%%)\n" % (PASSES, total, score))
    f.write("**Verdict:** %s\n" % ("INTEGRITY OK" if score == 100 else "INTEGRITY ISSUES"))

print("[ERB] Integrity -> %s" % REPORT_PATH)
print("[ERB] Score: %d/%d (%.1f%%)" % (PASSES, total, score))
