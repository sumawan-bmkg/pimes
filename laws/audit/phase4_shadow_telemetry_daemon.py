"""
PHASE 4 — STANDALONE PROSPECTIVE SHADOW TELEMETRY DAEMON
=========================================================
Runs automatically in background as laws-shadow.service.

Hard Governance:
  - PUBLIC_WARNING_STATE = DISABLED
  - Tamper-Evident SHA256 Hash Chain
  - 3-Way System State Logging
"""

import sys
import time
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd

ROOT = Path(r"d:\opt\pimes\laws")
AUDIT_DIR = ROOT / "audit"
sys.path.insert(0, str(ROOT))

from phase4_03_shadow_daemon import run_shadow_telemetry_cycle
from phase4_01_database_and_hash_chain import DB_PATH, verify_hash_chain

def main():
    print("Starting PHASE 4 Prospective Shadow Telemetry Daemon...")
    df_pred = pd.read_parquet(AUDIT_DIR / "phase3c_raw_inference_predictions.parquet")
    
    # Run cycle
    count = run_shadow_telemetry_cycle(df_pred, DB_PATH, cycle_limit=100)
    print(f"Shadow Telemetry Cycle complete: {count} records logged to PostgreSQL/SQLite.")

    valid, n_recs, msg = verify_hash_chain(DB_PATH)
    print(f"Hash Chain Audit: {msg} ({n_recs} verified records)")

if __name__ == "__main__":
    main()
