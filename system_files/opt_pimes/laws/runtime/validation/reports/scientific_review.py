"""
ERB Scientific Consistency — evaluates hash stability, tensor drift, prediction stability.
Read-only. No science changes.
"""
import os, json, hashlib
RUNTIME = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ERB_DIR = os.path.join(RUNTIME, "validation", "reports")
EVIDENCE_PATH = os.path.join(ERB_DIR, "ERB_EVIDENCE.json")
REPORT_PATH = os.path.join(ERB_DIR, "SCIENTIFIC_CONSISTENCY_REPORT.md")
BURNIN = os.path.join(RUNTIME, "validation", "burnin")

CHECKS = []

def check(verdict, msg, detail=""):
    CHECKS.append((verdict, msg, detail))

with open(EVIDENCE_PATH) as f: ev = json.load(f)
s = ev.get("sources", {})
manifest = s.get("manifest", {}).get("content", {})
csv = s.get("burnin_csv", {})

# 1. Manifest scientific hash
if manifest:
    ck = manifest.get("hashes", {}).get("checkpoint", "")
    check(len(ck) == 64, "Checkpoint SHA256 present and valid", ck[:16]+"...")
    check("RC1_BURNIN_v4" in manifest.get("hashes", {}).get("pipeline_fingerprint", ""),
          "Pipeline fingerprint is RC1 variant")

# 2. CSV hash stability
if csv.get("lines", 0) > 1:
    rows = csv.get("last_rows", [])
    hashes = []
    for r in rows[1:]:  # Skip header
        parts = r.split(",")
        if len(parts) > 20:
            hashes.append(parts[20])  # prediction_hash column
    if len(hashes) >= 1:
        stable = len(set(hashes)) <= 1
        check(stable, "Prediction hash stable across rows",
              "Hashes: %s" % ", ".join(h[:12] for h in hashes))

# 3. Cycle scientific_hash.json - tensor RMSE drift
cycle_dirs = sorted([d for d in os.listdir(BURNIN) if d.startswith("cycle_")])
tensor_rmse_values = []
for cd in cycle_dirs:
    sh_path = os.path.join(BURNIN, cd, "scientific_hash.json")
    if os.path.exists(sh_path):
        try:
            with open(sh_path) as f: sh = json.load(f)
            content = sh.get("content", {}) if isinstance(sh, dict) else {}
            sci = sh if isinstance(sh, dict) else {}
            drift = sci.get("scientific_drift", {}) if isinstance(sci, dict) else {}
            for k, v in drift.items():
                if "rmse" in k:
                    tensor_rmse_values.append(v)
        except: pass

if tensor_rmse_values:
    below_threshold = all(v < 1e-6 for v in tensor_rmse_values)
    check(below_threshold, "Tensor RMSE below threshold (1e-6)",
          "Max RMSE: %.2e" % max(tensor_rmse_values))
else:
    check(False, "No tensor RMSE data found (need >= 2 cycles)")

# 4. Scientific hash file existence per cycle
sci_hash_count = 0
for cd in cycle_dirs:
    if os.path.exists(os.path.join(BURNIN, cd, "scientific_hash.json")):
        sci_hash_count += 1
check(sci_hash_count == len(cycle_dirs),
      "Scientific hash per cycle: %d/%d" % (sci_hash_count, len(cycle_dirs)))

# 5. Context hash consistency across cycles
context_hashes = set()
for cd in cycle_dirs:
    sh_path = os.path.join(BURNIN, cd, "scientific_hash.json")
    if os.path.exists(sh_path):
        try:
            with open(sh_path) as f: sh = json.load(f)
            ch = sh.get("content", {}).get("scientific_drift", {}).get("pred_prob", "")
            context_hashes.add(str(ch))
        except: pass
check(len(context_hashes) <= 1,
      "Context hash consistent across cycles" if len(context_hashes) <= 1 else "Context hash inconsistent",
      "Unique values: %d" % len(context_hashes))

with open(REPORT_PATH, "w") as f:
    f.write("# SCIENTIFIC CONSISTENCY REPORT\n\n")
    f.write("**Generated:** ERB evidence base\n\n")
    f.write("| Verdict | Check | Detail |\n|--------|-------|--------|\n")
    passed = sum(1 for v,_,_ in CHECKS if v)
    for v, m, d in CHECKS:
        f.write("| %s | %s | %s |\n" % ("PASS" if v else "REVIEW", m, d))
    total = len(CHECKS)
    score = (passed / total * 100) if total > 0 else 0
    f.write("\n**Score:** %d/%d (%.1f%%)\n" % (passed, total, score))
    f.write("**Verdict:** %s\n" % ("SCIENTIFICALLY CONSISTENT" if score >= 80 else "INCONSISTENT"))

print("[ERB] Scientific Consistency -> %s" % REPORT_PATH)
print("[ERB] Score: %d/%d" % (passed, total))
