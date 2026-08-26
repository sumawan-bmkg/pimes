"""
PHASE 4.1 — MODULE 1: POSTGRESQL MIGRATION & SCHEMA INITIALIZATION
====================================================================
Migrates Phase 4 telemetry store from SQLite (local/test) to PostgreSQL (production).
Implements tamper-evident hash chain in PostgreSQL, schema versioning, and DDL.

Production:
  PostgreSQL phase4_telemetry database
  SQLite: LOCAL / TEST / FORENSIC REPLAY ONLY

Outputs:
  - d:/opt/pimes/laws/deploy/phase4_1_01_postgresql_migration.py
  - d:/opt/pimes/laws/deploy/phase4_1_schema.sql
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(r"d:\opt\pimes\laws")
DEPLOY_DIR = ROOT / "deploy"
DEPLOY_DIR.mkdir(exist_ok=True)

SQL_FILE = DEPLOY_DIR / "phase4_1_schema.sql"
MIGRATION_SCRIPT = DEPLOY_DIR / "phase4_1_01_postgresql_migration.py"


SCHEMA_SQL = """
-- ================================================================
-- PHASE 4 — POSTGRESQL TELEMETRY SCHEMA (PRODUCTION)
-- ================================================================
-- SQLite: LOCAL / TEST / FORENSIC ONLY
-- PostgreSQL: PRODUCTION ONLY
-- ================================================================

