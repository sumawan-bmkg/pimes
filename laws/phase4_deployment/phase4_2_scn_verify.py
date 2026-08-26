#!/usr/bin/env python3
"""Verify: fetch SCN yesterday via frozen fetcher + check YOG/SBG Aug data."""
import sys
from datetime import datetime, timedelta, timezone

env = {}
with open("/etc/pimes/phase4.env") as f:
    for line in f:
        line = line.strip()
        if "=" in line and not line.startswith("#"):
            k, _, v = line.partition("=")
            env[k.strip()] = v.strip()

import paramiko

client = paramiko.SSHClient()
client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
client.connect(
    hostname="202.90.198.224",
    port=4343,
    username=env.get("BMKG_USER", "precursor"),
    password=env.get("BMKG_PASSWORD", ""),
    timeout=15,
)
sftp = client.open_sftp()

print("=== STATION AUGUST 2026 AVAILABILITY ===")
for st in ["SCN", "YOG", "SBG", "MLB", "GTO", "TND", "KPG"]:
    path = f"/home/precursor/SEISMO/DATA/{st}/SData/2608"
    try:
        files = sorted(sftp.listdir(path))
        # Extract date components from filenames S2608XX.STN
        dates = sorted(set(f[1:7] for f in files if f.startswith("S26")))
        latest = max(dates) if dates else "none"
        print(f"  {st}: {len(files)} files, dates {dates[:5]}...{dates[-3:] if len(dates)>5 else ''} LATEST={latest}")
    except Exception as e:
        print(f"  {st}: NO 2608 dir ({e})")

# Test actual fetch of SCN yesterday via frozen fetcher
print("\n=== FETCH TEST: SCN yesterday via frozen fetcher ===")
sys.path.insert(0, "/opt/pimes/laws/preprocessing_bundle/data_fetching")
from geomagnetic_fetcher import GeomagneticDataFetcher

fetcher = GeomagneticDataFetcher(
    ssh_config={
        "host": "202.90.198.224",
        "port": 4343,
        "username": env.get("BMKG_USER", "precursor"),
        "password": env.get("BMKG_PASSWORD", ""),
    }
)
if not fetcher.connect():
    print("FATAL: connect failed")
    sys.exit(1)

yesterday = datetime.now(timezone.utc) - timedelta(days=1)
data = fetcher.fetch_data(yesterday, "SCN")
if data and data.get("stats") and data["stats"].get("coverage", 0) > 0:
    s = data["stats"]
    fi = data.get("file_info", {})
    print(f"  [OK] SCN {yesterday.date()}")
    print(f"  coverage={s['coverage']:.1f}%  valid={s['valid_samples']}")
    print(f"  H={s['h_mean']:.1f}±{s['h_std']:.1f} nT")
    print(f"  D={s['d_mean']:.1f}±{s['d_std']:.1f} nT")
    print(f"  Z={s['z_mean']:.1f}±{s['z_std']:.1f} nT")
    print(f"  source={fi.get('path','?')} format={fi.get('format','?')}")
else:
    print(f"  [FAIL] SCN {yesterday.date()}")

fetcher.disconnect()
sftp.close()
client.close()
print("\n=== DONE ===")
