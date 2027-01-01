"""
ERB __main__ — run all ERB modules in order.
Usage: python -m validation.reports.__main__
Read-only. No RuntimeKernel changes.
"""
import sys, os, json, datetime

# Add parent for imports
RUNTIME = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, RUNTIME)
ERB_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "reports"))
sys.path.insert(0, ERB_DIR)

TIMESTAMP = datetime.datetime.now(datetime.timezone.utc).isoformat()
print("=" * 60)
print("ERB - EVIDENCE REVIEW BOARD")
print("=" * 60)
print("Started: %s" % TIMESTAMP)

order = [
    ("collector", "Evidence Collector"),
    ("integrity", "Evidence Integrity"),
    ("scientific_review", "Scientific Consistency"),
    ("operational_review", "Operational Consistency"),
    ("risk_register", "Risk Register"),
    ("score", "Evidence Score"),
    ("recommendation", "Recommendation"),
    ("executive_report", "Executive Report"),
]

errors = []
results = {}
for mod_name, display in order:
    try:
        print("\n[ERB] Running %s..." % display)
        exec(open(os.path.join(ERB_DIR, mod_name + ".py")).read())
        results[mod_name] = "OK"
        print("[ERB] %s: OK" % display)
    except Exception as e:
        results[mod_name] = "FAIL: %s" % str(e)[:100]
        errors.append("%s: %s" % (display, e))
        print("[ERB] %s: FAIL - %s" % (display, str(e)[:100]))

print("\n" + "=" * 60)
print("ERB SUMMARY")
print("=" * 60)
for mod_name, display in order:
    status = results.get(mod_name, "NOT RUN")
    print("  %-30s %s" % (display, status))

if errors:
    print("\nERRORS:")
    for e in errors:
        print("  - %s" % e)
else:
    print("\n  All modules passed.")

print("\nReports: %s" % ERB_DIR)
print("Config:  %s" % os.path.join(ERB_DIR, "..", "burnin", "release", "manifest.json"))
print("=" * 60)
