#!/bin/bash
# PHASE 4.2.2 — READ-ONLY 72H QUALIFICATION FORENSIC AUDIT
# No modifications. Evidence gathering only.
set -uo pipefail

echo "########## PHASE A+B: SYSTEMD + PROCESS ##########"
systemctl is-active pimes-phase4-shadow.service
systemctl is-enabled pimes-phase4-shadow.service
systemctl show pimes-phase4-shadow.service -p ActiveState -p SubState -p ActiveEnterTimestamp -p ExecMainStartTimestamp -p MainPID -p NRestarts -p ExecMainStatus -p Result
PID=$(systemctl show -p MainPID --value pimes-phase4-shadow.service)
echo "PID=$PID"
ps -fp "$PID" 2>/dev/null || echo "ps failed"
echo "EXE: $(readlink -f /proc/$PID/exe 2>/dev/null)"
echo "CWD: $(readlink -f /proc/$PID/cwd 2>/dev/null)"
echo "ENV_NAMES (redacted):"
if [ -r /proc/$PID/environ ]; then
  tr '\0' '\n' < /proc/$PID/environ | sed -E 's/=.*/=[REDACTED]/' | sort
else
  echo "environ not readable (needs root)"
fi

echo ""
echo "########## PHASE C: SOURCE LINEAGE (ExecStart + env) ##########"
# ExecStart resolved via systemctl
systemctl cat pimes-phase4-shadow.service | grep -E "ExecStart|EnvironmentFile|User=|Group=|WorkingDirectory"
echo "--- /etc/pimes/phase4.env KEYS (redacted) ---"
if [ -r /etc/pimes/phase4.env ]; then
  sed -E 's/=.*/=[REDACTED]/' /etc/pimes/phase4.env
else
  echo "not readable as $(whoami)"
fi

echo ""
echo "########## PHASE D: POSTGRESQL INVENTORY ##########"
export PGPASSWORD=$(grep -oP '(?<=^PGPASSWORD=).*' /etc/pimes/phase4.env | head -1)
export PGHOST=$(grep -oP '(?<=^PGHOST=).*' /etc/pimes/phase4.env | head -1)
export PGPORT=$(grep -oP '(?<=^PGPORT=).*' /etc/pimes/phase4.env | head -1)
export PGUSER=$(grep -oP '(?<=^PGUSER=).*' /etc/pimes/phase4.env | head -1)
export PGDATABASE=$(grep -oP '(?<=^PGDATABASE=).*' /etc/pimes/phase4.env | head -1)
echo "CONN: host=$PGHOST port=$PGPORT user=$PGUSER db=$PGDATABASE"

echo "--- DATABASES (as postgres) ---"
sudo -u postgres psql -lqt | cut -d '|' -f1 | grep -v '^ *$' || true

echo "--- SCHEMAS ($PGDATABASE) ---"
psql -d "$PGDATABASE" -t -A -c "SELECT nspname FROM pg_namespace WHERE nspname NOT IN ('pg_catalog','information_schema','pg_toast') ORDER BY nspname;" 2>&1

echo "--- ALL OBJECTS ($PGDATABASE) ---"
psql -d "$PGDATABASE" -t -A -F'|' -c "SELECT n.nspname, c.relname, CASE c.relkind WHEN 'r' THEN 'TABLE' WHEN 'v' THEN 'VIEW' WHEN 'm' THEN 'MATVIEW' WHEN 'S' THEN 'SEQUENCE' WHEN 'p' THEN 'PARTITIONED_TABLE' ELSE c.relkind::text END FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname NOT IN ('pg_catalog','information_schema','pg_toast') ORDER BY n.nspname, c.relname;" 2>&1

echo "--- OBJECT NAME SEARCH (telemetry/heartbeat/correction/effective/qualification/governance/phase4/clock/prospective) ---"
psql -d "$PGDATABASE" -t -A -F'|' -c "SELECT n.nspname, c.relname, c.relkind::text FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname NOT IN ('pg_catalog','information_schema','pg_toast') AND (c.relname ILIKE '%telemetry%' OR c.relname ILIKE '%heartbeat%' OR c.relname ILIKE '%correction%' OR c.relname ILIKE '%effective%' OR c.relname ILIKE '%qualification%' OR c.relname ILIKE '%governance%' OR c.relname ILIKE '%phase4%' OR c.relname ILIKE '%clock%' OR c.relname ILIKE '%prospective%') ORDER BY n.nspname, c.relname;" 2>&1

echo "--- COLUMN SEARCH (qualification/t0/prospective/mode/state) ---"
psql -d "$PGDATABASE" -t -A -F'|' -c "SELECT table_name, column_name, data_type FROM information_schema.columns WHERE (column_name ILIKE '%qualification%' OR column_name ILIKE '%t0%' OR column_name ILIKE '%prospective%' OR column_name ILIKE '%mode%' OR column_name ILIKE '%clock%' OR column_name ILIKE '%warning_state%') ORDER BY table_name, column_name;" 2>&1

