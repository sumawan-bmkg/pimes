#!/usr/bin/env python3
"""Check available dates on monserver for active stations."""
import os
import sys
sys.path.insert(0, "/opt/pimes/laws/preprocessing_bundle/data_fetching")

from datetime import datetime, timedelta, timezone
from geomagnetic_fetcher import GeomagneticDataFetcher

env = {}
with open("/etc/pimes/phase4.env") as f:
    for line in f:
        line = line.strip()
        if "=" in line and not line.startswith("#"):
            k, _, v = line.partition("=")
            env[k.strip()] = v.strip()

fetcher = GeomagneticDataFetcher(
    ssh_config={
        "host": "202.90.198.224",
        "port": 4343,
        "username": env.get("BMKG_USER", "precursor"),
        "password": env.get("BMKG_PASSWORD", ""),
    }
)

if not fetcher.connect():
    print("FATAL: cannot connect")
    sys.exit(1)

# Check last 7 days for MLB
TODAY = datetime.now(timezone.utc)
print("=== SCANNING MONSERVER FOR AVAILABLE DATES (MLB) ===")
print(f"Today: {TODAY.date()}\n")

available = []
for days_back in range(0, 10):
    date = TODAY - timedelta(days=days_back)
    yy = date.year % 100
    mm = date.month
    dd = date.day
    filename_base = f"S{yy:02d}{mm:02d}{dd:02d}.MLB"
    base_path = f"/home/precursor/SEISMO/DATA/MLB/SData/{yy:02d}{mm:02d}"
    for ext in [".gz", ""]:
        path = f"{base_path}/{filename_base}{ext}"
        try:
            stat = fetcher.sftp_client.stat(path)
            sz = stat.st_size
            print(f"  [FOUND] {date.date()} {filename_base}{ext} ({sz:,} bytes)")
            available.append(date.date())
            break
        except FileNotFoundError:
            pass
        except Exception as e:
            pass
    else:
        print(f"  [MISS]  {date.date()}")

fetcher.disconnect()

if available:
    print(f"\nLATEST AVAILABLE: {max(available)}")
    print(f"Can proceed: fetch yesterday={min(available) <= (TODAY - timedelta(days=1)).date()}")
else:
    print("\nNO DATA FOUND - check server connectivity or station paths")
