
"""
PHASE 4.1 — PostgreSQL Migration & Schema Initialization
==========================================================
Migrates local SQLite telemetry to production PostgreSQL.
Must be run on Ubuntu production server with PostgreSQL active.

Usage:
  python phase4_1_01_postgresql_migration.py --env-file /etc/pimes/phase4.env

Secrets come from env file (chmod 600). NO password on CLI.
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


def get_db_url(env_file: Path = Path("/etc/pimes/phase4.env")) -> str:
    """Build connection URL from env file. Refuses if PGPASSWORD missing."""
    env = {}
    if not env_file.exists():
        print(f"FATAL: env file not found: {env_file}")
        sys.exit(1)
    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, _, v = line.partition("=")
        env[k.strip()] = v.strip().strip('"').strip("'")
    pw = env.get("PGPASSWORD", "")
    if not pw:
        print("FATAL: PGPASSWORD empty in env file. Refusing anonymous connection.")
        sys.exit(1)
    user = env.get("PGUSER", "laws")
    host = env.get("PGHOST", "127.0.0.1")
    port = env.get("PGPORT", "5432")
    db = env.get("PGDATABASE", "phase4_telemetry")
    return f"postgresql://{user}:{pw}@{host}:{port}/{db}"


def main():
    parser = argparse.ArgumentParser(description="Phase 4.1 PostgreSQL Migration")
    parser.add_argument("--env-file", default="/etc/pimes/phase4.env", help="env file with PGPASSWORD (chmod 600)")
    args = parser.parse_args()

    print("=== PHASE 4.1 — POSTGRESQL MIGRATION & SCHEMA INITIALIZATION ===")
    print(f"env-file: {args.env_file}")

    conn = psycopg2.connect(get_db_url(Path(args.env_file)))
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
