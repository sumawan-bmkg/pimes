"""RDMC v2.1 — Remote Data Model Certification. Permanent certification tool."""
__version__ = "2.1.0"

import os, sys, json, time, uuid, datetime
from pathlib import Path

RUNTIME = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
RDMC_DIR = os.path.join(RUNTIME, "validation", "rdmc")
ARTIFACTS = os.path.join(RDMC_DIR, "artifacts")
DIRS = [RDMC_DIR, ARTIFACTS]
for d in DIRS:
    os.makedirs(d, exist_ok=True)

RDMC_UUID = str(uuid.uuid4())
T0 = time.time()
LOG_BUF = []

def log(msg):
    ts = time.time() - T0
    line = "[%.1fs] %s" % (ts, msg)
    LOG_BUF.append(line)
    print(line)

def now_iso():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()

def save_json(name, data):
    path = os.path.join(RDMC_DIR if not name.startswith("station_") else ARTIFACTS, name)
    with open(path, "w") as f:
        json.dump(data, f, indent=2, default=str)
    log("  Saved %s" % name)

def save_yaml(name, data):
    try:
        import yaml
        path = os.path.join(RDMC_DIR, name)
        with open(path, "w") as f:
            yaml.dump(data, f, default_flow_style=False)
        log("  Saved %s" % name)
    except ImportError:
        log("  WARN: yaml not available, skipping %s" % name)
