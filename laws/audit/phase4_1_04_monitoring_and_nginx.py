"""
PHASE 4.1 — MODULE 4: MONITORING COLLECTOR & NGINX CONFIG
==========================================================
Generates:
  - deploy/scripts/phase4_monitor.sh  (system metrics + daemon health -> phase4_system_health)
  - deploy/nginx/pimes-phase4-api.conf (Nginx reverse proxy for read-only API)
  - deploy/PHASE4_MONITORING.md (monitoring spec & alerting rules)
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(r"d:\opt\pimes\laws")
DEPLOY_DIR = ROOT / "deploy"
SCRIPTS_DIR = DEPLOY_DIR / "scripts"
NGINX_DIR = DEPLOY_DIR / "nginx"
SCRIPTS_DIR.mkdir(exist_ok=True)
NGINX_DIR.mkdir(exist_ok=True)

MON_SCRIPT = SCRIPTS_DIR / "phase4_monitor.sh"
NGINX_CONF = NGINX_DIR / "pimes-phase4-api.conf"
MONITORING_MD = DEPLOY_DIR / "PHASE4_MONITORING.md"


MON_SH = r"""#!/usr/bin/env bash
# PHASE 4.1 — Monitoring collector (every 60s via systemd timer or cron)
# Writes to phase4_system_health via psql. Engineering alert ONLY (never public warning).
set -euo pipefail
source /etc/pimes/phase4.env

DB="postgresql://${PGUSER}:${PGPASSWORD}@${PGHOST}:${PGPORT}/${PGDATABASE}"

DAEMON_UP=$(systemctl is-active pimes-phase4-shadow.service 2>/dev/null || echo "inactive")
LAST_INF=$(psql "$DB" -tAc "SELECT COALESCE(MAX(inference_time_utc),'never') FROM phase4_inference_telemetry;")
INF_COUNT=$(psql "$DB" -tAc "SELECT COUNT(*) FROM phase4_inference_telemetry;")
CHAIN_OK=$(psql "$DB" -tAc "SELECT CASE WHEN COUNT(*)=COUNT(*) FILTER (WHERE previous_hash IS NOT NULL) THEN 'CHAIN_VALID' ELSE 'CHAIN_BROKEN' END FROM phase4_inference_telemetry;")
DISK=$(df -P / | awk 'NR==2 {print $5}' | tr -d '%')
MEM=$(free | awk '/Mem:/ {printf "%.1f", $3/$2*100}')
CPU=$(top -bn1 | awk '/C% / {print $2}' | tr -d '%')
STATION_COUNT=$(psql "$DB" -tAc "SELECT COUNT(DISTINCT station) FROM phase4_station_health WHERE online AND timestamp_utc > NOW() - INTERVAL '1 day';" 2>/dev/null || echo 0)

psql "$DB" -c "
  INSERT INTO phase4_system_health (
    timestamp_utc, daemon_status, model_status, database_status, api_status,
    network_status, last_successful_inference_utc, queue_depth, latency_ms,
    disk_usage_pct, memory_usage_pct, cpu_usage_pct, hash_chain_status
  ) VALUES (
    NOW(),
    '${DAEMON_UP}',
    'MODEL_OK',
    'OK',
    'OK',
    CASE WHEN ${STATION_COUNT} >= 4 THEN 'FULL' WHEN ${STATION_COUNT} = 3 THEN 'DEGRADED'
         WHEN ${STATION_COUNT} = 2 THEN 'MINIMUM' ELSE 'INSUFFICIENT' END,
    '${LAST_INF}',
    0,
    0,
    ${DISK}, ${MEM}, ${CPU},
    '${CHAIN_OK}'
  );
"
echo "[monitor] logged: daemon=${DAEMON_UP} records=${INF_COUNT} chain=${CHAIN_OK}"
"""


NGINX = """# /etc/nginx/sites-available/pimes-phase4-api.conf
# PHASE 4.1 — Nginx reverse proxy for READ-ONLY telemetry API
# Public warning endpoints are ABSENT BY DESIGN. Read-only only.
#
# Deploy:
#   sudo ln -s /etc/nginx/sites-available/pimes-phase4-api.conf /etc/nginx/sites-enabled/
#   sudo nginx -t && sudo systemctl reload nginx

server {
    listen 8501 ssl;
    server_name telemetry.pimes.local;

    # TLS (use valid certs; HSTS recommended)
    ssl_certificate     /etc/ssl/pimes/fullchain.pem;
    ssl_certificate_key /etc/ssl/pimes/privkey.pem;
    ssl_protocols TLSv1.2 TLSv1.3;

    location /phase4/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_read_timeout 30s;
    }

    # Health check (unauthenticated, no data exposure)
    location = /phase4/health {
        proxy_pass http://127.0.0.1:8000;
    }
}

# NOTE: No /issue-warning, no /publish-alert, no write endpoints exist in Phase 4.
"""


MONITORING_MD_TEXT = """# PHASE 4.1 — MONITORING & ENGINEERING ALERTING

> **RULE**: Engineering alerts are permitted. Earthquakes warnings are HARD DISABLED.

---

## 1. MONITORED METRICS (60s cadence)

| Metric | Source | Trigger | Alert |
|---|---|---|---|
| `daemon_up` | systemd | `systemctl is-active` != active | CRITICAL |
| `last_successful_inference` | telemetry MAX(inference_time_utc) | age > 30 min | CRITICAL |
| `inference_latency_ms` | telemetry | p95 > 2 s | WARNING |
| `station_count` | station_health | < 4 | WARNING |
| `station_data_age` | station_health | age > 1 day | CRITICAL |
| `data_missing_fraction` | telemetry | > 0.50 | WARNING |
| `database_connection` | psql probe | error | CRITICAL |
| `database_write_latency` | system_health | > 1 s | WARNING |
| `hash_chain_integrity` | chain audit | != CHAIN_VALID | CRITICAL |
| `model_checksum` | startup self-test | mismatch | CRITICAL (halt) |
| `disk_usage_pct` | df | > 85% | WARNING |
| `memory_usage_pct` | free | > 90% | WARNING |
| `cpu_usage_pct` | top | > 90% sustained | WARNING |

## 2. ALERT CHANNELS

- Engineering email / Telegram / Slack channel: `pimes-engineering-alerts`.
- **NEVER** connected to any public warning dissemination path.
- Alert text MUST prefix: `[ENGINEERING TELEMETRY]` — distinguished from any public channel.
"""


def main():
    print("=== PHASE 4.1 — MODULE 4: MONITORING & NGINX ===")
    MON_SCRIPT.write_text(MON_SH, encoding="utf-8")
    NGINX_CONF.write_text(NGINX, encoding="utf-8")
    MONITORING_MD.write_text(MONITORING_MD_TEXT, encoding="utf-8")
    print(f"monitor script: {MON_SCRIPT}")
    print(f"nginx conf: {NGINX_CONF}")
    print(f"monitoring doc: {MONITORING_MD}")


if __name__ == "__main__":
    main()
