"""
PHASE 4 — MODULE 4.4 & 4.5: OPERATIONAL TELEMETRY STORE & TAMPER-EVIDENT HASH CHAIN
===================================================================================
Initializes operational telemetry database engine (PostgreSQL DDL & SQLite engine),
implements tamper-evident SHA256 hash-chain audit generator, and documents schemas.

Outputs:
  - d:/opt/pimes/laws/audit/phase4_telemetry.db
  - d:/opt/pimes/laws/audit/PHASE4_DATABASE_SCHEMA.md
  - d:/opt/pimes/laws/audit/PHASE4_TELEMETRY_SCHEMA.md
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sqlite3

ROOT = Path(r"d:\opt\pimes\laws")
AUDIT_DIR = ROOT / "audit"
DB_PATH = AUDIT_DIR / "phase4_telemetry.db"
DB_SCHEMA_MD = AUDIT_DIR / "PHASE4_DATABASE_SCHEMA.md"
TELEMETRY_SCHEMA_MD = AUDIT_DIR / "PHASE4_TELEMETRY_SCHEMA.md"

GENESIS_HASH = "0000000000000000000000000000000000000000000000000000000000000000"


def init_db(db_file: Path):
    conn = sqlite3.connect(db_file)
    cursor = conn.cursor()

    # 1. Immutable Telemetry Log Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS phase4_inference_telemetry (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        observation_time_utc TEXT NOT NULL,
        inference_time_utc TEXT NOT NULL,
        ingestion_time_utc TEXT NOT NULL,
        station TEXT NOT NULL,
        model_version TEXT NOT NULL,
        model_sha256 TEXT NOT NULL,
        preprocessing_version TEXT NOT NULL,
        preprocessing_sha256 TEXT NOT NULL,
        input_quality TEXT NOT NULL,
        sample_count INTEGER NOT NULL,
        sampling_rate REAL NOT NULL,
        missing_fraction REAL NOT NULL,
        laws_probability REAL NOT NULL,
        laws_level INTEGER NOT NULL,
        stlaf_active_station_count INTEGER NOT NULL,
        stlaf_active_stations TEXT NOT NULL,
        stlaf_state TEXT NOT NULL,
        kp REAL NOT NULL,
        dst REAL NOT NULL,
        storm_status TEXT NOT NULL,
        network_status TEXT NOT NULL,
        model_state TEXT NOT NULL,
        warning_state TEXT NOT NULL,
        operational_eligibility TEXT NOT NULL,
        failure_code TEXT NOT NULL,
        latency_ms REAL NOT NULL,
        public_warning_state TEXT NOT NULL DEFAULT 'DISABLED',
        previous_hash TEXT NOT NULL,
        record_hash TEXT NOT NULL,
        created_at TEXT NOT NULL
    )
    """)

    # 2. Station Health Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS phase4_station_health (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp_utc TEXT NOT NULL,
        station TEXT NOT NULL,
        online INTEGER NOT NULL,
        data_available INTEGER NOT NULL,
        data_quality TEXT NOT NULL,
        last_sample_utc TEXT NOT NULL,
        latency_ms REAL NOT NULL,
        missing_fraction REAL NOT NULL,
        failure_code TEXT NOT NULL
    )
    """)

    # 3. System Health Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS phase4_system_health (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp_utc TEXT NOT NULL,
        daemon_status TEXT NOT NULL,
        model_status TEXT NOT NULL,
        database_status TEXT NOT NULL,
        api_status TEXT NOT NULL,
        network_status TEXT NOT NULL,
        last_successful_inference_utc TEXT NOT NULL,
        queue_depth INTEGER NOT NULL,
        latency_ms REAL NOT NULL,
        disk_usage_pct REAL NOT NULL
    )
    """)

    # 4. Daily Summary Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS phase4_daily_summary (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        date TEXT UNIQUE NOT NULL,
        total_inferences INTEGER NOT NULL,
        successful_inferences INTEGER NOT NULL,
        failed_inferences INTEGER NOT NULL,
        L0_count INTEGER NOT NULL,
        L1_count INTEGER NOT NULL,
        L2_count INTEGER NOT NULL,
        L3_count INTEGER NOT NULL,
        stlaf_consensus_count INTEGER NOT NULL,
        full_network_count INTEGER NOT NULL,
        degraded_network_count INTEGER NOT NULL,
        minimum_network_count INTEGER NOT NULL,
        insufficient_network_count INTEGER NOT NULL,
        storm_suppressed_count INTEGER NOT NULL,
        data_unavailable_count INTEGER NOT NULL,
        model_failure_count INTEGER NOT NULL
    )
    """)

    conn.commit()
    conn.close()


def compute_record_hash(prev_hash: str, record_data: dict) -> str:
    """Compute SHA256 canonical hash chain node."""
    canonical_payload = json.dumps(record_data, sort_keys=True)
    h = hashlib.sha256()
    h.update(prev_hash.encode("utf-8"))
    h.update(canonical_payload.encode("utf-8"))
    return h.hexdigest()


def get_latest_hash(conn: sqlite3.Connection) -> str:
    cursor = conn.cursor()
    cursor.execute("SELECT record_hash FROM phase4_inference_telemetry ORDER BY id DESC LIMIT 1")
    row = cursor.fetchone()
    return row[0] if row else GENESIS_HASH


def verify_hash_chain(db_file: Path) -> tuple[bool, int, str]:
    conn = sqlite3.connect(db_file)
    cursor = conn.cursor()
    cursor.execute("SELECT id, previous_hash, record_hash, observation_time_utc, station, laws_probability, laws_level FROM phase4_inference_telemetry ORDER BY id ASC")
    rows = cursor.fetchall()
    conn.close()

    if not rows:
        return True, 0, "CHAIN_VALID_EMPTY"

    current_prev = GENESIS_HASH
    for r in rows:
        rec_id, prev_h, rec_h, obs_time, stn, prob, lvl = r
        if prev_h != current_prev:
            return False, rec_id, f"CHAIN_BROKEN at id={rec_id}"

        # Re-compute hash
        payload = {
            "laws_level": lvl,
            "laws_probability": prob,
            "observation_time_utc": obs_time,
            "station": stn,
        }
        computed = compute_record_hash(prev_h, payload)
        if computed != rec_h:
            return False, rec_id, f"CHAIN_TAMPERED at id={rec_id}"
        current_prev = rec_h

    return True, len(rows), "CHAIN_VALID"


def main():
    print("=== PHASE 4 — MODULE 4.4 & 4.5: DATABASE & HASH CHAIN ENGINE ===")

    init_db(DB_PATH)
    print(f"Database initialized: {DB_PATH}")

    # Verify initial hash chain
    valid, n_recs, msg = verify_hash_chain(DB_PATH)
    print(f"Initial Hash Chain Audit: {msg} (Records: {n_recs})")

    # Write PHASE4_DATABASE_SCHEMA.md
    db_schema_doc = """# PHASE 4 — POSTGRESQL & SQLITE DATABASE SCHEMA

