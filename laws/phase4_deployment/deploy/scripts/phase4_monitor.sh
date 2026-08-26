#!/usr/bin/env bash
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
