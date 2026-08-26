#!/bin/bash
# Verify data_class classification correctness
set -eo pipefail
source /etc/pimes/phase4.env
export PGPASSWORD PGHOST PGPORT PGUSER PGDATABASE

echo "=== DATA CLASS COUNTS ==="
psql -t -A -c "SELECT data_class, COUNT(*) FROM phase4_inference_telemetry GROUP BY data_class ORDER BY data_class;"

echo ""
echo "=== LIVE_BMKG RECORDS (all) ==="
psql -t -A -c "SELECT id, station, observation_time_utc FROM phase4_inference_telemetry WHERE data_class = 'LIVE_BMKG' ORDER BY id;"

echo ""
echo "=== SCN/YOG/SBG NON-2026 RECORDS (suspicious) ==="
psql -t -A -c "SELECT id, station, observation_time_utc, data_class FROM phase4_inference_telemetry WHERE station IN ('SCN','YOG','SBG') AND observation_time_utc < '2026-08-01' ORDER BY id LIMIT 15;"

echo ""
echo "=== LATEST LIVE BMKG ==="
psql -t -A -c "SELECT id, station, observation_time_utc, data_class FROM phase4_inference_telemetry WHERE data_class = 'LIVE_BMKG' ORDER BY id DESC LIMIT 5;"

echo ""
echo "=== PROSPECTIVE CLOCK ==="
psql -t -A -c "SELECT id, clock_type, prospective_start_utc, model_sha256_at_start FROM phase4_prospective_clock;"
