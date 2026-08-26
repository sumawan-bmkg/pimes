#!/usr/bin/env python3
"""
PHASE 4.2.3 — MIGRATION (additive, idempotent, transactional)

Creates phase4_qualification_clock table.
Seeds initial row from existing phase4_prospective_clock.
DOES NOT modify telemetry, correction ledger, or T0.
"""
import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

env = {}
for line in open("/etc/pimes/phase4.env").read().splitlines():
    line = line.strip()
    if not line or line.startswith("#") or "=" not in line:
        continue
    k, _, v = line.partition("=")
    env[k.strip()] = v.strip().strip('"').strip("'")

import psycopg2

conn = psycopg2.connect(
    host=env.get("PGHOST", "127.0.0.1"),
    port=env.get("PGPORT", "5432"),
    user=env.get("PGUSER", "laws"),
    password=env.get("PGPASSWORD", ""),
    dbname=env.get("PGDATABASE", "phase4_telemetry"),
)
conn.autocommit = False
cur = conn.cursor()

print("=== PHASE 4.2.3 — MIGRATION ===")

# ── PREFLIGHT ────────────────────────────────────────────────────────
print("\n--- PREFLIGHT ---")
cur.execute("SET TIME ZONE 'UTC'")
cur.execute("SELECT COUNT(*) FROM phase4_inference_telemetry")
pre_count = cur.fetchone()[0]
cur.execute("SELECT MAX(id) FROM phase4_inference_telemetry")
pre_max_id = cur.fetchone()[0]
cur.execute("SELECT MAX(ingestion_time_utc) FROM phase4_inference_telemetry")
pre_max_ingest = cur.fetchone()[0]
cur.execute("SELECT id, clock_type, prospective_start_utc FROM phase4_prospective_clock ORDER BY id LIMIT 1")
clock_row = cur.fetchone()
pre_clock_id, pre_clock_type, pre_start = clock_row
print(f"  pre_telemetry_count={pre_count}")
print(f"  pre_max_id={pre_max_id}")
print(f"  pre_max_ingest={pre_max_ingest}")
print(f"  pre_clock_type={pre_clock_type} start={pre_start}")

# Check T0
cur.execute("SELECT id, clock_type FROM phase4_prospective_clock ORDER BY id DESC")
all_clocks = cur.fetchall()
t0_scientific = any(c[1] == "SCIENTIFIC" for c in all_clocks)
print(f"  T0_SCIENTIFIC_SET={t0_scientific}")
assert not t0_scientific, "ABORT: T0_SCIENTIFIC already set"
print("  PREFLIGHT PASS")

# ── APPLY SCHEMA ─────────────────────────────────────────────────────
print("\n--- APPLY SCHEMA ---")
schema_path = Path(__file__).parent.parent / "deploy" / "phase4_2_3_qualification_schema.sql"
if not schema_path.exists():
    schema_path = Path("/opt/pimes/laws/deploy/phase4_2_3_qualification_schema.sql")
sql = schema_path.read_text()
cur.execute(sql)
print("  Schema applied (CREATE TABLE IF NOT EXISTS + trigger)")

# ── SEED INITIAL ROW ────────────────────────────────────────────────
print("\n--- SEED QUALIFICATION CLOCK ---")
cur.execute("SELECT COUNT(*) FROM phase4_qualification_clock")
exists = cur.fetchone()[0]
if exists > 0:
    print(f"  Already seeded ({exists} rows). Skipping.")
else:
    deadline = pre_start + __import__('datetime').timedelta(hours=72)
    # Source hash = SHA256 of clock parameters
    clock_params = json.dumps({
        "clock_type": pre_clock_type,
        "prospective_start_utc": str(pre_start),
        "qualification_duration_hours": 72,
        "qualification_deadline_utc": str(deadline),
    }, sort_keys=True)
    src_hash = hashlib.sha256(clock_params.encode()).hexdigest()

    cur.execute("""
        INSERT INTO phase4_qualification_clock
            (clock_type, prospective_start_utc, qualification_duration_hours,
             qualification_deadline_utc, qualification_state, created_at_utc,
             evaluator_version, source_hash, governance_note)
        VALUES (%s, %s, %s, %s, 'QUALIFICATION_RUNNING', %s, %s, %s, %s)
        RETURNING id
    """, (
        pre_clock_type, pre_start, 72, deadline,
        datetime.now(timezone.utc),
        "phase4.2.3.v1",
        src_hash,
        "Initial qualification clock seeded from phase4_prospective_clock. "
        "Duration: 72h. Deadline = prospective_start_utc + 72h.",
    ))
    qid = cur.fetchone()[0]
    print(f"  Seeded row id={qid} start={pre_start} deadline={deadline}")

# ── VERIFY MIGRATION ────────────────────────────────────────────────
print("\n--- POST-MIGRATION VERIFICATION ---")
cur.execute("SELECT COUNT(*) FROM phase4_inference_telemetry")
post_count = cur.fetchone()[0]
cur.execute("SELECT MAX(id) FROM phase4_inference_telemetry")
post_max_id = cur.fetchone()[0]
assert post_count == pre_count, f"TELEMETRY COUNT CHANGED: {pre_count} -> {post_count}"
assert post_max_id == pre_max_id, f"TELEMETRY MAX ID CHANGED: {pre_max_id} -> {post_max_id}"
print(f"  telemetry_count={post_count} (unchanged)")
print(f"  max_id={post_max_id} (unchanged)")

cur.execute("SELECT COUNT(*) FROM phase4_qualification_clock")
qcount = cur.fetchone()[0]
print(f"  qualification_clock_rows={qcount}")

cur.execute("SELECT prospective_start_utc, qualification_deadline_utc, qualification_state "
            "FROM phase4_qualification_clock LIMIT 1")
qs = cur.fetchone()
assert qs[0] == pre_start, f"START MISMATCH: {qs[0]} != {pre_start}"
assert qs[2] == "QUALIFICATION_RUNNING"
print(f"  start={qs[0]} deadline={qs[1]} state={qs[2]}")

# ── COMMIT ───────────────────────────────────────────────────────────
conn.commit()
print("\n=== MIGRATION COMPLETE ===")
print(f"  TELEMETRY: UNCHANGED ({post_count} records)")
print(f"  T0_SCIENTIFIC: NOT SET")
print(f"  CLOCK: ENGINEERING, RUNNING, deadline={qs[1]}")

conn.close()