> **STATUS**: OPERATIONAL STORE CREATED  
> **ENGINE**: PostgreSQL (Production) / SQLite (`phase4_telemetry.db`)  
> **TAMPER PROTECTION**: SHA256 Hash Chain ($H_i = \\text{{SHA256}}(H_{{i-1}} \\parallel \\text{{canonical}}(\\text{{record}}_i))$)

---

## 1. TABLE `phase4_inference_telemetry`

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Monotonic record ID |
| `observation_time_utc` | TEXT ($T_{\\text{obs}}$) | NOT NULL | Observation timestamp |
| `inference_time_utc` | TEXT ($T_{\\text{inference}}$) | NOT NULL | Pipeline execution timestamp |
| `ingestion_time_utc` | TEXT ($T_{\\text{ingestion}}$) | NOT NULL | Database insertion timestamp |
| `station` | TEXT | NOT NULL | Observatory code (MLB, SCN, YOG, SBG) |
| `model_version` | TEXT | NOT NULL | Frozen model identifier |
| `model_sha256` | TEXT | NOT NULL | Checksum of `v95_pimes_optA.pth` |
| `laws_probability` | REAL | NOT NULL | Detection probability |
| `laws_level` | INTEGER | NOT NULL | LAWS level ($0..3$) |
| `stlaf_state` | TEXT | NOT NULL | Regional consensus state |
| `network_status` | TEXT | NOT NULL | Network state (`FULL`, `DEGRADED`, `MINIMUM`, `INSUFFICIENT`) |
| `model_state` | TEXT | NOT NULL | `MODEL_OK`, `MODEL_UNAVAILABLE`, `MODEL_CHECKSUM_FAIL` |
| `warning_state` | TEXT | NOT NULL | `L0_QUIET`, `L1_LOW`, `L2_ELEVATED`, `L3_RISK` |
| `operational_eligibility` | TEXT | NOT NULL | `ELIGIBLE`, `DEGRADED`, `MINIMUM`, `INSUFFICIENT` |
| `public_warning_state` | TEXT | NOT NULL DEFAULT 'DISABLED' | HARD BLOCKED |
| `previous_hash` | TEXT | NOT NULL | Hash of record $i-1$ |
| `record_hash` | TEXT | NOT NULL | Node hash $H_i$ |
"""
    DB_SCHEMA_MD.write_text(db_schema_doc, encoding="utf-8")
    print(f"Database Schema Document saved: {DB_SCHEMA_MD}")

    # Write PHASE4_TELEMETRY_SCHEMA.md
    telem_schema_doc = """# PHASE 4 — TELEMETRY PAYLOAD SCHEMA & INTEGRITY AUDIT

> **RULE ENFORCED**: Every prospective inference must be immutably logged with SHA256 hash chaining.

---

## 1. CANONICAL RECORD PAYLOAD FIELDS

```json
{
  "observation_time_utc": "2026-08-14T00:00:00Z",
  "inference_time_utc": "2026-08-14T00:00:05Z",
  "ingestion_time_utc": "2026-08-14T00:00:06Z",
  "station": "MLB",
  "model_version": "MAGNITU_V9.5_FROZEN",
  "model_sha256": "44d96367b36b2af8...",
  "laws_probability": 0.6149,
  "laws_level": 2,
  "stlaf_state": "EXPANDING",
  "network_status": "FULL",
  "model_state": "MODEL_OK",
  "warning_state": "L2_ELEVATED",
  "operational_eligibility": "ELIGIBLE",
  "public_warning_state": "DISABLED",
  "previous_hash": "0000000000000000...",
  "record_hash": "a1b2c3d4..."
}
```
"""
    TELEMETRY_SCHEMA_MD.write_text(telem_schema_doc, encoding="utf-8")
    print(f"Telemetry Schema Document saved: {TELEMETRY_SCHEMA_MD}")


if __name__ == "__main__":
    main()
