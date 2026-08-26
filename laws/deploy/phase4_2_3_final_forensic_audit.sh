#!/bin/bash
# PHASE 4.2.3 FINAL STATE FORENSIC AUDIT — READ-ONLY
# Goal: determine if stored RUNNING vs calculated COMPLETE is A (design) / B (defect) / C (ambiguity)
set -uo pipefail

echo "=========================================="
echo "PHASE 4.2.3 FINAL STATE FORENSIC AUDIT"
echo "=========================================="
echo "EXECUTED: $(date -u -Is)"
echo ""

# --- C: SERVER TIME ---
echo "=== C: SERVER TIME ==="
echo "LOCAL: $(date -Is)"
echo "UTC: $(date -u -Is)"
sudo -u postgres psql -d phase4_telemetry -c "SELECT NOW() AS db_now_utc, NOW() AT TIME ZONE 'UTC' AS db_now_utc_explicit;" 2>/dev/null
echo ""

# --- D: QUALIFICATION CLOCK SCHEMA + DATA ---
echo "=== D: QUALIFICATION CLOCK SCHEMA ==="
sudo -u postgres psql -d phase4_telemetry -c "\d+ public.phase4_qualification_clock" 2>/dev/null
echo ""
echo "=== D2: QUALIFICATION CLOCK DATA ==="
sudo -u postgres psql -d phase4_telemetry -c "SELECT * FROM public.phase4_qualification_clock;" 2>/dev/null
echo ""

# --- E: TRIGGER + FUNCTION ---
echo "=== E1: TRIGGERS ON phase4_qualification_clock ==="
sudo -u postgres psql -d phase4_telemetry -c "
SELECT tgname, tgtype, tgenabled,
       pg_get_triggerdef(oid) AS trigger_definition
FROM pg_trigger
WHERE tgrelid = 'public.phase4_qualification_clock'::regclass
  AND NOT tgisinternal;" 2>/dev/null
echo ""

echo "=== E2: QUALIFICATION/PROTECT FUNCTIONS ==="
sudo -u postgres psql -d phase4_telemetry -c "
SELECT n.nspname, p.proname,
       pg_get_functiondef(p.oid) AS def
FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
WHERE p.proname ILIKE '%qualification%'
   OR p.proname ILIKE '%protect%';" 2>/dev/null
echo ""

# --- F: SOURCE CODE GREP ---
echo "=== F: SOURCE GREP ==="
grep -rnE "QUALIFICATION_COMPLETE|QUALIFICATION_RUNNING|READY_FOR_HUMAN_GOVERNANCE|T0_SCIENTIFIC|qualification_state|qualification_deadline" \
  /opt/pimes/laws/audit/phase4_2_3_qualification_audit.py \
  /opt/pimes/laws/audit/phase4_2_3_qualification_audit.py \
  /opt/pimes/laws/validation/phase4_2_3_acceptance_gate.py \
  /opt/pimes/laws/deploy/phase4_2_3_deploy.sh \
  /opt/pimes/laws/docs/PHASE4_2_3_QUALIFICATION_GOVERNANCE.md \
  /opt/pimes/laws/phase4_deployment/phase4_2_3_qualification_clock.py \
  2>/dev/null | head -60
echo ""

# --- G: EVALUATOR MUTATION CHECK ---
echo "=== G: EVALUATOR MUTATION CHECK ==="
echo "--- UPDATE/INSERT/DELETE in evaluator ---"
grep -nE "UPDATE|INSERT|DELETE" /opt/pimes/laws/audit/phase4_2_3_qualification_audit.py 2>/dev/null || echo "  NONE FOUND"
echo ""
echo "--- completed_at_utc / evaluated_at_utc writes ---"
grep -nE "completed_at_utc|evaluated_at_utc|evaluation" /opt/pimes/laws/audit/phase4_2_3_qualification_audit.py 2>/dev/null || echo "  NONE"
echo ""
echo "--- READY_FOR_HUMAN_GOVERNANCE logic ---"
grep -nB2 -A2 "READY_FOR_HUMAN_GOVERNANCE" /opt/pimes/laws/audit/phase4_2_3_qualification_audit.py 2>/dev/null || echo "  NONE"
echo ""
echo "--- T0_SCIENTIFIC in evaluator ---"
grep -nB2 -A2 "T0_SCIENTIFIC" /opt/pimes/laws/audit/phase4_2_3_qualification_audit.py 2>/dev/null || echo "  NONE"
echo ""

# --- H: SYSTEMD ---
echo "=== H1: SERVICE UNIT ==="
sudo systemctl cat pimes-phase4-qualification.service 2>/dev/null || echo "NOT FOUND"
echo ""
echo "=== H2: TIMER UNIT ==="
sudo systemctl cat pimes-phase4-qualification.timer 2>/dev/null || echo "NOT FOUND"
echo ""
echo "=== H3: SERVICE PROPERTIES ==="
sudo systemctl show pimes-phase4-qualification.service --property=ExecStart,User,Group,Type,Restart 2>/dev/null
echo ""

