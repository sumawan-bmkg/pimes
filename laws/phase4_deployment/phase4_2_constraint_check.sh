#!/bin/bash
# STEP 17 - read-only constraint check + trigger check
set -eo pipefail
source /etc/pimes/phase4.env
export PGPASSWORD PGHOST PGPORT PGUSER PGDATABASE
echo "=== CONSTRAINTS phase4_inference_telemetry ==="
psql -t -A -c "SELECT conname, pg_get_constraintdef(oid) FROM pg_constraint WHERE conrelid = 'phase4_inference_telemetry'::regclass;"
echo ""
echo "=== CONSTRAINTS phase4_prospective_clock ==="
psql -t -A -c "SELECT conname, pg_get_constraintdef(oid) FROM pg_constraint WHERE conrelid = 'phase4_prospective_clock'::regclass;"
echo ""
echo "=== TRIGGERS phase4_inference_telemetry ==="
psql -t -A -c "SELECT tgname, pg_get_triggerdef(oid) FROM pg_trigger WHERE tgrelid = 'phase4_inference_telemetry'::regclass AND NOT tgisinternal;"
echo ""
echo "=== data_class NULL count ==="
psql -t -A -c "SELECT COUNT(*) FROM phase4_inference_telemetry WHERE data_class IS NULL;"
echo ""
echo "=== columns nullable check ==="
psql -t -A -c "SELECT column_name, is_nullable FROM information_schema.columns WHERE table_name='phase4_inference_telemetry' AND column_name IN ('data_class','record_hash','previous_hash','observation_time_utc');"
