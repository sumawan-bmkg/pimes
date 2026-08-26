#!/bin/bash
# PHASE 4.3 — PRE-T0 CONSOLIDATED READ-ONLY STATE VERIFICATION
set -uo pipefail

echo "[[1. CLOCKS]]"
sudo -u postgres psql -d phase4_telemetry -c "SELECT NOW() AT TIME ZONE 'UTC' AS now_utc;" 2>/dev/null
sudo -u postgres psql -d phase4_telemetry -c "SELECT id, clock_type, prospective_start_utc FROM phase4_prospective_clock;" 2>/dev/null
sudo -u postgres psql -d phase4_telemetry -c "SELECT id, clock_type, prospective_start_utc, qualification_duration_hours, qualification_deadline_utc, qualification_state, completed_at_utc, evaluated_at_utc FROM phase4_qualification_clock;" 2>/dev/null

echo "[[2. TELEMETRY BY CLASS]]"
sudo -u postgres psql -d phase4_telemetry -c "SELECT data_class, COUNT(*), MIN(ingestion_time_utc), MAX(ingestion_time_utc) FROM phase4_inference_telemetry GROUP BY data_class ORDER BY data_class;" 2>/dev/null

echo "[[3. LATEST LIVE_BMKG]]"
sudo -u postgres psql -d phase4_telemetry -c "SELECT id, station, observation_time_utc, inference_time_utc, ingestion_time_utc, data_class FROM phase4_inference_telemetry WHERE data_class='LIVE_BMKG' ORDER BY id DESC LIMIT 6;" 2>/dev/null

echo "[[4. CORRECTION LEDGER]]"
sudo -u postgres psql -d phase4_telemetry -c "SELECT COUNT(*), COUNT(DISTINCT record_id), COUNT(*) FILTER (WHERE is_applied) FROM phase4_classification_corrections;" 2>/dev/null

echo "[[5. EFFECTIVE VIEW]]"
sudo -u postgres psql -d phase4_telemetry -c "SELECT (SELECT COUNT(*) FROM phase4_inference_telemetry) AS telemetry_cnt, (SELECT COUNT(*) FROM v_phase4_effective_telemetry) AS effective_cnt;" 2>/dev/null

echo "[[6. DAEMON]]"
systemctl show pimes-phase4-shadow.service --property=ActiveState,SubState,MainPID,NRestarts,ExecMainStartTimestamp 2>/dev/null
echo "--- latest daemon journal ---"
journalctl -u pimes-phase4-shadow.service --no-pager -n 3 2>/dev/null

echo "[[7. TIMER]]"
systemctl show pimes-phase4-qualification.timer --property=ActiveState,SubState,LastTriggerUSec,NextElapseUSecRealtime 2>/dev/null
echo "--- service last result ---"
systemctl show pimes-phase4-qualification.service --property=Result,ExecMainStatus,NRestarts 2>/dev/null
echo "--- latest qual journal ---"
journalctl -u pimes-phase4-qualification.service --no-pager -n 5 2>/dev/null

echo "[[8. QUAL STATUS JSON (latest)]]"
cat /opt/pimes/laws/audit/phase4_2_3_qualification_status.json 2>/dev/null

echo "[[9. THRESHOLDS]]"
cat /opt/pimes/laws/phase2_thresholds.json 2>/dev/null

echo "[[10. EVIDENCE DOCS INVENTORY]]"
ls -la /opt/pimes/laws/docs/ 2>/dev/null | tail -30
echo "--- audit dir docs ---"
ls -la /opt/pimes/laws/audit/*.md 2>/dev/null | tail -20
echo "--- backup scripts ---"
ls -la /opt/pimes/laws/deploy/scripts/ 2>/dev/null

echo "[[DONE]]"
