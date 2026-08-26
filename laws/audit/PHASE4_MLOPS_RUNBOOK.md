# PHASE 4 — MLOPS OPERATIONAL RUNBOOK

> **SYSTEMD SERVICE**: `laws-shadow.service`  
> **DATABASE**: PostgreSQL (`phase4_telemetry`)  

---

## 1. SYSTEMD SERVICE CONFIGURATION (`/etc/systemd/system/laws-shadow.service`)

```ini
[Unit]
Description=BMKG MAGNITU LAWS Phase 4 Prospective Shadow Telemetry Daemon
After=network.target postgresql.service

[Service]
Type=simple
User=laws
WorkingDirectory=/opt/pimes/laws
ExecStart=/opt/pimes/laws/venv/bin/python /opt/pimes/laws/audit/phase4_shadow_telemetry_daemon.py
Restart=always
RestartSec=10
Environment="PHASE4_MODE=PROSPECTIVE_SHADOW"
Environment="PUBLIC_WARNING_STATE=DISABLED"

[Install]
WantedBy=multi-user.target
```

---

## 2. DAILY OPERATIONAL TASKS

1. **Hash-Chain Continuity Audit**: Run `python phase4_01_database_and_hash_chain.py` to verify `CHAIN_VALID`.
2. **PostgreSQL WAL Backup**: Automated backup at 02:00 UTC daily.
3. **Daily Report Generation**: Execute `phase4_05_report_generators.py`.
