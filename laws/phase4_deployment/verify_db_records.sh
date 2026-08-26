#!/bin/bash
# Verify Phase 4.1 production DB records + clock monotonicity
# T_obs <= T_inference <= T_ingestion
echo "=== DB RECORD VERIFICATION ==="

# Pull env (strip CR from Windows-origin template)
PGHOST=$(grep '^PGHOST=' /etc/pimes/phase4.env | cut -d= -f2 | tr -d '\r')
PGPORT=$(grep '^PGPORT=' /etc/pimes/phase4.env | cut -d= -f2 | tr -d '\r')
PGDATABASE=$(grep '^PGDATABASE=' /etc/pimes/phase4.env | cut -d= -f2 | tr -d '\r')
PGUSER=$(grep '^PGUSER=' /etc/pimes/phase4.env | cut -d= -f2 | tr -d '\r')
PGPASSWORD=$(grep '^PGPASSWORD=' /etc/pimes/phase4.env | cut -d= -f2 | tr -d '\r')

export PGPASSWORD

echo "count / latest:"
psql -h "$PGHOST" -p "$PGPORT" -U "$PGUSER" -d "$PGDATABASE" -tAc \
  "SELECT COUNT(*), MAX(id) FROM phase4_inference_telemetry;"

echo ""
echo "latest 3 records (id, station, t_obs, t_inf, t_ing, state, warning, public):"
psql -h "$PGHOST" -p "$PGPORT" -U "$PGUSER" -d "$PGDATABASE" -tAc \
  "SELECT id, station, observation_time_utc, inference_time_utc, ingestion_time_utc, model_state, warning_state, public_warning_state FROM phase4_inference_telemetry ORDER BY id DESC LIMIT 3;"

echo ""
echo "clock monotonicity violations (should be 0):"
psql -h "$PGHOST" -p "$PGPORT" -U "$PGUSER" -d "$PGDATABASE" -tAc \
  "SELECT COUNT(*) FROM phase4_inference_telemetry WHERE NOT (observation_time_utc <= inference_time_utc AND inference_time_utc <= ingestion_time_utc);"

echo ""
echo "chain break count (should be 0):"
psql -h "$PGHOST" -p "$PGPORT" -U "$PGUSER" -d "$PGDATABASE" -tAc \
  "SELECT COUNT(*) FROM phase4_inference_telemetry t1 JOIN phase4_inference_telemetry t2 ON t1.id + 1 = t2.id WHERE t2.previous_hash != t1.record_hash;"

echo ""
echo "public_warning_state distribution:"
psql -h "$PGHOST" -p "$PGPORT" -U "$PGUSER" -d "$PGDATABASE" -tAc \
  "SELECT public_warning_state, COUNT(*) FROM phase4_inference_telemetry GROUP BY public_warning_state;"
