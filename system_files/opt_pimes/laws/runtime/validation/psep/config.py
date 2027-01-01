"""PSEP configuration and shared utilities."""
import os, json, hashlib, datetime, time
from pathlib import Path

# ── Paths ────────────────────────────────────────────────
RUNTIME = "/opt/pimes/laws/runtime"
PSEP_DIR = os.path.join(RUNTIME, "validation", "psep")
REPORTS_DIR = os.path.join(PSEP_DIR, "reports")
DATA_DIR = os.path.join(RUNTIME, "data")
COLLECTOR_DIR = os.path.join(RUNTIME, "collector")
RDMC_DIR = os.path.join(RUNTIME, "validation", "rdmc")

os.makedirs(REPORTS_DIR, exist_ok=True)
os.makedirs(os.path.join(REPORTS_DIR, "artifacts"), exist_ok=True)
os.makedirs(os.path.join(REPORTS_DIR, "hash"), exist_ok=True)
os.makedirs(os.path.join(REPORTS_DIR, "equivalence"), exist_ok=True)
os.makedirs(os.path.join(REPORTS_DIR, "provenance"), exist_ok=True)

# ── Acceptance Thresholds ────────────────────────────────
ACCEPTANCE = {
    "raw": "bit_identical",
    "validation": "bit_identical",
    "pc3": "bit_identical",
    "tensor_rmse": 1e-12,
    "prediction_prob_diff": 1e-8,
    "magnitude_diff": 1e-8,
    "azimuth_diff_deg": 0.001,
    "fusion": "identical",
    "alert": "identical",
    "scientific_hash": "identical",
}

# ── Station List ─────────────────────────────────────────
PIMES_STATIONS = [
    "ALR","AMB","CLP","GTO","KPY","LPS","LUT","LWA","LWK",
    "MLB","PLU","ROT","SBG","SCN","SKB","SMI","SRG","SRO",
    "TNT","TRD","TRT","YOG"
]

# ── Helpers ──────────────────────────────────────────────
def deterministic_hash(data: bytes) -> str:
    """SHA256 hash guaranteed deterministic."""
    return hashlib.sha256(data).hexdigest()

def save_json(path: str, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(data, f, indent=2, sort_keys=True)

def load_json(path: str):
    try:
        with open(path) as f:
            return json.load(f)
    except: return None

def now_utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()

def timestamp_s():
    return time.time()
