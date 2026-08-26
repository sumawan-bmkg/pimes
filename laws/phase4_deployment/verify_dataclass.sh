#!/bin/bash
# PHASE 4.2 - Verify data_class on new records (DB part, run as laws)
set -eo pipefail
source /etc/pimes/phase4.env
export PGPASSWORD PGHOST PGPORT PGUSER PGDATABASE

echo "=== LATEST 6 RECORDS (incl data_class) ==="
psql -t -A -c "SELECT id, station, data_class, warning_state, observation_time_utc FROM phase4_inference_telemetry ORDER BY id DESC LIMIT 6;"

echo ""
echo "=== DATA CLASS COUNTS ==="
psql -t -A -c "SELECT data_class, COUNT(*) FROM phase4_inference_telemetry GROUP BY data_class ORDER BY data_class;"

echo ""
echo "=== LATEST HEARTBEAT data_class ==="
psql -t -A -c "SELECT id, station, data_class FROM phase4_inference_telemetry WHERE station = 'HRTBT' ORDER BY id DESC LIMIT 3;"
