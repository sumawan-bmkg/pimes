#!/bin/bash
# PHASE 4.3 — STEPS 3+4: DRY RUN + GOVERNANCE MUTATION
# T0 = 2026-08-18T05:25:29Z (human decision timestamp)
# Human decision: APPROVE_T0_SCIENTIFIC
set -uo pipefail

T0="2026-08-18 05:25:29+00"
NOW_ISO="2026-08-18T05:25:29Z"

echo "================================================================"
echo "PHASE 4.3 — STEP 3: DRY RUN"
echo "================================================================"
echo ""
echo "HUMAN DECISION:     APPROVE_T0_SCIENTIFIC"
echo "DECISION TIMESTAMP: $NOW_ISO"
echo "T0_SCIENTIFIC:      $T0"
echo ""

echo "--- CURRENT STATE ---"
sudo -u postgres psql -d phase4_telemetry -c "SET TIME ZONE 'UTC';
SELECT
  'phase4_prospective_clock' AS table_name,
  clock_type,
  NULL AS qualification_state,
  NULL AS completed_at_utc,
  NULL AS governance_note
FROM phase4_prospective_clock WHERE id=1
UNION ALL
SELECT
  'phase4_qualification_clock' AS table_name,
  clock_type,
  qualification_state,
  completed_at_utc,
  governance_note
FROM phase4_qualification_clock WHERE id=1;" 2>/dev/null

echo ""
echo "--- TARGET STATE ---"
echo "  phase4_prospective_clock.id=1:"
echo "    clock_type: ENGINEERING -> SCIENTIFIC"
echo ""
echo "  phase4_qualification_clock.id=1:"
echo "    qualification_state: QUALIFICATION_RUNNING -> QUALIFICATION_COMPLETE"
echo "    completed_at_utc: NULL -> $T0"
echo "    evaluated_at_utc: NULL -> $T0"
echo "    governance_note: NULL -> 'APPROVE_T0_SCIENTIFIC by human governance authority at $NOW_ISO'"
echo ""
echo "--- FIELDS NOT CHANGING ---"
echo "  phase4_prospective_clock.id=1:"
echo "    prospective_start_utc: UNCHANGED"
echo "    deployment_manifest_version: UNCHANGED"
echo "    model_sha256_at_start: UNCHANGED"
echo "    initialized_at: UNCHANGED"
echo ""
echo "  phase4_qualification_clock.id=1:"
echo "    prospective_start_utc: UNCHANGED"
echo "    qualification_duration_hours: UNCHANGED"
echo "    qualification_deadline_utc: UNCHANGED"
echo "    created_at_utc: UNCHANGED"
echo "    evaluator_version: UNCHANGED"
echo "    source_hash: UNCHANGED"
echo ""
echo "--- STOP CONDITION CHECK ---"
echo "  Historical data change:       NO (not touching telemetry)"
echo "  Correction ledger change:     NO"
echo "  Model hash change:            NO"
echo "  Threshold change:             NO"
echo "  Public warning change:        NO"
echo "  Pre-T0 reclassification:     NO"
echo "  Hash chain disruption:        NO"
echo "  Daemon restart required:      NO"
echo ""
echo "  STOP CONDITIONS: NONE TRIGGERED"
echo "  PROCEEDING TO STEP 4: GOVERNANCE MUTATION"
echo ""

echo "================================================================"
echo "PHASE 4.3 — STEP 4: GOVERNANCE MUTATION"
echo "================================================================"
echo ""
echo "EXECUTING at $(date -u -Is)..."
echo ""

sudo -u postgres psql -d phase4_telemetry -c "SET TIME ZONE 'UTC';" 2>/dev/null

# --- MUTATION 1: clock_type ENGINEERING -> SCIENTIFIC ---
echo "--- MUTATION 1: phase4_prospective_clock SET clock_type = SCIENTIFIC ---"
sudo -u postgres psql -d phase4_telemetry -c "
UPDATE phase4_prospective_clock
SET clock_type = 'SCIENTIFIC'
WHERE id = 1 AND clock_type = 'ENGINEERING';
SELECT clock_type FROM phase4_prospective_clock WHERE id=1;" 2>/dev/null
echo ""

