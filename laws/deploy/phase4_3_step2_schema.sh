#!/bin/bash
# PHASE 4.3 — STEP 2/3 SUPPORT: READ-ONLY SCHEMA + T0 LOCATION CHECK
set -uo pipefail

echo "=== phase4_prospective_clock SCHEMA ==="
sudo -u postgres psql -d phase4_telemetry -c "\d+ public.phase4_prospective_clock" 2>/dev/null

echo "=== phase4_qualification_clock SCHEMA ==="
sudo -u postgres psql -d phase4_telemetry -c "\d+ public.phase4_qualification_clock" 2>/dev/null

echo "=== search T0 column across schema ==="
sudo -u postgres psql -d phase4_telemetry -c "
SELECT table_name, column_name
FROM information_schema.columns
WHERE column_name ILIKE '%t0%'
   OR column_name ILIKE '%scientific%'
ORDER BY table_name;" 2>/dev/null

echo "=== all columns phase4_prospective_clock (full row) ==="
sudo -u postgres psql -d phase4_telemetry -c "SELECT * FROM phase4_prospective_clock;" 2>/dev/null

echo "=== governance/decision tables? ==="
sudo -u postgres psql -d phase4_telemetry -c "
SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY tablename;" 2>/dev/null

echo "=== integrity chain table check ==="
sudo -u postgres psql -d phase4_telemetry -c "\d+ public.phase4_integrity_chain" 2>/dev/null | head -20
