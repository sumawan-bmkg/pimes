import os
import sys
import json
import time
import hashlib
import csv
from datetime import datetime, timezone
from pathlib import Path
import paramiko

def run_forensic_audit():
    print("=" * 80)
    print("PIMES / EEWS V9.5-R — DAILY OPERATIONAL AUDIT & LIVE PREDICTION INSPECTION")
    print("=" * 80)

    hostname = "10.20.229.43"
    username = "bmkg"
    password = "precursor@admin2026!"

    print(f"Connecting to production server {hostname}...")
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    ssh.connect(hostname, username=username, password=password, timeout=20)
    print("Connected successfully via SSH.\n")

    def run_cmd(cmd):
        stdin, stdout, stderr = ssh.exec_command(cmd)
        out = stdout.read().decode('utf-8', errors='replace').strip()
        err = stderr.read().decode('utf-8', errors='replace').strip()
        return out, err

    # 1. Server Time & Identity
    print("[1] Verifying Server Time & Identity...")
    host_out, _ = run_cmd("hostname")
    date_out, _ = run_cmd("date")
    date_iso, _ = run_cmd("date -Is")
    timedate_out, _ = run_cmd("timedatectl")
    uptime_out, _ = run_cmd("uptime")
    uname_out, _ = run_cmd("uname -a")

    print(f"Hostname: {host_out}")
    print(f"Date: {date_out}")
    print(f"Date ISO: {date_iso}")
    print(f"Uptime: {uptime_out}")

    # Extract date YYYYMMDD from server
    server_date_str = date_iso.split('T')[0] # e.g. 2026-08-25
    audit_date_nodash = server_date_str.replace('-', '') # 20260825
    remote_audit_dir = f"/opt/pimes/audit/DAILY_OPERATIONAL_CHECK_{audit_date_nodash}"
    local_audit_dir = Path(f"d:/opt/pimes/audit/DAILY_OPERATIONAL_CHECK_{audit_date_nodash}")
    local_audit_dir.mkdir(parents=True, exist_ok=True)

    run_cmd(f"mkdir -p {remote_audit_dir}")

    # 2. System Structure & Directory Existence
    print("\n[2] Checking Directory Structure...")
    dirs_to_check = [
        "/opt/pimes",
        "/opt/pimes/laws",
        "/opt/pimes/laws/runtime",
        "/opt/pimes/laws/checkpoints",
        "/opt/pimes/pocc",
        "/opt/pimes/h5",
        "/opt/pimes/audit",
        "/opt/pimes/pimes_command_center"
    ]
    dir_results = {}
    for d in dirs_to_check:
        out, _ = run_cmd(f"test -d {d} && echo 'EXISTS' || echo 'NOT_FOUND'")
        dir_results[d] = out

    # 3. System Services Status
    print("\n[3] Checking Systemd Services...")
    failed_services, _ = run_cmd("systemctl --failed --no-pager")
    running_services, _ = run_cmd("systemctl list-units --type=service --state=running --no-pager")

    services_to_probe = [
        "pimes-phase4-shadow.service",
        "pocc-collector.service",
        "pimes-daily-cycle.service",
        "pimes-inference.service",
        "shadow-v95.service",
        "pimes-command-center.service"
    ]
    service_statuses = {}
    for s in services_to_probe:
        active, _ = run_cmd(f"systemctl is-active {s}")
        enabled, _ = run_cmd(f"systemctl is-enabled {s}")
        status_out, _ = run_cmd(f"systemctl status {s} --no-pager -n 5")
        service_statuses[s] = {
            "active": active,
            "enabled": enabled,
            "status": status_out
        }

    # 4. Systemd Timers & Cron
    print("\n[4] Checking Systemd Timers & Crontab...")
    timers_out, _ = run_cmd("systemctl list-timers --all --no-pager")
    crontab_user, _ = run_cmd("crontab -l")
    crontab_root, _ = run_cmd("sudo crontab -l 2>/dev/null || true")

    # 5. Checkpoint Verification
    print("\n[5] Verifying Model Checkpoint SHA256...")
    ckpt_path = "/opt/pimes/laws/checkpoints/optA/best_epoch24.pt"
    ckpt_sha_out, _ = run_cmd(f"sha256sum {ckpt_path} 2>/dev/null || echo 'NOT_FOUND'")
    expected_sha = "44d96367b36b2af835eb85041991269ea2a09145b83e0ae4c1531d56b580a938"

    # 6. Safety Invariants & Public Egress
    print("\n[6] Auditing Safety Invariants & Public Egress...")
    iptables_out, _ = run_cmd("sudo iptables -L -n -v 2>/dev/null || iptables -L -n -v 2>/dev/null || echo 'RESTRICTED'")
    listening_ports, _ = run_cmd("ss -tuln || netstat -tuln")
    curl_public_test, _ = run_cmd("curl -s --connect-timeout 2 http://8.8.8.8 || echo 'BLOCKED_TIMEOUT'")

    # 7. Station Data & Freshness
    print("\n[7] Auditing 24 Stations & Raw Data / H5 Repositories...")
    h5_listing, _ = run_cmd("ls -la /opt/pimes/h5 2>/dev/null || ls -la /opt/pimes/pocc 2>/dev/null || echo 'EMPTY'")
    pocc_listing, _ = run_cmd("ls -la /opt/pimes/pocc/collector 2>/dev/null || echo 'EMPTY'")

    # 8. Journal logs for today
    print("\n[8] Inspecting Today's Execution Journal...")
    journal_today, _ = run_cmd(f"journalctl --since '{server_date_str} 00:00:00' --no-pager -n 200")
    daily_orchestrator_log, _ = run_cmd(f"tail -n 100 /opt/pimes/laws/logs/daily_cycle_{audit_date_nodash}.log 2>/dev/null || tail -n 100 /opt/pimes/laws/pimes_daily_cycle.log 2>/dev/null || echo 'NO_DIRECT_LOG'")

    # 9. Latest Inference Results & Warning Products
    print("\n[9] Checking Latest Inference Output & Ledger...")
    ledger_content, _ = run_cmd(f"cat /opt/pimes/audit/M7202_RUNTIME_BURNIN/01_DAILY_RUNTIME_LEDGER.csv 2>/dev/null || echo 'NO_LEDGER'")
    dashboard_status_json, _ = run_cmd("curl -s http://127.0.0.1:8080/api/v1/system/overview 2>/dev/null || echo '{}'")
    dashboard_checklist_json, _ = run_cmd("curl -s http://127.0.0.1:8080/api/v1/checklist/daily-overview 2>/dev/null || echo '{}'")
    dashboard_detections_json, _ = run_cmd("curl -s http://127.0.0.1:8080/api/v1/detections/history 2>/dev/null || echo '{}'")

    print("\n" + "=" * 80)
    print("PROBE RESULTS SUMMARY:")
    print("=" * 80)
    print(f"Server Date: {server_date_str}")
    print(f"Checkpoint Hash Check: {ckpt_sha_out}")
    print(f"Services probed: {len(service_statuses)}")
    print("=" * 80)

    # Return raw probe data dictionary
    probe_data = {
        "hostname": host_out,
        "date_str": date_out,
        "date_iso": date_iso,
        "server_date": server_date_str,
        "audit_date_nodash": audit_date_nodash,
        "timedate": timedate_out,
        "uptime": uptime_out,
        "uname": uname_out,
        "dirs": dir_results,
        "services": service_statuses,
        "failed_services": failed_services,
        "running_services": running_services,
        "timers": timers_out,
        "crontab_user": crontab_user,
        "crontab_root": crontab_root,
        "ckpt_sha": ckpt_sha_out,
        "expected_sha": expected_sha,
        "listening_ports": listening_ports,
        "iptables": iptables_out,
        "curl_public_test": curl_public_test,
        "h5_listing": h5_listing,
        "pocc_listing": pocc_listing,
        "journal_today": journal_today,
        "daily_orchestrator_log": daily_orchestrator_log,
        "ledger_content": ledger_content,
        "dashboard_status": dashboard_status_json,
        "dashboard_checklist": dashboard_checklist_json,
        "dashboard_detections": dashboard_detections_json
    }

    ssh.close()
    return probe_data

if __name__ == "__main__":
    data = run_forensic_audit()
    with open("d:/opt/pimes/raw_probe_data.json", "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    print("\nRaw probe data saved to d:/opt/pimes/raw_probe_data.json")