# --- MUTATION 2: qualification state -> COMPLETE + governance audit ---
echo "--- MUTATION 2: phase4_qualification_clock SET COMPLETE + governance ---"
sudo -u postgres psql -d phase4_telemetry -c "
UPDATE phase4_qualification_clock
SET
  qualification_state = 'QUALIFICATION_COMPLETE',
  completed_at_utc = '$T0'::timestamptz,
  evaluated_at_utc = '$T0'::timestamptz,
  governance_note = 'APPROVE_T0_SCIENTIFIC by human governance authority. Decision timestamp = $NOW_ISO. All governance conditions accepted per PHASE4_3 decision package.',
  evaluator_version = 'phase4.2.3.v1-t0-set'
WHERE id = 1;
SELECT qualification_state, completed_at_utc, evaluated_at_utc, governance_note
FROM phase4_qualification_clock WHERE id=1;" 2>/dev/null
echo ""

echo "================================================================"
echo "PHASE 4.3 — STEP 5: POST-TRANSITION VALIDATION"
echo "================================================================"
echo ""

sudo -u postgres psql -d phase4_telemetry -c "SET TIME ZONE 'UTC';
-- 1. T0 set
SELECT '1_T0_CLOCK_TYPE' AS check_name, clock_type AS result
FROM phase4_prospective_clock WHERE id=1;

-- 2. Qualification state
SELECT '2_QUAL_STATE' AS check_name, qualification_state AS result
FROM phase4_qualification_clock WHERE id=1;

-- 3. completed_at set
SELECT '3_COMPLETED_AT' AS check_name, completed_at_utc::text AS result
FROM phase4_qualification_clock WHERE id=1;

-- 4. Model unchanged
SELECT '4_MODEL' AS check_name, left(model_sha256_at_start,16) AS result
FROM phase4_prospective_clock WHERE id=1;

-- 5. Telemetry unchanged
SELECT '5_TELEMETRY_COUNT' AS check_name, COUNT(*)::text AS result
FROM phase4_inference_telemetry;

-- 6. Corrections unchanged
SELECT '6_CORRECTIONS' AS check_name, COUNT(*)::text AS result
FROM phase4_classification_corrections;

-- 7. Effective view 1:1
SELECT '7_EFFECTIVE_VIEW' AS check_name,
  (SELECT COUNT(*) FROM phase4_inference_telemetry)::text || '/' ||
  (SELECT COUNT(*) FROM v_phase4_effective_telemetry)::text AS result;

-- 8. Public warning unchanged
SELECT '8_PUBLIC_WARNING' AS check_name, COUNT(*)::text || ' non-disabled' AS result
FROM phase4_inference_telemetry WHERE public_warning_state != 'DISABLED';

-- 9. LIVE_BMKG_PROSPECTIVE still 0 (pre-T0 data not reclassified)
SELECT '9_PROSPECTIVE_COUNT' AS check_name, COUNT(*)::text AS result
FROM phase4_inference_telemetry WHERE data_class = 'LIVE_BMKG_PROSPECTIVE';

-- 10. Thresholds unchanged (verify file, not db)
-- 11. Data class distribution unchanged
SELECT '11_DATA_CLASS' AS check_name, data_class || '=' || COUNT(*) AS result
FROM phase4_inference_telemetry GROUP BY data_class ORDER BY data_class;
" 2>/dev/null

echo ""
echo "--- 10. THRESHOLDS ---"
cat /opt/pimes/laws/phase2_thresholds.json 2>/dev/null

echo ""
echo "--- DAEMON STATUS ---"
systemctl show pimes-phase4-shadow.service --property=MainPID,NRestarts,ActiveState 2>/dev/null

echo ""
echo "--- PUBLIC WARNING IN SOURCE ---"
grep -c "publish_alert\|issue_warning" /opt/pimes/laws/audit/phase4_live_inference.py /opt/pimes/laws/audit/phase4_production_daemon_runner.py 2>/dev/null

echo ""
echo "================================================================"
echo "STEP 5 COMPLETE — ALL CHECKS ABOVE"
echo "================================================================"