echo ""
echo "########## PHASE E: RECORD AUDIT ##########"
echo "--- TELEMETRY TABLE ---"
psql -d "$PGDATABASE" -t -A -c "SELECT 'phase4_inference_telemetry' AS tbl, COUNT(*) AS cnt FROM phase4_inference_telemetry;" 2>&1
psql -d "$PGDATABASE" -t -A -F'|' -c "SELECT id, observation_time_utc, inference_time_utc, ingestion_time_utc, station, data_class, public_warning_state, warning_state, record_hash FROM phase4_inference_telemetry ORDER BY id DESC LIMIT 5;" 2>&1
psql -d "$PGDATABASE" -t -A -F'|' -c "SELECT data_class, COUNT(*) FROM phase4_inference_telemetry GROUP BY data_class ORDER BY data_class;" 2>&1
psql -d "$PGDATABASE" -t -A -c "SELECT 'MIN_ID', MIN(id) FROM phase4_inference_telemetry UNION ALL SELECT 'MAX_ID', MAX(id) FROM phase4_inference_telemetry UNION ALL SELECT 'COUNT', COUNT(*) FROM phase4_inference_telemetry;" 2>&1

echo "--- PROSPECTIVE CLOCK ---"
psql -d "$PGDATABASE" -t -A -F'|' -c "SELECT * FROM phase4_prospective_clock ORDER BY id;" 2>&1
psql -d "$PGDATABASE" -t -A -F'|' -c "SELECT column_name, data_type FROM information_schema.columns WHERE table_name='phase4_prospective_clock' ORDER BY ordinal_position;" 2>&1

echo "--- CORRECTION LEDGER ---"
psql -d "$PGDATABASE" -t -A -c "SELECT 'CORRECTION_COUNT', COUNT(*) FROM phase4_classification_corrections;" 2>&1
psql -d "$PGDATABASE" -t -A -F'|' -c "SELECT correction_id, record_id, original_data_class, corrected_data_class, operator FROM phase4_classification_corrections ORDER BY correction_id;" 2>&1

echo "--- EFFECTIVE VIEW ---"
psql -d "$PGDATABASE" -t -A -c "SELECT 'EFFECTIVE_VIEW_COUNT', COUNT(*) FROM v_phase4_effective_telemetry;" 2>&1

echo "--- OTHER TABLES COUNTS ---"
for t in phase4_schema_version phase4_system_health phase4_integrity_chain; do
  psql -d "$PGDATABASE" -t -A -c "SELECT '$t', COUNT(*) FROM $t;" 2>&1 | head -2
done

echo ""
echo "########## PHASE F: SNAPSHOT #1 ##########"
echo "NOW_UTC=$(date -u -Is)"
psql -d "$PGDATABASE" -t -A -F'|' -c "SELECT 'MAX_ID', COALESCE(MAX(id),0) FROM phase4_inference_telemetry UNION ALL SELECT 'TOTAL', COUNT(*) FROM phase4_inference_telemetry UNION ALL SELECT 'MAX_INGEST', COALESCE(MAX(ingestion_time_utc)::text,'none') FROM phase4_inference_telemetry;" 2>&1
psql -d "$PGDATABASE" -t -A -c "SELECT COALESCE(MAX(ingestion_time_utc)::text,'none') FROM phase4_inference_telemetry WHERE station='HRTBT';" 2>&1

echo ""
echo "########## PHASE H: TIME CONSISTENCY ##########"
date
date -Is
date -u -Is
timedatectl 2>/dev/null | head -8 || true
psql -d "$PGDATABASE" -t -A -c "SELECT 'NOW()=' || NOW()::text || ' | TZ=UTC';" 2>&1

echo ""
echo "########## PHASE L: PUBLIC WARNING SEARCH ##########"
grep -RniE "issue.?warning|publish.?alert|publish_alert|send_alert|public_warning|alert_publisher" /opt/pimes/laws/audit/phase4_production_daemon_runner.py /opt/pimes/laws/audit/phase4_1_03_production_daemon.py /opt/pimes/laws/phase4_deployment 2>/dev/null | head -10 || echo "no public-warning executable path found"

echo ""
echo "########## PHASE M: GOVERNANCE STATE ##########"
psql -d "$PGDATABASE" -t -A -F'|' -c "SELECT id, clock_type, prospective_start_utc FROM phase4_prospective_clock ORDER BY id;" 2>&1
psql -d "$PGDATABASE" -t -A -c "SELECT 'PUBLIC_WARNING_STATE', DISTINCT public_warning_state FROM phase4_inference_telemetry;" 2>&1

echo ""
echo "########## G: QUALIFICATION CLOCK SEARCH IN CODE ##########"
grep -RniE "qualification|72.?[Hh]|T0_SCIENTIFIC|T0_ENGINEERING|prospective_start|qualification_start|qualification_deadline" /opt/pimes/laws/audit/phase4_production_daemon_runner.py /opt/pimes/laws/audit/phase4_1_03_production_daemon.py /opt/pimes/laws/phase4_deployment/phase4_2_*.py 2>/dev/null | grep -v ".b64" | head -40 || echo "no qualification clock found in runner/daemon"

echo ""
echo "DONE"
