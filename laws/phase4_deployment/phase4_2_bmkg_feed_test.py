#!/usr/bin/env python3
"""
PHASE 4.2 - REAL BMKG FEED TEST
================================
Fetch today's H/D/Z data from monserver for active stations.
Verifies: SSH fetch + binary parse + component stats.
"""
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, "/opt/pimes/laws/preprocessing_bundle")
sys.path.insert(0, "/opt/pimes/laws/preprocessing_bundle/data_fetching")

# Use env-file credentials, not hardcoded
ENV_FILE = Path("/etc/pimes/phase4.env")
bmkg_host = "202.90.198.224"
bmkg_port = 4343
bmkg_user = "precursor"

# Load BMKG password from env file if present, else fall back to fetcher default
bmkg_pass = None
if ENV_FILE.exists():
    for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line.startswith("BMKG_PASSWORD="):
            bmkg_pass = line.split("=", 1)[1].strip().strip('"').strip("'")

if not bmkg_pass:
    # Try secondary secret file
    SECRET_FILE = Path("/etc/pimes/bmkg.env")
    if SECRET_FILE.exists():
        for line in SECRET_FILE.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line.startswith("BMKG_PASSWORD="):
                bmkg_pass = line.split("=", 1)[1].strip().strip('"').strip("'")

print(f"BMKG password loaded from secret store: {'YES' if bmkg_pass else 'NO'}")

from geomagnetic_fetcher import GeomagneticDataFetcher

STATIONS = ["MLB", "SCN", "YOG", "SBG"]
TODAY = datetime.now(timezone.utc)

fetcher = GeomagneticDataFetcher(
    ssh_config={
        "host": bmkg_host,
        "port": bmkg_port,
        "username": bmkg_user,
        "password": bmkg_pass or "otomatismon",  # fallback only for test
    },
    prefer_compressed=True,
    use_local=False,
)

if not fetcher.connect():
    print("FATAL: cannot connect to monserver")
    sys.exit(1)

print(f"\n=== FETCHING {TODAY.date()} ===")
ok = 0
for st in STATIONS:
    data = fetcher.fetch_data(TODAY, st)
    if data and data.get("stats") and data["stats"].get("coverage", 0) > 0:
        s = data["stats"]
        print(f"  [OK] {st}: coverage={s['coverage']:.1f}% "
              f"H={s['h_mean']:.1f} D={s['d_mean']:.1f} Z={s['z_mean']:.1f} nT")
        ok += 1
    else:
        print(f"  [MISS] {st}: no data for today")

fetcher.disconnect()
print(f"\nRESULT: {ok}/{len(STATIONS)} stations have today's data")
print("VERDICT: FEED_READY" if ok >= 2 else "VERDICT: FEED_NOT_READY")
