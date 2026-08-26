#!/bin/bash
set -eo pipefail
source /etc/pimes/phase4.env
export PGPASSWORD PGHOST PGPORT PGUSER PGDATABASE

echo "=== CHAIN INTEGRITY (last 8, live records) ==="
psql -t -A -c "
WITH tail AS (
  SELECT id, station, record_hash, previous_hash
  FROM phase4_inference_telemetry
  WHERE station != 'HRTBT'
  ORDER BY id DESC LIMIT 8
)
SELECT t1.id, t1.station, (t1.previous_hash = t2.record_hash) AS chain_ok
FROM tail t1
LEFT JOIN tail t2 ON t2.id = t1.id - 1
ORDER BY t1.id;"

echo ""
echo "=== FULL CHAIN BREAK COUNT (all records) ==="
psql -t -A -c "
WITH allrec AS (SELECT id, record_hash, previous_hash FROM phase4_inference_telemetry ORDER BY id)
SELECT COUNT(*) AS breaks
FROM allrec a1 JOIN allrec a2 ON a2.id = a1.id - 1
WHERE a1.previous_hash != a2.record_hash;"

echo ""
echo "=== TIMESTAMP MONOTONICITY (last 6 live) ==="
psql -t -A -c "
SELECT id, station,
  (observation_time_utc <= inference_time_utc) AS t_obs_le_t_inf,
  (inference_time_utc <= ingestion_time_utc) AS t_inf_le_t_ing
FROM phase4_inference_telemetry
WHERE station != 'HRTBT'
ORDER BY id DESC LIMIT 6;"