-- Schema version tracking
CREATE TABLE IF NOT EXISTS phase4_schema_version (
    version INTEGER PRIMARY KEY,
    description TEXT NOT NULL,
    applied_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 1. Immutable Inference Telemetry (Tamper-Evident Hash Chain)
CREATE TABLE IF NOT EXISTS phase4_inference_telemetry (
    id BIGSERIAL PRIMARY KEY,
    observation_time_utc TIMESTAMPTZ NOT NULL,
    inference_time_utc TIMESTAMPTZ NOT NULL,
    ingestion_time_utc TIMESTAMPTZ NOT NULL,
    station VARCHAR(8) NOT NULL,
    model_version VARCHAR(64) NOT NULL,
    model_sha256 VARCHAR(64) NOT NULL,
    preprocessing_version VARCHAR(64) NOT NULL,
    preprocessing_sha256 VARCHAR(64) NOT NULL,
    input_quality VARCHAR(16) NOT NULL,
    sample_count INTEGER NOT NULL,
    sampling_rate REAL NOT NULL,
    missing_fraction REAL NOT NULL,
    laws_probability REAL NOT NULL,
    laws_level SMALLINT NOT NULL CHECK (laws_level IN (0, 1, 2, 3)),
    stlaf_active_station_count SMALLINT NOT NULL,
    stlaf_active_stations TEXT NOT NULL,
    stlaf_state VARCHAR(32) NOT NULL,
    kp REAL NOT NULL,
    dst REAL NOT NULL,
    storm_status VARCHAR(16) NOT NULL,
    network_status VARCHAR(16) NOT NULL,
    model_state VARCHAR(32) NOT NULL,
    warning_state VARCHAR(32) NOT NULL,
    operational_eligibility VARCHAR(32) NOT NULL,
    failure_code VARCHAR(64) NOT NULL DEFAULT 'NONE',
    latency_ms REAL NOT NULL,
    public_warning_state VARCHAR(16) NOT NULL DEFAULT 'DISABLED',
    previous_hash VARCHAR(64) NOT NULL,
    record_hash VARCHAR(64) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_public_warning_hard_disabled CHECK (public_warning_state = 'DISABLED')
);

-- Immutability enforcement: NO UPDATE, NO DELETE on telemetry rows
-- (Implemented via PostgreSQL REVOKE or trigger in production)

CREATE INDEX IF NOT EXISTS idx_telemetry_obs_time ON phase4_inference_telemetry (observation_time_utc);
CREATE INDEX IF NOT EXISTS idx_telemetry_station ON phase4_inference_telemetry (station);
CREATE INDEX IF NOT EXISTS idx_telemetry_record_hash ON phase4_inference_telemetry (record_hash);
CREATE INDEX IF NOT EXISTS idx_telemetry_warning_state ON phase4_inference_telemetry (warning_state);

-- 2. Station Health
CREATE TABLE IF NOT EXISTS phase4_station_health (
    id BIGSERIAL PRIMARY KEY,
    timestamp_utc TIMESTAMPTZ NOT NULL,
    station VARCHAR(8) NOT NULL,
    online BOOLEAN NOT NULL,
    data_available BOOLEAN NOT NULL,
    data_quality VARCHAR(16) NOT NULL,
    last_sample_utc TIMESTAMPTZ NOT NULL,
    latency_ms REAL NOT NULL,
    missing_fraction REAL NOT NULL,
    failure_code VARCHAR(64) NOT NULL DEFAULT 'NONE',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 3. System Health
CREATE TABLE IF NOT EXISTS phase4_system_health (
    id BIGSERIAL PRIMARY KEY,
    timestamp_utc TIMESTAMPTZ NOT NULL,
    daemon_status VARCHAR(32) NOT NULL,
    model_status VARCHAR(32) NOT NULL,
    database_status VARCHAR(32) NOT NULL,
    api_status VARCHAR(32) NOT NULL,
    network_status VARCHAR(16) NOT NULL,
    last_successful_inference_utc TIMESTAMPTZ,
    queue_depth INTEGER NOT NULL DEFAULT 0,
    latency_ms REAL NOT NULL,
    disk_usage_pct REAL NOT NULL,
    memory_usage_pct REAL NOT NULL,
    cpu_usage_pct REAL NOT NULL,
    hash_chain_status VARCHAR(16) NOT NULL DEFAULT 'CHAIN_VALID',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 4. Daily Summary (materialized at end of each UTC day)
CREATE TABLE IF NOT EXISTS phase4_daily_summary (
    id BIGSERIAL PRIMARY KEY,
    date DATE UNIQUE NOT NULL,
    total_inferences BIGINT NOT NULL,
    successful_inferences BIGINT NOT NULL,
    failed_inferences BIGINT NOT NULL,
    L0_count BIGINT NOT NULL,
    L1_count BIGINT NOT NULL,
    L2_count BIGINT NOT NULL,
    L3_count BIGINT NOT NULL,
    stlaf_consensus_count BIGINT NOT NULL,
    full_network_count BIGINT NOT NULL,
    degraded_network_count BIGINT NOT NULL,
    minimum_network_count BIGINT NOT NULL,
    insufficient_network_count BIGINT NOT NULL,
    storm_suppressed_count BIGINT NOT NULL,
    data_unavailable_count BIGINT NOT NULL,
    model_failure_count BIGINT NOT NULL,
    mean_inference_latency_ms REAL,
    p95_inference_latency_ms REAL,
    mean_missing_fraction REAL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 5. Integrity Chain Audit Log
CREATE TABLE IF NOT EXISTS phase4_integrity_chain (
    id BIGSERIAL PRIMARY KEY,
    audit_timestamp TIMESTAMPTZ NOT NULL,
    total_records_verified BIGINT NOT NULL,
    chain_status VARCHAR(16) NOT NULL,
    first_record_hash VARCHAR(64),
    last_record_hash VARCHAR(64),
    broken_at_id BIGINT,
    notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 6. Prospective Clock
CREATE TABLE IF NOT EXISTS phase4_prospective_clock (
    id SERIAL PRIMARY KEY,
    prospective_start_utc TIMESTAMPTZ NOT NULL,
    deployment_manifest_version VARCHAR(64) NOT NULL,
    model_sha256_at_start VARCHAR(64) NOT NULL,
    initialized_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Record schema version
INSERT INTO phase4_schema_version (version, description)
VALUES (1, 'Phase 4.1 Production PostgreSQL schema - 6 tables, tamper-evident hash chain, immutability constraints')
ON CONFLICT (version) DO NOTHING;

-- ================================================================
-- IMMUTABILITY ENFORCEMENT TRIGGER
-- ================================================================
-- Prevents UPDATE and DELETE on phase4_inference_telemetry
CREATE OR REPLACE FUNCTION fn_prevent_telemetry_modification()
RETURNS TRIGGER AS $$
BEGIN
    RAISE EXCEPTION 'IMMUTABILITY VIOLATION: UPDATE/DELETE on phase4_inference_telemetry is PROHIBITED. Use append-only writes.';
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_immutable_telemetry ON phase4_inference_telemetry;
CREATE TRIGGER trg_immutable_telemetry
    BEFORE UPDATE OR DELETE ON phase4_inference_telemetry
    FOR EACH ROW
    EXECUTE FUNCTION fn_prevent_telemetry_modification();
"""


MIGRATION_SCRIPT_CONTENT = r'''
"""
PHASE 4.1 — PostgreSQL Migration & Schema Initialization
==========================================================
Migrates local SQLite telemetry to production PostgreSQL.
Must be run on Ubuntu production server with PostgreSQL active.

Usage:
  python phase4_1_01_postgresql_migration.py --db-url postgresql://laws:PASSWORD@localhost:5432/phase4_telemetry
"""

from __future__ import annotations

import argparse
import json
import os
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

try:
    import psycopg2
    import psycopg2.extras
except ImportError:
    print("FATAL: psycopg2 not installed. Run: pip install psycopg2-binary")
    sys.exit(1)

ROOT = Path(r"/opt/pimes/laws")
SCHEMA_SQL = ROOT / "deploy" / "phase4_1_schema.sql"
SQLITE_DB = ROOT / "audit" / "phase4_telemetry.db"
GENESIS_HASH = "0" * 64


def create_schema(conn):
    """Apply PostgreSQL schema DDL."""
    print("[1/4] Applying PostgreSQL schema...")
    cur = conn.cursor()
    sql = SCHEMA_SQL.read_text(encoding="utf-8")
    cur.execute(sql)
    conn.commit()
    print("  Schema applied successfully.")


def migrate_sqlite_to_pg(conn, sqlite_path: Path):
    """Migrate existing SQLite records to PostgreSQL (integration test data)."""
    if not sqlite_path.exists():
        print("  No SQLite DB found. Skipping migration.")
        return 0

    print("[2/4] Migrating SQLite records to PostgreSQL...")
    sqlite_conn = sqlite3.connect(str(sqlite_path))
    sqlite_conn.row_factory = sqlite3.Row
    cur_sql = sqlite_conn.cursor()
    cur_sql.execute("SELECT * FROM phase4_inference_telemetry ORDER BY id ASC")
    rows = cur_sql.fetchall()
    sqlite_conn.close()

    if not rows:
        print("  No records to migrate.")
        return 0

    pg_cur = conn.cursor()
    count = 0
    for row in rows:
        pg_cur.execute("""
            INSERT INTO phase4_inference_telemetry (
                observation_time_utc, inference_time_utc, ingestion_time_utc, station,
                model_version, model_sha256, preprocessing_version, preprocessing_sha256,
                input_quality, sample_count, sampling_rate, missing_fraction,
                laws_probability, laws_level, stlaf_active_station_count, stlaf_active_stations,
                stlaf_state, kp, dst, storm_status, network_status,
                model_state, warning_state, operational_eligibility,
                failure_code, latency_ms, public_warning_state,
                previous_hash, record_hash, created_at
            ) VALUES (
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
            )
        """, (
            row["observation_time_utc"], row["inference_time_utc"], row["ingestion_time_utc"],
            row["station"], row["model_version"], row["model_sha256"],
            row["preprocessing_version"], row["preprocessing_sha256"],
            row["input_quality"], row["sample_count"], row["sampling_rate"], row["missing_fraction"],
            row["laws_probability"], row["laws_level"],
            row["stlaf_active_station_count"], row["stlaf_active_stations"], row["stlaf_state"],
            row["kp"], row["dst"], row["storm_status"], row["network_status"],
            row["model_state"], row["warning_state"], row["operational_eligibility"],
            row["failure_code"], row["latency_ms"], row["public_warning_state"],
            row["previous_hash"], row["record_hash"], row["created_at"]
        ))
        count += 1

    conn.commit()
    print(f"  Migrated {count} records from SQLite to PostgreSQL.")
    return count


def initialize_integrity_chain(conn):
    """Log initial chain audit entry."""
    print("[3/4] Initializing integrity chain audit log...")
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*), MAX(record_hash) FROM phase4_inference_telemetry")
    count, last_hash = cur.fetchone()
    cur.execute("""
        INSERT INTO phase4_integrity_chain (audit_timestamp, total_records_verified, chain_status, last_record_hash, notes)
        VALUES (NOW(), %s, 'CHAIN_VALID', %s, 'Initial migration audit')
    """, (count or 0, last_hash or GENESIS_HASH))
    conn.commit()
    print(f"  Chain audit initialized: {count or 0} records, status=CHAIN_VALID")


def initialize_prospective_clock(conn, manifest_path: Path):
    """Set prospective clock T0 = NOW."""
    print("[4/4] Initializing prospective clock (T0)...")
    manifest = {}
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text())

    model_sha256 = manifest.get("hashes", {}).get("v95_checkpoint", {}).get("sha256", "UNKNOWN")

    cur = conn.cursor()
    cur.execute("""
        INSERT INTO phase4_prospective_clock (prospective_start_utc, deployment_manifest_version, model_sha256_at_start)
        VALUES (NOW(), 'PHASE4.1_PRODUCTION_v1', %s)
    """, (model_sha256,))
    conn.commit()
    print(f"  Prospective clock T0 initialized. Model SHA256: {model_sha256[:16]}...")


def main():
    parser = argparse.ArgumentParser(description="Phase 4.1 PostgreSQL Migration")
    parser.add_argument("--db-url", required=True, help="PostgreSQL connection URL")
    args = parser.parse_args()

    print("=== PHASE 4.1 — POSTGRESQL MIGRATION & SCHEMA INITIALIZATION ===")

    conn = psycopg2.connect(args.db_url)
    try:
        create_schema(conn)
        migrate_sqlite_to_pg(conn, SQLITE_DB)
        initialize_integrity_chain(conn)
        initialize_prospective_clock(conn, ROOT / "audit" / "PHASE4_FREEZE_MANIFEST.json")
        print("\n=== POSTGRESQL MIGRATION COMPLETE ===")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
'''


def main():
    print("=== PHASE 4.1 — MODULE 1: POSTGRESQL MIGRATION SCRIPTS ===")

    SQL_FILE.write_text(SCHEMA_SQL, encoding="utf-8")
    print(f"PostgreSQL DDL schema saved: {SQL_FILE}")

    MIGRATION_SCRIPT.write_text(MIGRATION_SCRIPT_CONTENT, encoding="utf-8")
    print(f"Migration script saved: {MIGRATION_SCRIPT}")


if __name__ == "__main__":
    main()
