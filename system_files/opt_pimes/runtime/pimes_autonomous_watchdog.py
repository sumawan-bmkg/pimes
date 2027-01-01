#!/usr/bin/env python3
# PIMES V9.5 Autonomous System Watchdog & Self-Healing Monitor
import os, sys, json, hashlib, subprocess, time
from datetime import datetime, timezone, timedelta
import psycopg2

LOG_DIR = "/opt/pimes/runtime/logs"
os.makedirs(LOG_DIR, exist_ok=True)
LOG_FILE = os.path.join(LOG_DIR, "watchdog.log")
STATUS_FILE = "/opt/pimes/runtime/watchdog_status.json"

EXPECTED_HASHES = {
    "onnx": "57085b6850a87d74361177d1142e3d4f6865d5c835e27b9e9776292e7b8da818",
    "stlaf": "4b28193b21be66745344f1d1cbd10258fcc079996b811432cd2ee61db52389e9",
    "priors": "2dfd6133086a93f322db1a396fe1566d1771e4a5bed972ad5090db8b1ad89015",
    "stations": "a7db641bad280d42423acb932090a6b4958725c8929c1f6ac8146a81459ab88b"
}

PATHS = {
    "onnx": "/opt/pimes/laws/core/weights/v8_supcon_merged.onnx",
    "stlaf": "/opt/pimes/laws/downstream/lt_laf/station_activity.py",
    "priors": "/opt/pimes/laws/edge/models/priors_stacked.npy",
    "stations": "/opt/pimes/laws/edge/models/stations.json"
}

def log(msg):
    ts = datetime.now(timezone(timedelta(hours=7))).strftime("%Y-%m-%d %H:%M:%S WIB")
    line = f"[{ts}] {msg}"
    print(line)
    try:
        with open(LOG_FILE, "a") as f:
            f.write(line + "\n")
    except Exception:
        pass

def check_scientific_hashes():
    actual = {}
    drift = False
    for k, p in PATHS.items():
        if os.path.exists(p):
            with open(p, "rb") as f:
                h = hashlib.sha256(f.read()).hexdigest()
                actual[k] = h
                if h != EXPECTED_HASHES.get(k):
                    drift = True
                    log(f"[CRITICAL] SHA256 Drift on {k}! Expected {EXPECTED_HASHES.get(k)}, Got {h}")
        else:
            actual[k] = "NOT_FOUND"
            drift = True
            log(f"[CRITICAL] Missing core file {p}!")
    return actual, not drift

def check_database():
    try:
        conn = psycopg2.connect("dbname=pocc user=bmkg connect_timeout=5")
        cur = conn.cursor()
        cur.execute("SELECT count(*) FROM pipeline_runs WHERE worker = 'LAWS_STLAF_PRODUCTION_DAEMON';")
        runs = cur.fetchone()[0]
        cur.execute("SELECT start_time FROM pipeline_runs WHERE worker = 'LAWS_STLAF_PRODUCTION_DAEMON' ORDER BY start_time DESC LIMIT 1;")
        last_st = cur.fetchone()
        cur.close()
        conn.close()
        
        stale_sec = 0
        if last_st and last_st[0]:
            st = last_st[0]
            if st.tzinfo is None:
                st = st.replace(tzinfo=timezone.utc)
            stale_sec = int((datetime.now(timezone.utc) - st).total_seconds())
            
        return True, runs, stale_sec
    except Exception as e:
        log(f"[ERROR] Database connection failed: {e}")
        return False, 0, 999999

def check_systemd():
    services = ["pimes-web.service", "pimes-intelligence.timer", "pimes-daily-cycle.timer"]
    status_dict = {}
    for s in services:
        res = subprocess.run(["systemctl", "is-active", s], capture_output=True, text=True)
        st = res.stdout.strip()
        status_dict[s] = st
        if st != "active":
            log(f"[WARNING] Unit {s} is {st}!")
    return status_dict

def main():
    log("=== Running PIMES Autonomous Watchdog Check ===")
    hashes, hashes_ok = check_scientific_hashes()
    db_ok, runs_count, stale_sec = check_database()
    units_status = check_systemd()
    
    overall = "HEALTHY"
    if not hashes_ok:
        overall = "CRITICAL_DRIFT"
    elif not db_ok or stale_sec > 3600:
        overall = "CRITICAL_STALE"
    elif stale_sec > 1200 or not all(v == "active" for v in units_status.values()):
        overall = "DEGRADED"
        
    report = {
        "timestamp_wib": datetime.now(timezone(timedelta(hours=7))).strftime("%Y-%m-%d %H:%M:%S WIB"),
        "overall_status": overall,
        "scientific_core": {
            "status": "FROZEN_BIT_EXACT" if hashes_ok else "DRIFT_DETECTED",
            "hashes": hashes
        },
        "database": {
            "status": "CONNECTED" if db_ok else "ERROR",
            "daemon_runs": runs_count,
            "stale_seconds": stale_sec
        },
        "units": units_status
    }
    
    try:
        with open(STATUS_FILE, "w") as f:
            json.dump(report, f, indent=2)
    except Exception as e:
        log(f"[ERROR] Failed writing watchdog status file: {e}")
        
    log(f"=== Watchdog Finished: Overall Status = {overall}, Core = {'FROZEN' if hashes_ok else 'DRIFT'}, Stale = {stale_sec}s ===")

if __name__ == "__main__":
    main()
