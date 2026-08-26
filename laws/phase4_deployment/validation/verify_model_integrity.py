"""Phase 4.1 — verify model/preprocessing/config SHA256 vs production manifest."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path("/opt/pimes/laws")
MANIFEST = ROOT / "audit" / "PHASE4_FREEZE_MANIFEST.json"
PROD_MANIFEST = ROOT / "phase4_deployment" / "deploy" / "PHASE4_PRODUCTION_MANIFEST.json"


def sha256(p):
    if not p.exists():
        return "FILE_NOT_FOUND"
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while c := f.read(65536):
            h.update(c)
    return h.hexdigest()


checks = [
    ("checkpoint", ROOT / "checkpoints" / "v95_pimes_optA.pth", "v95_checkpoint"),
    ("preprocessing", ROOT / "preprocessing_bundle" / "core" / "signal_processing.py", "signal_processor"),
    ("config", ROOT / "phase2_thresholds.json", "phase2_thresholds"),
]
manifest = None
if MANIFEST.exists():
    manifest = json.loads(MANIFEST.read_text())

all_pass = True
for name, path, key in checks:
    actual = sha256(path)
    expected = manifest.get("hashes", {}).get(key, {}).get("sha256", "MANIFEST_MISSING") if manifest else "MANIFEST_MISSING"
    ok = actual == expected
    all_pass &= ok
    print(f"[{name}] {'PASS' if ok else 'FAIL'}  {actual[:16]}...")

if not all_pass:
    print("STARTUP = BLOCKED: checksum mismatch. Do NOT run the model.")
    sys.exit(1)
print("MODEL_INTEGRITY GATE PASS")
