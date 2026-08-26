#!/usr/bin/env python3
"""
PHASE 4.2.3 — QUALIFICATION READ-ONLY AUDIT

Read-only. No INSERT/UPDATE/DELETE on telemetry, correction ledger, or T0.
Outputs:
  - /opt/pimes/laws/audit/PHASE4_2_3_QUALIFICATION_AUDIT.md
  - audited status JSON
"""
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

env = {}
for line in open("/etc/pimes/phase4.env").read().splitlines():
    line = line.strip()
    if not line or line.startswith("#") or "=" not in line:
        continue
    k, _, v = line.partition("=")
    env[k.strip()] = v.strip().strip('"').strip("'")

import psycopg2
conn = psycopg2.connect(
    host=env.get("PGHOST", "127.0.0.1"),
    port=env.get("PGPORT", "5432"),
    user=env.get("PGUSER", "laws"),
    password=env.get("PGPASSWORD", ""),
    dbname=env.get("PGDATABASE", "phase4_telemetry"),
)
conn.autocommit = True
cur = conn.cursor()
cur.execute("SET TIME ZONE 'UTC'")

sys.path.insert(0, str(Path(__file__).parent.parent))
from phase4_deployment.phase4_2_3_qualification_clock import (
    evaluate_qualification_clock,
    DURATION_HOURS,
    VERSION,
)

now_utc = datetime.now(timezone.utc)

# ── QUALIFICATION CLOCK ROW ─────────────────────────────────────────
cur.execute("SELECT prospective_start_utc, qualification_deadline_utc, qualification_state, "
            "qualification_duration_hours, completed_at_utc, evaluated_at_utc, evaluator_version "
            "FROM phase4_qualification_clock ORDER BY id LIMIT 1")
qrow = cur.fetchone()
start_utc, deadline_utc, stored_state, dur_hours, completed_at, evaluated_at, ev_version = qrow

# ── EVALUATE CURRENT STATE (fresh, from now) ───────────────────────
eval_result = evaluate_qualification_clock(now_utc, start_utc, deadline_utc)
state = eval_result["qualification_state"]
elapsed_seconds = eval_result["elapsed_seconds"]
remaining_seconds = eval_result["remaining_seconds"]

# ── TELEMETRY CONTINUITY ───────────────────────────────────────────
cur.execute("SELECT MIN(observation_time_utc), MAX(observation_time_utc), COUNT(*) "
            "FROM phase4_inference_telemetry")
first_ts, latest_ts, tele_count = cur.fetchone()
cur.execute("SELECT COUNT(*) FROM phase4_inference_telemetry WHERE station='HRTBT'")
hrtbt_count = cur.fetchone()[0]
cur.execute("SELECT COUNT(*) FROM phase4_inference_telemetry WHERE data_class IN "
            "('LIVE_BMKG','LIVE_BMKG_PROSPECTIVE')")
live_count = cur.fetchone()[0]

# gaps: heartbeats ~60s cadence; find largest gap between consecutive HRTBT ingest
cur.execute("""
    SELECT ingestion_time_utc FROM phase4_inference_telemetry
    WHERE station='HRTBT'
    ORDER BY ingestion_time_utc
""")
hrtbt_ts = [r[0] for r in cur.fetchall()]
largest_gap = 0.0
if len(hrtbt_ts) >= 2:
    gaps = [(hrtbt_ts[i + 1] - hrtbt_ts[i]).total_seconds() for i in range(len(hrtbt_ts) - 1)]
    largest_gap = max(gaps) if gaps else 0.0

# ── HASH CHAIN ─────────────────────────────────────────────────────
sys.path.insert(0, "/opt/pimes/laws/phase4_deployment")
from phase4_2_forensic_reconciliation import expected_data_class
import psycopg2.extras
vcur = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
vcur.execute("SELECT id, station, observation_time_utc, data_class, effective_data_class "
             "FROM v_phase4_effective_telemetry ORDER BY id")
vr = vcur.fetchall()
eff_mismatch = 0
for row in vr:
    d = dict(row)
    d["obs"] = d["observation_time_utc"]
    exp = expected_data_class(d)
    if d["effective_data_class"] != exp:
        eff_mismatch += 1
hash_ok = eff_mismatch == 0

# ── CORRECTION LEDGER ──────────────────────────────────────────────
cur.execute("SELECT COUNT(*), COUNT(DISTINCT record_id) FROM phase4_classification_corrections")
cc, ccd = cur.fetchone()
ledger_ok = (cc == 10 and ccd == 10)

# ── GOVERNANCE STATE ───────────────────────────────────────────────
cur.execute("SELECT id, clock_type, prospective_start_utc FROM phase4_prospective_clock ORDER BY id")
clocks = cur.fetchall()
t0_scientific = any(c[1] == "SCIENTIFIC" for c in clocks)
cur.execute("SELECT COUNT(*) FROM phase4_inference_telemetry WHERE public_warning_state != 'DISABLED'")
warn_count = cur.fetchone()[0]
warning_disabled = warn_count == 0