# --- I: JOURNAL AROUND DEADLINE ---
echo "=== I: JOURNAL AROUND DEADLINE (03:50-04:40 UTC) ==="
sudo journalctl -u pimes-phase4-qualification.service --since "2026-08-18 03:50:00 UTC" --until "2026-08-18 04:40:00 UTC" --no-pager -l 2>/dev/null || echo "NO JOURNAL ENTRIES IN WINDOW"
echo ""

# --- J: GENERATED ARTIFACTS ---
echo "=== J1: STATUS JSON ==="
cat /opt/pimes/laws/audit/phase4_2_3_qualification_status.json 2>/dev/null || echo "NOT FOUND"
echo ""
echo "=== J2: AUDIT MD (tail) ==="
tail -30 /opt/pimes/laws/audit/PHASE4_2_3_QUALIFICATION_AUDIT.md 2>/dev/null || echo "NOT FOUND"
echo ""

# --- K: NO HIDDEN T0 TRANSITION ---
echo "=== K: T0 TRANSITION SEARCH ==="
grep -rnE "clock_type.*SCIENTIFIC|LIVE_BMKG_PROSPECTIVE|T0_SCIENTIFIC.*=" /opt/pimes/laws/audit/phase4_2_3_qualification_audit.py /opt/pimes/laws/phase4_deployment/phase4_2_3_qualification_clock.py /opt/pimes/laws/validation/phase4_2_3_acceptance_gate.py 2>/dev/null | grep -viE "NOT SET|NOT_SET|==.*NOT" | head -20
echo ""

# --- L: PERMISSIONS ---
echo "=== L: PERMISSIONS ==="
ls -la /opt/pimes/laws/audit/phase4_2_3_qualification_audit.py /opt/pimes/laws/audit/phase4_2_3_qualification_status.json /opt/pimes/laws/deploy/phase4_2_3_qualification_schema.sql 2>/dev/null
echo ""

# --- M: DB PRIVILEGES ---
echo "=== M1: TABLE GRANTS ==="
sudo -u postgres psql -d phase4_telemetry -c "
SELECT grantee, table_schema, table_name, privilege_type
FROM information_schema.role_table_grants
WHERE table_name = 'phase4_qualification_clock'
ORDER BY grantee, privilege_type;" 2>/dev/null
echo ""
echo "=== M2: ROLE INFO ==="
sudo -u postgres psql -d phase4_telemetry -c "
SELECT rolname, rolsuper, rolcreaterole, rolcreatedb, rolcanlogin
FROM pg_roles WHERE rolname IN ('laws','postgres');" 2>/dev/null
echo ""

# --- N: SOURCE HASH ---
echo "=== N: SOURCE HASH ==="
sha256sum /opt/pimes/laws/audit/phase4_2_3_qualification_audit.py 2>/dev/null
echo ""

# --- O: TIMER STATUS ---
echo "=== O: TIMER STATUS ==="
systemctl list-timers --all --no-pager 2>/dev/null | grep phase4
echo ""

# --- P: SHADOW DAEMON CONTINUITY ---
echo "=== P1: DAEMON STATUS ==="
systemctl show pimes-phase4-shadow.service --property=ActiveState,SubState,MainPID,NRestarts,ExecMainStartTimestamp 2>/dev/null
echo ""
echo "=== P2: DAEMON JOURNAL (deadline window) ==="
sudo journalctl -u pimes-phase4-shadow.service --since "2026-08-18 03:50:00 UTC" --until "2026-08-18 04:40:00 UTC" --no-pager -l 2>/dev/null | head -15
echo ""

# --- Q: TELEMETRY CONTINUITY ---
echo "=== Q1: TELEMETRY TOTAL ==="
sudo -u postgres psql -d phase4_telemetry -c "
SELECT COUNT(*) AS total_records,
       MIN(ingestion_time_utc) AS first_ingestion,
       MAX(ingestion_time_utc) AS last_ingestion
FROM public.phase4_inference_telemetry;" 2>/dev/null
echo ""
echo "=== Q2: TELEMETRY BY DATA_CLASS ==="
sudo -u postgres psql -d phase4_telemetry -c "
SELECT data_class, COUNT(*) AS n,
       MIN(ingestion_time_utc) AS first_ing,
       MAX(ingestion_time_utc) AS last_ing
FROM public.phase4_inference_telemetry
GROUP BY data_class ORDER BY data_class;" 2>/dev/null
echo ""

# --- U: DATA CLASSIFICATION CHECK ---
echo "=== U: DATA CLASS (no auto-transition to PROSPECTIVE?) ==="
sudo -u postgres psql -d phase4_telemetry -c "
SELECT data_class, COUNT(*)
FROM public.phase4_inference_telemetry
WHERE id >= (SELECT MAX(id) - 20 FROM phase4_inference_telemetry)
GROUP BY data_class;" 2>/dev/null

echo ""
echo "=== AUDIT COMPLETE ==="
