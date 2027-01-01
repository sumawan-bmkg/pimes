"""
ERB Score — weighted evidence score from all validation domains.
"""
import os, json, hashlib
ERB_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "reports"))
SCORE_PATH = os.path.join(ERB_DIR, "ERB_SCORE.csv")
EVIDENCE_PATH = os.path.join(ERB_DIR, "ERB_EVIDENCE.json")

with open(EVIDENCE_PATH) as f: ev = json.load(f)
s = ev.get("sources", {})

# Domain weights
DOMAINS = [
    ("acceptance", "Acceptance", 15, None),
    ("production_equivalence", "Equivalence", 15, None),
    ("reproducibility", "Reproducibility", 15, None),
    ("rc1_readiness", "Governance", 10, None),
    ("burnin_report", "Burn-in", 15, None),
    ("stability_index", "Stability", 10, None),
    ("manifest", "Manifest", 10, None),
    ("certificate", "Certificate", 5, None),
    ("trend_data", "Trend", 5, None),
]

total_weight = sum(d[2] for d in DOMAINS)
scores = []

for key, name, weight, _ in DOMAINS:
    src = s.get(key, {})
    exists = src.get("exists", False)
    has_content = src.get("content") is not None
    score = 100.0 if (exists and has_content) else (50.0 if exists else 0.0)
    weighted = score * weight / total_weight
    scores.append((name, weight, score, weighted))

overall = sum(s[3] for s in scores)

with open(SCORE_PATH, "w") as f:
    f.write("domain,weight,score\n")
    for name, w, sc, _ in scores:
        f.write("%s,%d,%.1f\n" % (name, w, sc))
    f.write("overall,%d,%.2f\n" % (total_weight, overall))

print("[ERB] Score -> %s" % SCORE_PATH)
print("[ERB] Overall: %.2f%%" % overall)
