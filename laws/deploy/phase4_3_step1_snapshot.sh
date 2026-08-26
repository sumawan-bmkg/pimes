#!/bin/bash
# PHASE 4.3 — STEP 1: PRE-TRANSITION SNAPSHOT (READ-ONLY)
set -uo pipefail

echo "=== PRE-TRANSITION SNAPSHOT ($(date -u -Is)) ==="

sudo -u postgres psql -d phase4_telemetry -c "SET TIME ZONE 'UTC'; SELECT NOW() AS db_now_utc;" 2>/dev/null

sudo -u postgres psql -d phase4_telemetry -c "
SELECT
  'clock_type' AS field, p.clock_type AS value
FROM phase4_prospective_clock p ORDER BY p.id LIMIT 1;" 2>/dev/null

sudo -u postgres psql -d phase4_telemetry -c "
SELECT
  q.qualification_state,
  q.completed_at_utc,
  q.evaluated_at_utc,
  q.evaluator_version,
  q.prospective_start_utc,
  q.qualification_deadline_utc
FROM phase4_qualification_clock q ORDER BY q.id LIMIT 1;" 2>/dev/null

sudo -u postgres psql -d phase4_telemetry -c "
SELECT
  (SELECT COUNT(*) FROM phase4_inference_telemetry) AS telemetry_total,
  (SELECT COUNT(*) FROM phase4_inference_telemetry WHERE data_class='BOOTSTRAP') AS bootstrap,
  (SELECT COUNT(*) FROM phase4_inference_telemetry WHERE data_class='LIVE_BMKG') AS live_bmkg,
  (SELECT COUNT(*) FROM phase4_inference_telemetry WHERE data_class='LIVE_BMKG_PROSPECTIVE') AS live_bmkg_prospective,
  (SELECT COUNT(*) FROM phase4_inference_telemetry WHERE data_class='SYSTEM_HEARTBEAT') AS heartbeat;" 2>/dev/null

sudo -u postgres psql -d phase4_telemetry -c "
SELECT left(model_sha256_at_start,16) AS model_prefix FROM phase4_prospective_clock ORDER BY id LIMIT 1;" 2>/dev/null

sudo -u postgres psql -d phase4_telemetry -c "
SELECT COUNT(*) AS non_disabled_warnings
FROM phase4_inference_telemetry
WHERE public_warning_state != 'DISABLED';" 2>/dev/null

sudo -u postgres psql -d phase4_telemetry -c "
SELECT COUNT(*) AS mismatches
FROM phase4_inference_telemetry
WHERE model_sha256 IS NOT NULL
  AND left(model_sha256,16) != left((SELECT model_sha256_at_start FROM phase4_prospective_clock ORDER BY id LIMIT 1),16);" 2>/dev/null

sudo -u postgres psql -d phase4_telemetry -c "
SELECT MAX(id) AS max_id, MAX(hash) AS hash_head
FROM phase4_integrity_chain;" 2>/dev/null

sudo -u postgres psql -d phase4_telemetry -c "
SELECT COUNT(*) AS correction_count,
       COUNT(DISTINCT record_id) AS distinct_records
FROM phase4_classification_corrections;" 2>/dev/null

sudo -u postgres psql -d phase4_telemetry -c "
SELECT (SELECT COUNT(*) FROM phase4_inference_telemetry) AS t,
       (SELECT COUNT(*) FROM v_phase4_effective_telemetry) AS e;" 2>/dev/null

systemctl show pimes-phase4-shadow.service --property=MainPID,NRestarts,ActiveState 2>/dev/null

echo "=== SNAPSHOT COMPLETE ==="
