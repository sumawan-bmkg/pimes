#!/bin/bash
# PHASE 4.2 - FINAL VERIFICATION SNAPSHOT
set -eo pipefail
source /etc/pimes/phase4.env
export PGPASSWORD PGHOST PGPORT PGUSER PGDATABASE

echo "=== DAEMON ==="
systemctl is-active pimes-phase4-shadow.service 2>/dev/null || echo "UNKNOWN"

echo ""
echo "=== PROSPECTIVE CLOCK ==="
psql -t -A -c "SELECT id, clock_type, prospective_start_utc, model_sha256_at_start FROM phase4_prospective_clock;"

echo ""
echo "=== DATA CLASS COUNTS ==="
psql -t -A -c "SELECT data_class, COUNT(*) FROM phase4_inference_telemetry GROUP BY data_class ORDER BY data_class;"

echo ""
echo "=== CHAIN BREAKS ==="
psql -t -A -c "
WITH allrec AS (SELECT id, record_hash, previous_hash FROM phase4_inference_telemetry ORDER BY id)
SELECT COUNT(*) FROM allrec a1 JOIN allrec a2 ON a2.id = a1.id - 1
WHERE a1.previous_hash != a2.record_hash;"

echo ""
echo "=== LATEST LIVE_BMKG ==="
psql -t -A -c "SELECT id, station, data_class, laws_level, warning_state, public_warning_state, observation_time_utc FROM phase4_inference_telemetry WHERE data_class = 'LIVE_BMKG' ORDER BY id DESC LIMIT 3;"

echo ""
echo "=== MANIFEST ==="
ls -la /opt/pimes/laws/PHASE4_FINAL_FREEZE_MANIFEST.json
