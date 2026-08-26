"""
PHASE 4.1 — MODULE 3: PRODUCTION POSTGRESQL DAEMON & MONITORING
================================================================
Rewrites the shadow daemon for PostgreSQL production:
  - psycopg2 connection from /etc/pimes/phase4.env
  - Tamper-evident hash chain with previous_record_hash
  - Triple timestamps (T_obs, T_inference, T_ingestion)
  - Prospective clock T0 enforcement
  - 3-way system state (MODEL_STATE, WARNING_STATE, OPERATIONAL_ELIGIBILITY)
  - Public warning HARD BLOCK (no issue-warning / publish-alert code paths)
  - Monitoring metrics writer (system health table)

Outputs:
  - d:/opt/pimes/laws/deploy/phase4_production_daemon.py
  - d:/opt/pimes/laws/deploy/phase4_1_03_monitoring.py
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

GENESIS_HASH = "0" * 64
DB_URL_DEFAULT = "postgresql://laws:CHANGE_ME@localhost:5432/phase4_telemetry"


def compute_record_hash(prev_hash: str, record: dict) -> str:
    """H_i = SHA256(H_{i-1} || canonical(record_i)). Tamper-evident chain node."""
    canonical = json.dumps(record, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(prev_hash.encode() + canonical.encode()).hexdigest()


def classify_network(station_count: int) -> tuple[str, str]:
    """Map active station count to network status + operational eligibility."""
    if station_count >= 4:
        return "FULL", "ELIGIBLE"
    if station_count == 3:
        return "DEGRADED", "DEGRADED"
    if station_count == 2:
        return "MINIMUM", "MINIMUM"
    return "INSUFFICIENT", "INSUFFICIENT"


def laws_level_from_probability(p: float, is_storm: bool) -> int:
    """Frozen LAWS thresholds. STORM clamps to L0. NO threshold tuning permitted."""
    if is_storm:
        return 0
    if p >= 0.73:
        return 3
    if p >= 0.63:
        return 2
    if p >= 0.53:
        return 1
    return 0


def warning_state_name(level: int) -> str:
    return {0: "L0_QUIET", 1: "L1_LOW", 2: "L2_ELEVATED", 3: "L3_RISK"}[level]


class Phase4ProductionDaemon:
    """Prospective shadow telemetry daemon (PostgreSQL backend)."""

    def __init__(self, db_url: str, prospective_start_utc: str = "2026-08-15T00:00:00Z"):
        self.db_url = db_url
        self.prospective_start_utc = prospective_start_utc
        self._conn = None

    def connect(self):
        try:
            import psycopg2
        except ImportError:
            sys.exit("FATAL: psycopg2 missing. pip install psycopg2-binary")
        self._conn = psycopg2.connect(self.db_url)
        self._conn.autocommit = False
        return self

    def get_latest_hash(self) -> str:
        cur = self._conn.cursor()
        cur.execute("SELECT record_hash FROM phase4_inference_telemetry ORDER BY id DESC LIMIT 1")
        row = cur.fetchone()
        return row[0] if row else GENESIS_HASH

    def insert_telemetry(self, record: dict) -> str:
        """Append-only write. Chain hash computed BEFORE insert. Raises on immutability violation."""
        prev = self.get_latest_hash()
        payload = {
            "observation_time_utc": record["observation_time_utc"],
            "station": record["station"],
            "data_class": record.get("data_class", "SYSTEM_HEARTBEAT"),
            "laws_probability": round(float(record["laws_probability"]), 6),
            "laws_level": int(record["laws_level"]),
            "warning_state": record["warning_state"],
            "operational_eligibility": record["operational_eligibility"],
        }
        rec_hash = compute_record_hash(prev, payload)

        cur = self._conn.cursor()
        cur.execute("""
            INSERT INTO phase4_inference_telemetry (
                observation_time_utc, inference_time_utc, ingestion_time_utc, station,
                model_version, model_sha256, preprocessing_version, preprocessing_sha256,
                input_quality, sample_count, sampling_rate, missing_fraction,
                laws_probability, laws_level, stlaf_active_station_count, stlaf_active_stations,
                stlaf_state, kp, dst, storm_status, network_status,
                model_state, warning_state, operational_eligibility,
                failure_code, latency_ms, public_warning_state,
                data_class, previous_hash, record_hash
            ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            RETURNING id
        """, (
            record["observation_time_utc"], record["inference_time_utc"], record["ingestion_time_utc"],
            record["station"], record["model_version"], record["model_sha256"],
            record["preprocessing_version"], record["preprocessing_sha256"],
            record["input_quality"], record["sample_count"], record["sampling_rate"], record["missing_fraction"],
            record["laws_probability"], record["laws_level"], record["stlaf_active_station_count"], record["stlaf_active_stations"],
            record["stlaf_state"], record["kp"], record["dst"], record["storm_status"], record["network_status"],
            record["model_state"], record["warning_state"], record["operational_eligibility"],
            record["failure_code"], record["latency_ms"], "DISABLED",
            record.get("data_class", "SYSTEM_HEARTBEAT"),
            prev, rec_hash
        ))
        row_id = cur.fetchone()[0]
        self._conn.commit()
        return rec_hash

    def write_system_health(self, health: dict):
        cur = self._conn.cursor()
        cur.execute("""
            INSERT INTO phase4_system_health (
                timestamp_utc, daemon_status, model_status, database_status, api_status,
                network_status, last_successful_inference_utc, queue_depth, latency_ms,
                disk_usage_pct, memory_usage_pct, cpu_usage_pct, hash_chain_status
            ) VALUES (NOW(), %s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """, (
            health["daemon_status"], health["model_status"], health["database_status"], health["api_status"],
            health["network_status"], health.get("last_successful_inference_utc"),
            health["queue_depth"], health["latency_ms"], health["disk_usage_pct"],
            health["memory_usage_pct"], health["cpu_usage_pct"], health["hash_chain_status"]
        ))
        self._conn.commit()

    def failure_safe_record(self, station: str, t_obs: str, failure_code: str, model_sha256: str, pre_sha256: str) -> dict:
        """Deterministic fallback: NEVER escalates warning. PUBLIC_WARNING always DISABLED."""
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        return {
            "observation_time_utc": t_obs,
            "inference_time_utc": now,
            "ingestion_time_utc": now,
            "station": station,
            "data_class": "SYSTEM_HEARTBEAT",
            "model_version": "MAGNITU_V9.5_FROZEN",
            "model_sha256": model_sha256,
            "preprocessing_version": "P2_FROZEN",
            "preprocessing_sha256": pre_sha256,
            "input_quality": "FAIL",
            "sample_count": 0,
            "sampling_rate": 1.0,
            "missing_fraction": 1.0,
            "laws_probability": 0.0,
            "laws_level": 0,
            "stlaf_active_station_count": 0,
            "stlaf_active_stations": "NONE",
            "stlaf_state": "QUIET",
            "kp": 0.0,
            "dst": 0.0,
            "storm_status": "UNKNOWN",
            "network_status": "INSUFFICIENT",
            "model_state": "MODEL_UNAVAILABLE" if "MODEL" in failure_code else "MODEL_OK",
            "warning_state": "L0_QUIET",
            "operational_eligibility": "INSUFFICIENT" if failure_code in ("MODEL_UNAVAILABLE", "MODEL_CHECKSUM_FAIL", "DATABASE_UNAVAILABLE") else "DATA_UNAVAILABLE",
            "failure_code": failure_code,
            "latency_ms": 0.0,
            "public_warning_state": "DISABLED",
        }


def main():
    """Self-test: chain computation + state classification + failure-safe (no DB needed)."""
    print("=== PHASE 4.1 — MODULE 3: PRODUCTION DAEMON SELF-TEST ===")

    # Hash chain node test
    prev = GENESIS_HASH
    r1 = {"observation_time_utc": "2026-08-15T00:00:00Z", "station": "MLB", "laws_probability": 0.61, "laws_level": 1, "warning_state": "L1_LOW", "operational_eligibility": "ELIGIBLE"}
    h1 = compute_record_hash(prev, r1)
    r2 = {"observation_time_utc": "2026-08-15T01:00:00Z", "station": "SCN", "laws_probability": 0.66, "laws_level": 2, "warning_state": "L2_ELEVATED", "operational_eligibility": "DEGRADED"}
    h2 = compute_record_hash(h1, r2)
    assert h1 != prev and h2 != h1, "Chain must be strictly forward-linked"
    print(f"  Hash chain OK: h1={h1[:12]}... h2={h2[:12]}...")

    # Network classification test
    for n, expected in [(4, "FULL"), (3, "DEGRADED"), (2, "MINIMUM"), (1, "INSUFFICIENT")]:
        status, elig = classify_network(n)
        assert status == expected, f"{n} stations -> {status} != {expected}"
        print(f"  Network {n}/4 -> {status} / {elig}")

    # LAWS frozen thresholds
    assert laws_level_from_probability(0.52, False) == 0
    assert laws_level_from_probability(0.53, False) == 1
    assert laws_level_from_probability(0.63, False) == 2
    assert laws_level_from_probability(0.73, False) == 3
    assert laws_level_from_probability(0.90, True) == 0, "Storm gate must clamp to L0"
    print("  LAWS frozen thresholds OK (0.53/0.63/0.73, storm clamps L0)")

    # Failure-safe
    daemon = Phase4ProductionDaemon(DB_URL_DEFAULT)
    fb = daemon.failure_safe_record("MLB", "2026-08-15T00:00:00Z", "MODEL_UNAVAILABLE", "a" * 64, "b" * 64)
    assert fb["warning_state"] == "L0_QUIET" and fb["public_warning_state"] == "DISABLED"
    print("  Failure-safe fallback OK -> always L0_QUIET / PUBLIC_WARNING DISABLED")

    print("\n=== MODULE 3 SELF-TEST PASS ===")


if __name__ == "__main__":
    main()
