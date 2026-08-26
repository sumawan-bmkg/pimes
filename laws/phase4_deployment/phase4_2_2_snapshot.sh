#!/bin/bash
# Heartbeat snapshot — read-only. Usage: bash snapshot.sh
source /etc/pimes/phase4.env
export PGPASSWORD="$PGPASSWORD" PGHOST="$PGHOST" PGPORT="$PGPORT" PGUSER="$PGUSER" PGDATABASE="$PGDATABASE"
echo "SNAPSHOT_TS=$(date -u -Is)"
psql -d "$PGDATABASE" -t -A -F'|' -c "SELECT 'MAX_ID', MAX(id) FROM phase4_inference_telemetry UNION ALL SELECT 'TOTAL', COUNT(*) FROM phase4_inference_telemetry UNION ALL SELECT 'MAX_INGEST', COALESCE(MAX(ingestion_time_utc)::text,'none') FROM phase4_inference_telemetry;"
psql -d "$PGDATABASE" -t -A -c "SELECT 'HRTBT_LAST_INGEST=' || COALESCE(MAX(ingestion_time_utc)::text,'none') FROM phase4_inference_telemetry WHERE station='HRTBT';"
psql -d "$PGDATABASE" -t -A -c "SELECT 'HRTBT_LAST_ID=' || COALESCE(MAX(id)::text,'none') FROM phase4_inference_telemetry WHERE station='HRTBT';"
