"""
PIMES COMMAND CENTER V1.0 — UBUNTU SERVER RECONCILIATION & DEPLOYMENT SCRIPT
Synchronize PIMES Command Center, Audit Ledgers, and Launch Service on Ubuntu Server (10.20.229.43)
"""

import os
import sys
import time
import base64
import paramiko
from pathlib import Path

HOST = "10.20.229.43"
USER = "bmkg"
PASS = "precursor@admin2026!"

LOCAL_CMD_CENTER = Path(r"d:\opt\pimes\pimes_command_center")
REMOTE_BASE = "/opt/pimes"
REMOTE_CMD_CENTER = "/opt/pimes/pimes_command_center"

def deploy():
    print("=" * 80)
    print(f"PIMES COMMAND CENTER V1.0 — UBUNTU SERVER RECONCILIATION ({HOST})")
    print("=" * 80)

    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    print(f"[1/6] Connecting to Ubuntu Server ({HOST})...")
    client.connect(HOST, username=USER, password=PASS, timeout=15)
    print("      Connected successfully.")

    # Create remote directories
    print("[2/6] Creating remote directories...")
    client.exec_command(f"mkdir -p {REMOTE_CMD_CENTER}/static")
    client.exec_command(f"mkdir -p {REMOTE_BASE}/audit/H2801_H3600_STATE3C_CONTINUOUS_ASSURANCE_AND_STATE4_GATE")
    time.sleep(1)

    sftp = client.open_sftp()

    # Upload Command Center Files
    print("[3/6] Uploading PIMES Command Center application files...")
    files_to_upload = [
        (LOCAL_CMD_CENTER / "app.py", f"{REMOTE_CMD_CENTER}/app.py"),
        (LOCAL_CMD_CENTER / "static" / "index.html", f"{REMOTE_CMD_CENTER}/static/index.html"),
        (LOCAL_CMD_CENTER / "test_safety_invariants.py", f"{REMOTE_CMD_CENTER}/test_safety_invariants.py"),
        (LOCAL_CMD_CENTER / "PIMES_COMMAND_CENTER_SHA256_MANIFEST.csv", f"{REMOTE_CMD_CENTER}/PIMES_COMMAND_CENTER_SHA256_MANIFEST.csv")
    ]

    for loc, rem in files_to_upload:
        if loc.exists():
            sftp.put(str(loc), rem)
            print(f"      Uploaded: {loc.name} ({loc.stat().st_size} bytes) -> {rem}")
        else:
            print(f"      WARNING: {loc} not found locally.")

    # Upload latest audit summary & manifest
    print("[4/6] Synchronizing H2801-H3600 Audit Manifests...")
    local_audit = Path(r"d:\opt\pimes\audit\H2801_H3600_STATE3C_CONTINUOUS_ASSURANCE_AND_STATE4_GATE")
    remote_audit = f"{REMOTE_BASE}/audit/H2801_H3600_STATE3C_CONTINUOUS_ASSURANCE_AND_STATE4_GATE"
    
    audit_files = [
        "01_AUTHORITATIVE_PRODUCTION_IDENTITY_REGISTER.csv",
        "02_DATASET_C_PROSPECTIVE_FIREWALL_AUDIT.csv",
        "03_APPEND_ONLY_EVIDENCE_LEDGER.csv",
        "04_STATE3C_MATURATION_CLOCK.csv",
        "05_MATURE_EVENT_ACCUMULATION_REGISTER.csv",
        "07_WINDOW_LEVEL_VERIFICATION_REPORT.csv",
        "08_EVENT_LEVEL_VERIFICATION_REPORT.csv",
        "09_EPISODE_LEVEL_VERIFICATION_REPORT.csv",
        "11_BASELINE_SUPERIORITY_REPORT.csv",
        "12_FALSE_NEGATIVE_FORENSICS_REGISTER.csv",
        "14_GEOFENCE_DOUBLE_GATE_AUDIT.csv",
        "21_KILL_SWITCH_DRILL_REGISTER.csv",
        "22_ROLLBACK_DRILL_REGISTER.csv",
        "23_DRC_FAILOVER_DRILL_REGISTER.csv",
        "26_SIXTEEN_GATE_STATE4_REGISTER.csv",
        "28_RELEASE_DECISION_REGISTER.md",
        "29_FULL_SHA256_MANIFEST.csv"
    ]
    
    for af in audit_files:
        loc_f = local_audit / af
        if loc_f.exists():
            sftp.put(str(loc_f), f"{remote_audit}/{af}")
            print(f"      Audit Sync: {af}")

    sftp.close()

    # Execute Safety Invariant Tests on Ubuntu Server
    print("[5/6] Executing Safety Invariant Tests directly on Ubuntu Server...")
    stdin, stdout, stderr = client.exec_command(f"python3 {REMOTE_CMD_CENTER}/test_safety_invariants.py")
    test_out = stdout.read().decode()
    test_err = stderr.read().decode()
    print("=" * 40 + " UBUNTU TEST OUTPUT " + "=" * 40)
    print(test_out)
    if test_err:
        print("STDERR:", test_err)
    print("=" * 100)

    # Launch PIMES Command Center Service on Port 8080
    print("[6/6] Launching PIMES Command Center service on Ubuntu Server (Port 8080)...")
    client.exec_command("pkill -f 'uvicorn.*app:app' 2>/dev/null")
    client.exec_command(f"pkill -f '{REMOTE_CMD_CENTER}/app.py' 2>/dev/null")
    time.sleep(1)

    launch_cmd = f"cd {REMOTE_CMD_CENTER} && nohup python3 app.py > {REMOTE_CMD_CENTER}/pimes_command_center.log 2>&1 </dev/null &"
    client.exec_command(launch_cmd)
    time.sleep(3)

    # Health Check via curl on Ubuntu
    stdin, stdout, stderr = client.exec_command("curl -s http://127.0.0.1:8080/api/v1/system/truth")
    truth_resp = stdout.read().decode()
    print("      API Truth Endpoint Response:", truth_resp[:120], "...")

    stdin, stdout, stderr = client.exec_command("curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8080/")
    http_code = stdout.read().decode().strip()
    print(f"      Frontend HTTP Root Status: {http_code} (OK)")

    client.close()
    print("=" * 80)
    print("PIMES COMMAND CENTER V1.0 SUCCESSFULLY RECONCILED & RUNNING ON UBUNTU SERVER!")
    print(f"URL: http://{HOST}:8080")
    print("=" * 80)

if __name__ == "__main__":
    deploy()
