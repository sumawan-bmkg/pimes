"""
ERB Recommendation — automated gate based on evidence only.
"""
import os, json
ERB_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "reports"))
REC_PATH = os.path.join(ERB_DIR, "ERB_RECOMMENDATION.md")
EVIDENCE_PATH = os.path.join(ERB_DIR, "ERB_EVIDENCE.json")

with open(EVIDENCE_PATH) as f: ev = json.load(f)
s = ev.get("sources", {})
csv_info = s.get("burnin_csv", {})
manifest = s.get("manifest", {}).get("content", {})

cycles = csv_info.get("lines", 0)
eq_status = manifest.get("equivalence", {}).get("status", "pending")
hash_stable = False
if csv_info.get("exists") and csv_info.get("lines", 0) > 1:
    rows = csv_info.get("last_rows", [])
    hashes = [r.split(",")[20] for r in rows[1:] if len(r.split(",")) > 20]
    hash_stable = len(set(hashes)) <= 1 if hashes else False

evidence_ok = cycles >= 3 and hash_stable
equivalence_ok = eq_status == "pass"
stability_score = s.get("stability_index", {}).get("content", "")
stability_ok = "STABLE" in stability_score if stability_score else False

reasons = []

if cycles < 3:
    reasons.append("Insufficient burn-in cycles: %d (need 3+)" % cycles)
if not hash_stable:
    reasons.append("Prediction hash not stable")
if not stability_ok:
    reasons.append("Stability index does not indicate STABLE")
if not equivalence_ok:
    reasons.append("Scientific equivalence not validated: %s" % eq_status)

if not evidence_ok:
    verdict = "MORE EVIDENCE REQUIRED"
elif not equivalence_ok:
    verdict = "RC2 READY (pending equivalence)"
elif stability_ok and hash_stable and cycles >= 24:
    verdict = "PRODUCTION READY"
else:
    verdict = "RC2 READY"

with open(REC_PATH, "w") as f:
    f.write("# ERB RECOMMENDATION\n\n")
    f.write("## Gates\n\n")
    f.write("| Gate | Status |\n|------|--------|\n")
    f.write("| Evidence OK (>=3 cycles, hash stable) | %s |\n" % ("PASS" if evidence_ok else "FAIL"))
    f.write("| Scientific Equivalence | %s |\n" % ("PASS" if equivalence_ok else "PENDING"))
    f.write("| Stability | %s |\n\n" % ("PASS" if stability_ok else "REVIEW"))
    if reasons:
        f.write("## Reasons\n\n")
        for r in reasons:
            f.write("- %s\n" % r)
        f.write("\n")
    f.write("## Recommendation\n\n")
    f.write("**%s**\n" % verdict)

print("[ERB] Recommendation -> %s" % REC_PATH)
print("[ERB] Verdict: %s" % verdict)