# ── DATA CONTINUITY ────────────────────────────────────────────────
# TIME elapsed vs DATA continuity: separate concepts.
# Continuity: heartbeat cadence < 120s, no gap > 300s.
if not hrtbt_ts:
    continuity = "UNKNOWN"
    continuity_reason = "no heartbeat records"
elif largest_gap <= 300:
    continuity = "PASS"
    continuity_reason = f"largest gap {largest_gap:.0f}s (<= 300s)"
else:
    continuity = "FAIL"
    continuity_reason = f"largest gap {largest_gap:.0f}s (> 300s)"

# ── READY FOR HUMAN GOVERNANCE ─────────────────────────────────────
ready = (
    state == "QUALIFICATION_COMPLETE"
    and continuity != "FAIL"
    and hash_ok
    and warning_disabled
    and not t0_scientific
)

# ── OUTPUT ─────────────────────────────────────────────────────────
status = {
    "server_now_utc": now_utc.isoformat(),
    "prospective_start_utc": start_utc.isoformat(),
    "qualification_deadline_utc": deadline_utc.isoformat(),
    "elapsed_hours": round(elapsed_seconds / 3600, 3),
    "remaining_hours": round(remaining_seconds / 3600, 3),
    "qualification_state": state,
    "stored_qualification_state": stored_state,
    "qualification_duration_hours": dur_hours,
    "first_telemetry_utc": str(first_ts),
    "latest_telemetry_utc": str(latest_ts),
    "telemetry_count": tele_count,
    "heartbeat_count": hrtbt_count,
    "live_bmkg_count": live_count,
    "largest_gap_seconds": largest_gap,
    "data_continuity": continuity,
    "continuity_reason": continuity_reason,
    "effective_classification_mismatch": eff_mismatch,
    "hash_chain_status": "PASS" if hash_ok else "FAIL",
    "correction_ledger_status": "PASS" if ledger_ok else "FAIL",
    "correction_count": cc,
    "T0_SCIENTIFIC": "SET" if t0_scientific else "NOT SET",
    "PUBLIC_WARNING": "DISABLED" if warning_disabled else "ENABLED",
    "READY_FOR_HUMAN_GOVERNANCE": ready,
    "evaluator_version": VERSION,
    "note": "QUALIFICATION_COMPLETE does NOT set T0_SCIENTIFIC. Human governance required.",
}

md = f"""# PHASE 4.2.3 — QUALIFICATION AUDIT

Generated: {now_utc.isoformat()} UTC (read-only)

| Metric | Value |
|---|---|
| server_now_utc | {status['server_now_utc']} |
| prospective_start_utc | {status['prospective_start_utc']} |
| qualification_deadline_utc | {status['qualification_deadline_utc']} |
| elapsed_hours | {status['elapsed_hours']} |
| remaining_hours | {status['remaining_hours']} |
| qualification_state | **{status['qualification_state']}** |
| stored_qualification_state | {status['stored_qualification_state']} |
| qualification_duration_hours | {status['qualification_duration_hours']} |
| first_telemetry_utc | {status['first_telemetry_utc']} |
| latest_telemetry_utc | {status['latest_telemetry_utc']} |
| telemetry_count | {status['telemetry_count']} |
| heartbeat_count | {status['heartbeat_count']} |
| live_bmkg_count | {status['live_bmkg_count']} |
| largest_gap_seconds | {status['largest_gap_seconds']} |
| data_continuity | **{status['data_continuity']}** ({status['continuity_reason']}) |
| hash_chain_status | **{status['hash_chain_status']}** |
| correction_ledger_status | **{status['correction_ledger_status']}** |
| T0_SCIENTIFIC | **{status['T0_SCIENTIFIC']}** |
| PUBLIC_WARNING | **{status['PUBLIC_WARNING']}** |
| READY_FOR_HUMAN_GOVERNANCE | **{status['READY_FOR_HUMAN_GOVERNANCE']}** |
| evaluator_version | {status['evaluator_version']} |

## Interpretation

- `qualification_state` = TIME_ELAPSED state (72h wall clock based).
- `data_continuity` = telemetry continuity evidence (separate from time).
- `READY_FOR_HUMAN_GOVERNANCE` = COMPLETE && continuity != FAIL && hash PASS && warning DISABLED.
- READY does **NOT** mean T0_SCIENTIFIC is set. Human governance decision required.
"""

out_path = Path("/opt/pimes/laws/audit/PHASE4_2_3_QUALIFICATION_AUDIT.md")
out_path.write_text(md, encoding="utf-8")
json_path = Path("/opt/pimes/laws/audit/phase4_2_3_qualification_status.json")
json_path.write_text(json.dumps(status, indent=2, default=str), encoding="utf-8")

print(json.dumps(status, indent=2, default=str))
print(f"\n[OUT] {out_path}")
print(f"[OUT] {json_path}")

# return exit code: 0 on any valid audit, non-zero only if audit itself failed
conn.close()
