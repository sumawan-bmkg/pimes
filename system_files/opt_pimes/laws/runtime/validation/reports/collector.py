"""
ERB Evidence Collector — read-only, no science changes.
Compiles all existing validation evidence into ERB_EVIDENCE.json.
"""
import os, json, sys, hashlib, subprocess, datetime, uuid
from pathlib import Path

RUNTIME = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
BURNIN = os.path.join(RUNTIME, "validation", "burnin")
RELEASE = os.path.join(BURNIN, "release")
ERB_DIR = os.path.join(RUNTIME, "validation", "reports")
os.makedirs(ERB_DIR, exist_ok=True)
EVIDENCE_PATH = os.path.join(ERB_DIR, "ERB_EVIDENCE.json")

NOW = datetime.datetime.now(datetime.timezone.utc).isoformat()
ERB_UUID = str(uuid.uuid4())

COLLECTED = {"erb_uuid": ERB_UUID, "generated_at": NOW, "sources": {}}

def safe_read_json(path):
    try:
        with open(path) as f: return json.load(f)
    except: return None

def safe_read(path):
    try:
        with open(path) as f: return f.read()[:5000]
    except: return None

def file_size(path):
    try: return os.path.getsize(path)
    except: return 0

def sha256_file(path):
    h = hashlib.sha256()
    try:
        with open(path, "rb") as f:
            while True:
                c = f.read(65536)
                if not c: break
                h.update(c)
        return h.hexdigest()
    except: return "unknown"

def collect(key, path, is_json=True):
    full = path if os.path.isabs(path) else os.path.join(RUNTIME, path)
    if not os.path.exists(full):
        COLLECTED["sources"][key] = {"path": full, "exists": False}
        return None
    data = safe_read_json(full) if is_json else safe_read(full)
    COLLECTED["sources"][key] = {
        "path": full, "exists": True,
        "size": file_size(full), "sha256": sha256_file(full),
        "content": data
    }
    return data

# ── Acceptance ──
collect("acceptance", "validation/acceptance.py", is_json=False)
collect("acceptance_report", "validation/reports/SCIENTIFIC_ACCEPTANCE_REPORT.md", is_json=False)

# ── Production Certification ──
collect("production_certification", "validation/production_certification.py", is_json=False)
collect("production_equivalence", "validation/reports/PRODUCTION_EQUIVALENCE_REPORT.md", is_json=False)

# ── Reproducibility ──
collect("reproducibility", "validation/reproducibility/__main__.py", is_json=False)
collect("reproducibility_report", "validation/reports/SCIENTIFIC_REPRODUCIBILITY_REPORT.md", is_json=False)

# ── Operational ──
collect("operational", "validation/operational/__init__.py", is_json=False)
collect("performance_report", "validation/reports/PERFORMANCE.md", is_json=False)

# ── Manifest ──
collect("manifest", "validation/burnin/release/manifest.json")

# ── Burn-in reports ──
collect("rc1_readiness", "validation/burnin/RC1_READINESS.md", is_json=False)
collect("burnin_report", "validation/burnin/BURNIN_REPORT.md", is_json=False)
collect("hash_drift", "validation/burnin/HASH_DRIFT_REPORT.md", is_json=False)
collect("stability_index", "validation/burnin/SCIENTIFIC_STABILITY_INDEX.md", is_json=False)
collect("certificate", "validation/burnin/RC1_CERTIFICATE.md", is_json=False)
collect("readiness_gate", "validation/burnin/READINESS_GATE.md", is_json=False)
collect("trend_data", "validation/burnin/trend_data.json")

# ── Burn-in CSV stats ──
csv_path = os.path.join(BURNIN, "burnin_log.csv")
if os.path.exists(csv_path):
    lines = open(csv_path).readlines()
    COLLECTED["sources"]["burnin_csv"] = {
        "path": csv_path, "exists": True, "lines": len(lines)-1,
        "last_rows": [l.strip() for l in lines[-3:]] if lines else [],
        "headers": lines[0].strip().split(",") if lines else []
    }
else:
    COLLECTED["sources"]["burnin_csv"] = {"path": csv_path, "exists": False}

# ── Cycle artifacts ──
cycle_dirs = sorted([d for d in os.listdir(BURNIN) if d.startswith("cycle_")])
COLLECTED["sources"]["cycle_count"] = len(cycle_dirs)
COLLECTED["sources"]["cycle_dirs"] = {}
for cd in cycle_dirs[-5:]:  # Last 5
    cpath = os.path.join(BURNIN, cd)
    files = os.listdir(cpath) if os.path.isdir(cpath) else []
    COLLECTED["sources"]["cycle_dirs"][cd] = {"files": files, "count": len(files)}

with open(EVIDENCE_PATH, "w") as f:
    json.dump(COLLECTED, f, indent=2, default=str)
print("[ERB] Evidence -> %s" % EVIDENCE_PATH)
print("[ERB] Sources: %d" % len(COLLECTED["sources"]))
