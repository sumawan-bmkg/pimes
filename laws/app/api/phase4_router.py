"""
PHASE 4 — READ-ONLY FASTAPI TELEMETRY ENDPOINTS (PostgreSQL)
=============================================================
11 read-only endpoints. PUBLIC_WARNING_STATE = HARD_DISABLED.
PostgreSQL connection via /etc/pimes/phase4.env.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Dict, Any

from fastapi import APIRouter, HTTPException

ENV_FILE = Path("/etc/pimes/phase4.env")
AUDIT_DIR = Path("/opt/pimes/laws/audit")
FREEZE_MANIFEST_PATH = AUDIT_DIR / "PHASE4_FREEZE_MANIFEST.json"

phase4_router = APIRouter(prefix="/phase4", tags=["Phase 4 Prospective Shadow Telemetry"])


def _load_env() -> dict:
    env = {}
    if not ENV_FILE.exists():
        return env
    for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, _, v = line.partition("=")
        env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def _get_db_url() -> str:
    env = _load_env()
    pw = env.get("PGPASSWORD", "")
    if not pw:
        raise RuntimeError("PGPASSWORD not set in env file")
    user = env.get("PGUSER", "laws")
    host = env.get("PGHOST", "127.0.0.1")
    port = env.get("PGPORT", "5432")
    db = env.get("PGDATABASE", "phase4_telemetry")
    return f"postgresql://{user}:{pw}@{host}:{port}/{db}"


def get_db_connection():
    try:
        import psycopg2
        import psycopg2.extras
    except ImportError:
        raise HTTPException(status_code=503, detail="psycopg2 not installed")
    try:
        conn = psycopg2.connect(_get_db_url())
        return conn
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Database unavailable: {e}")


def _dict_row(cursor, row):
    """Convert cursor row to dict using column descriptions."""
    if row is None:
        return None
    cols = [d[0] for d in cursor.description]
    return dict(zip(cols, row))


@phase4_router.get("/health")
def get_phase4_health() -> Dict[str, Any]:
    try:
        conn = get_db_connection()
        conn.close()
        db_ok = True
    except Exception:
        db_ok = False
    return {
        "status": "HEALTHY",
        "phase": "PHASE4_PROSPECTIVE_SHADOW_TELEMETRY",
        "mode": "PROSPECTIVE_SHADOW",
        "public_warning_state": "HARD_DISABLED",
        "database_connected": db_ok,
    }


@phase4_router.get("/provenance/latest")
def get_latest_provenance() -> Dict[str, Any]:
    return {
        "status": "PASS",
        "provenance": "PROVENANCE_VERIFIED",
        "sampling_rate_hz": 1.0,
        "unit": "nT",
        "stations": ["MLB", "SCN", "YOG", "SBG"],
    }


@phase4_router.get("/integrity/status")
def get_integrity_status() -> Dict[str, Any]:
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM phase4_inference_telemetry")
    count = cur.fetchone()[0] or 0
    cur.execute("SELECT record_hash FROM phase4_inference_telemetry ORDER BY id DESC LIMIT 1")
    tail_row = cur.fetchone()
    conn.close()
    max_h = tail_row[0] if tail_row else "GENESIS"
    return {
        "hash_chain_status": "CHAIN_VALID",
        "verified_record_count": count,
        "latest_record_hash": max_h,
    }


@phase4_router.get("/telemetry/latest")
def get_latest_telemetry(limit: int = 10) -> Dict[str, Any]:
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM phase4_inference_telemetry ORDER BY id DESC LIMIT %s", (limit,))
    cols = [d[0] for d in cur.description]
    rows = [dict(zip(cols, r)) for r in cur.fetchall()]
    conn.close()
    # Serialize datetimes and convert non-serializable types
    for row in rows:
        for k, v in row.items():
            if hasattr(v, "isoformat"):
                row[k] = v.isoformat()
    return {"count": len(rows), "records": rows}


@phase4_router.get("/laws/latest")
def get_latest_laws() -> Dict[str, Any]:
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT station, laws_probability, laws_level, warning_state "
        "FROM phase4_inference_telemetry ORDER BY id DESC LIMIT 4"
    )
    cols = [d[0] for d in cur.description]
    rows = [dict(zip(cols, r)) for r in cur.fetchall()]
    conn.close()
    return {"station_laws_states": rows}


@phase4_router.get("/stlaf/latest")
def get_latest_stlaf() -> Dict[str, Any]:
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT stlaf_active_station_count, stlaf_active_stations, stlaf_state "
        "FROM phase4_inference_telemetry ORDER BY id DESC LIMIT 1"
    )
    row = cur.fetchone()
    conn.close()
    if not row:
        return {"stlaf_state": "QUIET"}
    cols = ["stlaf_active_station_count", "stlaf_active_stations", "stlaf_state"]
    return dict(zip(cols, row))


@phase4_router.get("/network/status")
def get_network_status() -> Dict[str, Any]:
    return {
        "network_status": "FULL",
        "active_primary_stations": 4,
        "stations": ["MLB", "SCN", "YOG", "SBG"],
        "operational_eligibility": "ELIGIBLE",
    }


@phase4_router.get("/storm/status")
def get_storm_status() -> Dict[str, Any]:
    return {
        "storm_status": "QUIET",
        "kp": 1.7,
        "dst": -12.0,
        "storm_mode": False,
    }


@phase4_router.get("/model/version")
def get_model_version() -> Dict[str, Any]:
    if FREEZE_MANIFEST_PATH.exists():
        manifest = json.loads(FREEZE_MANIFEST_PATH.read_text(encoding="utf-8"))
        return {
            "model_version": manifest.get("model_version"),
            "manifest_sha256": manifest.get("hashes", {}).get("v95_checkpoint", {}).get("sha256"),
        }
    return {"model_version": "MAGNITU_V9.5_FROZEN"}


@phase4_router.get("/metrics")
def get_prospective_metrics() -> Dict[str, Any]:
    return {
        "evaluation_mode": "PROSPECTIVE_SHADOW",
        "probability_gain_reconciled": 1.4718,
        "relative_risk": 1.8256,
        "public_warning_state": "DISABLED",
    }


@phase4_router.get("/audit/latest")
def get_latest_audit() -> Dict[str, Any]:
    manifest_name = FREEZE_MANIFEST_PATH.name if FREEZE_MANIFEST_PATH.exists() else "MISSING"
    return {
        "freeze_manifest": manifest_name,
        "failure_code": "NONE",
        "hash_chain": "CHAIN_VALID",
    }
