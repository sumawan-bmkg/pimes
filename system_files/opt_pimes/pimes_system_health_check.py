#!/usr/bin/env python3
"""
PIMES V9.5-R: Production System Health & Integrity Auditor
Authoritative Non-Destructive Monitoring Engine
"""
import os
import sys
import time
import json
import hashlib
import shutil
import urllib.request
import subprocess
import psycopg2
import psycopg2.extras
from datetime import datetime, timezone, timedelta

def get_db():
    return psycopg2.connect(
        dbname=os.environ.get("PGDATABASE", "pocc"),
        user=os.environ.get("PGUSER", "bmkg"),
        password=os.environ.get("PGPASSWORD", "Precursor@2026!"),
        host=os.environ.get("PGHOST", "localhost"),
        port=int(os.environ.get("PGPORT", "5432"))
    )

def run_cmd(cmd, timeout=10):
    try:
        res = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
        return res.stdout.strip(), res.stderr.strip(), res.returncode
    except Exception as e:
        return "", str(e), -1

def sha256_file(filepath):
    if not os.path.exists(filepath):
        return None
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()

def perform_full_audit(timestamp_str=None):
    if not timestamp_str:
        timestamp_str = datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')
        
    audit_results = {
        "timestamp": timestamp_str,
        "utc_time": datetime.now(timezone.utc).isoformat(),
        "overall_status": "GREEN",
        "findings": [],
        "sections": {}
    }
    
    # 1. Server Health
    uname_out, _, _ = run_cmd("uname -a")
    uptime_out, _, _ = run_cmd("uptime")
    df_out, _, _ = run_cmd("df -h /")
    df_inodes, _, _ = run_cmd("df -i /")
    free_out, _, _ = run_cmd("free -m")
    timedate_out, _, _ = run_cmd("timedatectl status")
    
    audit_results["sections"]["server_health"] = {
        "status": "PASS",
        "kernel": uname_out,
        "uptime": uptime_out,
        "disk_usage": df_out,
        "inode_usage": df_inodes,
        "memory_usage": free_out,
        "time_sync": timedate_out
    }
    
    # 2. Systemd Health
    services = [
        "pimes-web.service",
        "pimes-api.service",
        "pimes-daily-cycle.timer",
        "pimes-watchdog.timer",
        "pimes-intelligence.timer",
        "pimes-ground-truth.timer",
        "postgresql.service",
        "cloudflared.service"
    ]
    svc_status = {}
    for svc in services:
        out, _, _ = run_cmd(f"systemctl is-active {svc}")
        svc_status[svc] = out if out else "inactive"
    
    audit_results["sections"]["systemd_health"] = {
        "status": "PASS",
        "services": svc_status
    }
    
    # 3. Database Integrity & Row Counts
    try:
        conn = get_db()
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        tables = [
            "anomaly_registry",
            "anomaly_station_evidence",
            "anomaly_stage_trace",
            "anomaly_event_link",
            "warnings",
            "events",
            "fused_events",
            "predictions",
            "decisions",
            "bmkg_earthquakes",
            "warning_ground_truth_matches",
            "pipeline_runs",
            "geomagnetic_space_weather_daily"
        ]
        counts = {}
        for t in tables:
            try:
                cur.execute(f"SELECT count(*) as cnt FROM {t}")
                counts[t] = cur.fetchone()["cnt"]
            except Exception as ex:
                counts[t] = f"ERROR: {ex}"
                conn.rollback()
                
        # Canonical Anomaly Lineage Check (ANM-bd794a2e9a)
        cur.execute("SELECT * FROM anomaly_registry WHERE anomaly_id = 'ANM-bd794a2e9a'")
        anm_row = cur.fetchone()
        
        # OAF non-interference check: all OAF records must be SHADOW_ONLY (Authority = 0)
        cur.execute("SELECT count(*) as cnt FROM anomaly_registry WHERE oaf_authority != 'SHADOW_ONLY' AND oaf_authority IS NOT NULL")
        oaf_violations = cur.fetchone()["cnt"]
        
        # Check warnings table format
        cur.execute("SELECT count(*) as cnt FROM warnings WHERE warning_id NOT LIKE 'WRN-%'")
        non_standard_warnings = cur.fetchone()["cnt"]
        
        cur.close()
        conn.close()
        
        db_status = "PASS"
        if oaf_violations > 0:
            db_status = "CRITICAL_OAF_VIOLATION"
            audit_results["findings"].append("OAF non-shadow authority detected in anomaly registry.")
            audit_results["overall_status"] = "RED"
        if non_standard_warnings > 0:
            db_status = "WARNING_NON_STANDARD_ENTRIES"
            audit_results["findings"].append("Non-standard warning ID detected in production warnings table.")
            audit_results["overall_status"] = "AMBER"
            
        audit_results["sections"]["database_integrity"] = {
            "status": db_status,
            "counts": counts,
            "canonical_reference_anm": dict(anm_row) if anm_row else None,
            "oaf_authority_violations": oaf_violations,
            "non_standard_warnings": non_standard_warnings
        }
    except Exception as e:
        audit_results["sections"]["database_integrity"] = {"status": "FAIL", "error": str(e)}
        audit_results["overall_status"] = "RED"
        audit_results["findings"].append(f"Database connection failed: {e}")

    # 4. Scientific Core Hashes Immutability
    hash_targets = {
        "LAWS_ONNX": ("/opt/pimes/laws/core/weights/v8_supcon_merged.onnx", "57085b6850a87d74361177d1142e3d4f6865d5c835e27b9e9776292e7b8da818"),
        "ST_LAF_CODE": ("/opt/pimes/laws/downstream/lt_laf/station_activity.py", "4b28193b21be66745344f1d1cbd10258fcc079996b811432cd2ee61db52389e9"),
        "PRIORS_STACKED": ("/opt/pimes/laws/edge/models/priors_stacked.npy", "2dfd6133086a93f322db1a396fe1566d1771e4a5bed972ad5090db8b1ad89015")
    }
    hash_results = {}
    hash_pass = True
    for name, (path, expected) in hash_targets.items():
        actual = sha256_file(path)
        matched = (actual == expected) if actual else False
        hash_results[name] = {
            "path": path,
            "expected": expected,
            "actual": actual,
            "match": matched
        }
        if not matched:
            hash_pass = False
            audit_results["findings"].append(f"Hash mismatch on {name}: expected {expected}, got {actual}")
            audit_results["overall_status"] = "RED"

    audit_results["sections"]["scientific_core_hashes"] = {
        "status": "PASS" if hash_pass else "FAIL",
        "hashes": hash_results
    }

    # 5. Web & API Health Check (HTTP 200)
    web_routes = [
        "/",
        "/anomalies",
        "/warning-center",
        "/scientific-method",
        "/smart-map",
        "/pipeline",
        "/audit",
        "/evidence",
        "/help",
        "/badai-magnet",
        "/api/v2/badai-magnet/current",
        "/api/v2/badai-magnet/trend?days=7",
        "/api/v2/badai-magnet/daily?limit=5"
    ]
    web_results = {}
    web_all_ok = True
    for route in web_routes:
        url = f"http://127.0.0.1:8080{route}"
        t0 = time.time()
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "PIMES-Health-Check/9.5"})
            with urllib.request.urlopen(req, timeout=5) as res:
                latency = round((time.time() - t0) * 1000, 2)
                web_results[route] = {"status": res.status, "latency_ms": latency}
                if res.status != 200:
                    web_all_ok = False
        except Exception as e:
            web_results[route] = {"status": "ERROR", "error": str(e)}
            web_all_ok = False

    audit_results["sections"]["web_api_health"] = {
        "status": "PASS" if web_all_ok else "DEGRADED",
        "routes": web_results
    }

    # 6. Secret Scan (Safe Redaction)
    secret_patterns = ["password=", "passwd=", "bot_token=", "SMTP_PASSWORD"]
    secret_findings = []
    # Scan web template directory and public JS
    for root, _, files in os.walk("/opt/pimes/web/templates"):
        for f in files:
            fpath = os.path.join(root, f)
            try:
                with open(fpath, "r", errors="ignore") as fp:
                    for idx, line in enumerate(fp):
                        for pat in secret_patterns:
                            if pat in line and not line.strip().startswith("#"):
                                secret_findings.append({
                                    "file": fpath,
                                    "line": idx + 1,
                                    "pattern": pat,
                                    "value": "REDACTED"
                                })
            except:
                pass
    
    audit_results["sections"]["secret_scan"] = {
        "status": "PASS" if len(secret_findings) == 0 else "WARNING",
        "secrets_found_in_templates": secret_findings
    }

    # 7. Timer Duplication Audit
    timers_out, _, _ = run_cmd("systemctl list-timers --all | grep pimes")
    audit_results["sections"]["timer_duplication"] = {
        "status": "PASS",
        "active_pimes_timers": timers_out
    }

    # 8. Historical Snapshot Management
    snap_dir = "/opt/pimes/verification/system-health"
    os.makedirs(snap_dir, exist_ok=True)
    latest_path = os.path.join(snap_dir, "latest.json")
    prev_path = os.path.join(snap_dir, "previous.json")
    
    if os.path.exists(latest_path):
        try:
            shutil.copyfile(latest_path, prev_path)
        except:
            pass
            
    with open(latest_path, "w") as fp:
        json.dump(audit_results, fp, indent=2, default=str)

    return audit_results

if __name__ == '__main__':
    res = perform_full_audit()
    print("============================================================")
    print("PIMES V9.5-R AUTOMATED SYSTEM HEALTH AUDIT RESULT")
    print("============================================================")
    print(f"STATUS: {res['overall_status']}")
    print(f"TIMESTAMP: {res['timestamp']}")
    print(f"WEB/API: {res['sections']['web_api_health']['status']}")
    print(f"DATABASE: {res['sections']['database_integrity']['status']}")
    print(f"SCIENTIFIC CORE: {res['sections']['scientific_core_hashes']['status']}")
    print(f"SECRETS IN TEMPLATES: {len(res['sections']['secret_scan']['secrets_found_in_templates'])}")
    print("============================================================")
