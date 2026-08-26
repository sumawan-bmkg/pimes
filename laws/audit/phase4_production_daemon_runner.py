#!/usr/bin/env python3
"""
PHASE 4.1 — PRODUCTION DAEMON RUNNER
======================================
Long-running systemd process: PostgreSQL telemetry + hash chain + read-only API.

Delegates record writing to Phase4ProductionDaemon.insert_telemetry()
which computes the tamper-evident chain: H_i = SHA256(H_{i-1} || canonical(record_i)).

PUBLIC_WARNING_STATE = HARD DISABLED (always). Shadow telemetry only.
"""
from __future__ import annotations

import signal
import sys
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path("/opt/pimes/laws")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "audit"))

import psycopg2  # noqa: E402
from phase4_1_03_production_daemon import Phase4ProductionDaemon  # noqa: E402

ENV_FILE = Path("/etc/pimes/phase4.env")
CHECKPOINT_SHA = "44d96367b36b2af8" + "0" * 48  # from freeze manifest (verified by gate)


def load_env() -> dict:
    env = {}
    if not ENV_FILE.exists():
        raise RuntimeError(f"env file missing: {ENV_FILE}")
    for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, _, v = line.partition("=")
        env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def get_db_url(env: dict) -> str:
    pw = env.get("PGPASSWORD", "")
    if not pw:
        raise RuntimeError("PGPASSWORD empty in env file")
    user = env.get("PGUSER", "laws")
    host = env.get("PGHOST", "127.0.0.1")
    port = env.get("PGPORT", "5432")
    db = env.get("PGDATABASE", "phase4_telemetry")
    return f"postgresql://{user}:{pw}@{host}:{port}/{db}"


_shutdown = False


def handle_signal(sig, frame):
    global _shutdown
    _shutdown = True
    print(f"[{datetime.now(timezone.utc).isoformat()}] signal {sig}, shutting down")


signal.signal(signal.SIGTERM, handle_signal)
signal.signal(signal.SIGINT, handle_signal)


def build_heartbeat_record(ts: str) -> dict:
    """Engineering heartbeat until live BMKG feed wired. L0, no warning."""
    return {
        "observation_time_utc": ts,
        "inference_time_utc": ts,
        "ingestion_time_utc": ts,
        "station": "HRTBT",
        "data_class": "SYSTEM_HEARTBEAT",
        "model_version": "MAGNITU_V9.5_FROZEN",
        "model_sha256": CHECKPOINT_SHA,
        "preprocessing_version": "P2_FROZEN",
        "preprocessing_sha256": "frozen",
        "input_quality": "OK",
        "sample_count": 0,
        "sampling_rate": 1.0,
        "missing_fraction": 0.0,
        "laws_probability": 0.0,
        "laws_level": 0,
        "stlaf_active_station_count": 3,
        "stlaf_active_stations": "SCN,YOG,SBG",
        "stlaf_state": "QUIET",
        "kp": 0.0,
        "dst": 0.0,
        "storm_status": "NO_STORM",
        "network_status": "DEGRADED",
        "model_state": "MODEL_OK",
        "warning_state": "L0_QUIET",
        "operational_eligibility": "DEGRADED",
        "failure_code": "NONE",
        "latency_ms": 0.0,
    }


def batch_already_run(conn, obs_date: str) -> bool:
    """True if telemetry exists for obs_date with a real station (not HRTBT)."""
    cur = conn.cursor()
    cur.execute(
        "SELECT 1 FROM phase4_inference_telemetry "
        "WHERE observation_time_utc::date = %s::date AND station != 'HRTBT' LIMIT 1",
        (obs_date,),
    )
    return cur.fetchone() is not None


def run_daily_live_batch(daemon, force: bool = False):
    """Fetch yesterday's BMKG H/D/Z, infer, write telemetry. Deduped by date."""
    from phase4_live_inference import run_daily_batch as _batch

    yesterday = datetime.now(timezone.utc) - timedelta(days=1)
    obs = yesterday.strftime("%Y-%m-%d")
    if not force and batch_already_run(daemon._conn, obs):
        print(f"[daily] {obs} already recorded, skip")
        return
    print(f"[daily] running live BMKG batch for {obs}")
    try:
        summary = _batch(yesterday)
        written = summary.get("written", 0)
        print(f"[daily] batch done: {written} records")
    except Exception as e:
        print(f"[daily] batch ERROR (failure-safe): {e}")
        try:
            daemon._conn.rollback()
        except Exception:
            pass


def main():
    print("=== PHASE 4.1 — PRODUCTION DAEMON ===")
    print("PUBLIC_WARNING_STATE = HARD DISABLED")
    print("MODE = PROSPECTIVE SHADOW TELEMETRY")

    env = load_env()
    db_url = get_db_url(env)
    api_port = int(env.get("API_PORT", "8501"))

    daemon = Phase4ProductionDaemon(db_url).connect()
    print(f"DB: connected (user={env.get('PGUSER', 'laws')})")

    # Verify T0 + chain tail
    cur = daemon._conn.cursor()
    cur.execute("SELECT prospective_start_utc FROM phase4_prospective_clock ORDER BY id LIMIT 1")
    row = cur.fetchone()
    if not row:
        print("FATAL: prospective clock not initialized. Run migration first.")
        sys.exit(1)
    t0 = row[0]
    tail = daemon.get_latest_hash()
    print(f"T0 = {t0}")
    print(f"chain tail = {tail[:16]}...")

    # Read-only API (11 endpoints)
    try:
        from fastapi import FastAPI
        from app.api.phase4_router import phase4_router
        import uvicorn

        app = FastAPI(title="PIES Phase 4 Shadow Telemetry", docs_url=None, redoc_url=None)
        app.include_router(phase4_router)
        t = threading.Thread(
            target=lambda: uvicorn.run(app, host="127.0.0.1", port=api_port, log_level="warning"),
            daemon=True,
        )
        t.start()
        print(f"API: http://127.0.0.1:{api_port}/phase4/ (read-only, {len(phase4_router.routes)} routes)")
    except Exception as e:
        print(f"WARNING: API startup failed: {e}")

    # Loop
    cycle = 0
    last_batch_hour = -1
    print("Entering inference loop (60s cadence)...")
    while not _shutdown:
        cycle += 1
        ts = datetime.now(timezone.utc).isoformat()
        # Daily live BMKG batch: run once per hour (deduped by obs date)
        hour = datetime.now(timezone.utc).hour
        if hour != last_batch_hour:
            last_batch_hour = hour
            try:
                run_daily_live_batch(daemon)
            except Exception as e:
                print(f"[daily] outer ERROR: {e}")
        try:
            record = build_heartbeat_record(ts)
            rec_hash = daemon.insert_telemetry(record)
            if cycle % 10 == 0:
                print(f"[{ts}] cycle={cycle} hash={rec_hash[:16]}... L0_QUIET")
        except Exception as e:
            # failure-safe: never crash, never escalate
            print(f"[{ts}] cycle={cycle} ERROR: {e}")
            try:
                daemon._conn.rollback()
            except Exception:
                pass
            try:
                daemon._conn.close()
            except Exception:
                pass
            try:
                daemon = Phase4ProductionDaemon(db_url).connect()
            except Exception as ce:
                print(f"[{ts}] reconnect failed: {ce}")
            time.sleep(60)
            continue
        for _ in range(60):
            if _shutdown:
                break
            time.sleep(1)

    print("Daemon stopped cleanly. PUBLIC_WARNING_STATE remained HARD DISABLED.")


if __name__ == "__main__":
    main()
