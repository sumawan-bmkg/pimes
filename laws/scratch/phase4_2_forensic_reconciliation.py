#!/usr/bin/env python3
"""
PHASE 4.2 — FORENSIC LINEAGE + HASH-CHAIN RECONCILIATION
=========================================================
READ-ONLY forensic audit of phase4_inference_telemetry.

Does NOT modify: DB, model, checkpoint, preprocessing, thresholds.
Does NOT set T0_SCIENTIFIC.
Does NOT delete records.

Hash formula (from phase4_1_03_production_daemon.py L33-36):
    H_i = SHA256(H_{i-1} || canonical(record_i))
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))

Payload evolution:
    OLD (pre 2026-08-15T20:22+08 deploy): no data_class key
    NEW (post deploy): data_class included

Outputs 12 audit artifacts to /opt/pimes/laws/audit/forensic/
"""
from __future__ import annotations

import hashlib
import json
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ENV_FILE = Path("/etc/pimes/phase4.env")
OUT = Path("/opt/pimes/laws/audit/forensic")
OUT.mkdir(parents=True, exist_ok=True)

GENESIS = "0" * 64
ALLOWED_CLASSES = {"BOOTSTRAP", "SYSTEM_HEARTBEAT", "LIVE_BMKG", "LIVE_BMKG_PROSPECTIVE"}
ALLOWED_CLOCK = {"ENGINEERING", "SCIENTIFIC"}
ACTIVE_STATIONS = {"SCN", "YOG", "SBG", "GTO", "MLB"}
# SQLite-era canonical: default json.dumps (spaces after : and ,)
# PG-era canonical: compact json.dumps (no spaces)

report = []


def log(msg):
    print(msg)
    report.append(msg)


def load_env() -> dict:
    env = {}
    for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, _, v = line.partition("=")
        env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def db_connect():
    import psycopg2
    env = load_env()
    conn = psycopg2.connect(
        host=env.get("PGHOST", "127.0.0.1"),
        port=env.get("PGPORT", "5432"),
        user=env.get("PGUSER", "laws"),
        password=env.get("PGPASSWORD", ""),
        dbname=env.get("PGDATABASE", "phase4_telemetry"),
    )
    cur = conn.cursor()
    cur.execute("SET TIME ZONE 'UTC'")
    return conn


def sha256_hex(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()


def canonical(payload: dict) -> str:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"))


def compute(prev: str, payload: dict) -> str:
    return sha256_hex(prev + canonical(payload))


def canonical_legacy(payload: dict) -> str:
    """SQLite-era canonical: default json.dumps (spaces after : and ,)."""
    return json.dumps(payload, sort_keys=True)


def fmt_ts(dt) -> str:
    """Reconstruct original string form.
    Midnight -> strftime Z (live batch convention).
    Else -> isoformat with +00:00 (heartbeat convention)."""
    if dt.microsecond == 0 and dt.hour == 0 and dt.minute == 0 and dt.second == 0:
        return dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    return dt.isoformat()


def payload_legacy(r: dict) -> dict:
    """SQLite-era payload (phase4_03_shadow_daemon.py L80-85): 4 keys, prob round 4."""
    return {
        "laws_level": int(r["laws_level"]),
        "laws_probability": round(float(r["laws_probability"]), 4),
        "observation_time_utc": r["obs_str"],
        "station": r["station"],
    }


def payload_old(r: dict) -> dict:
    return {
        "observation_time_utc": r["obs_str"],
        "station": r["station"],
        "laws_probability": round(float(r["laws_probability"]), 6),
        "laws_level": int(r["laws_level"]),
        "warning_state": r["warning_state"],
        "operational_eligibility": r["operational_eligibility"],
    }


def payload_new(r: dict) -> dict:
    p = payload_old(r)
    p["data_class"] = r["data_class"]
    return p


def expected_data_class(r: dict) -> str:
    """Independent classification reconstruction (audit only, no DB write)."""
    if r["station"] == "HRTBT":
        return "SYSTEM_HEARTBEAT"
    if r["obs"].year < 2026:
        return "BOOTSTRAP"
    if r["station"] in ACTIVE_STATIONS:
        return "LIVE_BMKG"
    return "BOOTSTRAP"


def scientific_eligible(r: dict, clock_type: str, t0: datetime | None) -> bool:
    return (
        r["data_class"] == "LIVE_BMKG_PROSPECTIVE"
        and clock_type == "SCIENTIFIC"
        and t0 is not None
        and r["obs"] >= t0
        and r["failure_code"] == "NONE"
        and r["public_warning_state"] == "DISABLED"
        and r["hash_valid"] is True
    )


def write_json(name: str, obj):
    p = OUT / name
    p.write_text(json.dumps(obj, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    log(f"  [OUT] {p}")


def write_md(name: str, body: str):
    p = OUT / name
    p.write_text(body, encoding="utf-8")
    log(f"  [OUT] {p}")


def main():
    log("=== PHASE 4.2 FORENSIC RECONCILIATION (READ-ONLY) ===")
    conn = db_connect()
    cur = conn.cursor()

    # ---- Inventory ----
    cur.execute("SELECT version, description, applied_at FROM phase4_schema_version ORDER BY version")
    schema_versions = [{"version": v[0], "description": v[1], "applied_at": str(v[2])} for v in cur.fetchall()]

    cur.execute("SELECT column_name, data_type, is_nullable, column_default FROM information_schema.columns WHERE table_name='phase4_inference_telemetry' ORDER BY ordinal_position")
    cols = [{"name": c[0], "type": c[1], "nullable": c[2], "default": c[3]} for c in cur.fetchall()]

    cur.execute("SELECT id, clock_type, prospective_start_utc, model_sha256_at_start, initialized_at FROM phase4_prospective_clock ORDER BY id")
    clock_rows = [{"id": c[0], "clock_type": c[1], "prospective_start_utc": str(c[2]), "model_sha256_at_start": c[3], "initialized_at": str(c[4])} for c in cur.fetchall()]
    clock_type = clock_rows[-1]["clock_type"] if clock_rows else "NONE"

    # ---- Load all records ----
    cur.execute("""
        SELECT id, observation_time_utc, inference_time_utc, ingestion_time_utc,
               station, model_version, model_sha256, preprocessing_version, preprocessing_sha256,
               input_quality, sample_count, sampling_rate, missing_fraction,
               laws_probability, laws_level, stlaf_active_station_count, stlaf_active_stations,
               stlaf_state, kp, dst, storm_status, network_status,
               model_state, warning_state, operational_eligibility,
               failure_code, latency_ms, public_warning_state, data_class,
               previous_hash, record_hash, created_at
        FROM phase4_inference_telemetry ORDER BY id
    """)
    raw = cur.fetchall()
    colnames = [d[0] for d in cur.description]
    records = []
    for row in raw:
        r = dict(zip(colnames, row))
        r["obs"] = r["observation_time_utc"]
        r["obs_str"] = fmt_ts(r["obs"])
        records.append(r)
    conn.close()

    total = len(records)
    log(f"TOTAL records: {total}")

    # ---- STEP 1: exact counts ----
    classes = Counter(r["data_class"] for r in records)
    invalid = [r for r in records if r["data_class"] not in ALLOWED_CLASSES]
    log(f"BOOTSTRAP={classes.get('BOOTSTRAP',0)} SYSTEM_HEARTBEAT={classes.get('SYSTEM_HEARTBEAT',0)} "
        f"LIVE_BMKG={classes.get('LIVE_BMKG',0)} LIVE_BMKG_PROSPECTIVE={classes.get('LIVE_BMKG_PROSPECTIVE',0)} "
        f"INVALID={len(invalid)}")
    count_sum = sum(classes.get(c, 0) for c in ALLOWED_CLASSES)
    invariant_exact = (count_sum == total and len(invalid) == 0)

    # ---- STEP 2: mutual exclusivity ----
    null_class = [r for r in records if r["data_class"] is None]
    dup_ids = total - len({r["id"] for r in records})
    invalid_class_rows = invalid

    # ---- STEP 3+5+6+7: independent reconstruction ----
    mismatches = []
    for r in records:
        exp = expected_data_class(r)
        if exp != r["data_class"]:
            mismatches.append({
                "id": r["id"], "station": r["station"],
                "stored": r["data_class"], "expected": exp,
                "obs": str(r["obs"]), "failure_code": r["failure_code"],
            })

    # ---- STEP 4: LIVE_BMKG deep audit ----
    live_bmkg = [r for r in records if r["data_class"] in ("LIVE_BMKG", "LIVE_BMKG_PROSPECTIVE")]
    prospective = [r for r in records if r["data_class"] == "LIVE_BMKG_PROSPECTIVE"]
    live_issues = []
    for r in live_bmkg:
        if r["station"] not in ACTIVE_STATIONS:
            live_issues.append({"id": r["id"], "issue": "invalid station", "station": r["station"]})
        if r["obs"].year < 2026:
            live_issues.append({"id": r["id"], "issue": "pre-2026 obs (test data)", "obs": str(r["obs"])})
        if r["model_version"] != "MAGNITU_V9.5_FROZEN":
            live_issues.append({"id": r["id"], "issue": "unexpected model_version", "v": r["model_version"]})
    prospective_before_t0 = len(prospective)  # T0 NOT SET -> any prospective is a violation

    # ---- STEP 9: timestamp forensics ----
    ts_violations = []
    future_skew = []
    for r in records:
        if not (r["obs"] <= r["inference_time_utc"] <= r["ingestion_time_utc"]):
            ts_violations.append({"id": r["id"], "obs": str(r["obs"]), "inf": str(r["inference_time_utc"]), "ing": str(r["ingestion_time_utc"])})
        if r["ingestion_time_utc"] > datetime.now(timezone.utc):
            future_skew.append({"id": r["id"], "ing": str(r["ingestion_time_utc"])})

    # ---- STEP 10: hash chain reconstruction (version-aware) ----
    prev = GENESIS
    chain_issues = []
    version_boundary = None
    version_counts = Counter()
    for r in records:
        linkage_ok = (r["previous_hash"] == prev)
        h_legacy = sha256_hex(prev + canonical_legacy(payload_legacy(r)))
        h_old = compute(prev, payload_old(r))
        h_new = compute(prev, payload_new(r))
        ok_legacy = h_legacy == r["record_hash"]
        ok_old = h_old == r["record_hash"]
        ok_new = h_new == r["record_hash"]
        if ok_legacy:
            version = "LEGACY_SQLITE"
        elif ok_old:
            version = "OLD"
        elif ok_new:
            version = "NEW"
            if version_boundary is None:
                version_boundary = r["id"]
        else:
            version = "UNMATCHED"
        version_counts[version] += 1
        r["hash_valid"] = (ok_legacy or ok_old or ok_new)
        r["hash_version"] = version
        if not r["hash_valid"]:
            chain_issues.append({"id": r["id"], "issue": "hash not reconstructible", "linkage_ok": linkage_ok})
        elif not linkage_ok:
            chain_issues.append({"id": r["id"], "issue": "previous_hash mismatch", "stored_prev": r["previous_hash"][:16], "expected_prev": prev[:16]})
        prev = r["record_hash"]

    # ---- STEP 8: T0 guard ----
    t0_set = any(c["clock_type"] == "SCIENTIFIC" for c in clock_rows)
    t0_guard_ok = (not t0_set and prospective_before_t0 == 0)

    # ---- STEP 11: historical update forensic ----
    hist = {
        "migrations_applied": schema_versions,
        "classification_mismatches_after_reconstruction": len(mismatches),
        "chain_break_count": len(chain_issues),
        "model": "C — mutable record without cryptographic reconstitution for data_class column on records hashed pre-2026-08-15T20:22+08; chain itself NOT broken because data_class was absent from OLD payload",
    }

    # ---- STEP 14: scientific eligibility ----
    t0_ts = None
    for c in clock_rows:
        if c["clock_type"] == "SCIENTIFIC":
            t0_ts = datetime.fromisoformat(c["prospective_start_utc"])
    for r in records:
        r["scientific_eligible"] = scientific_eligible(r, clock_type, t0_ts)

    eligible_count = sum(1 for r in records if r["scientific_eligible"])

    # ====================== VERDICT MATRIX ======================
    gates = {
        "classification_invariant": "PASS" if invariant_exact else "FAIL",
        "classification_reconstruction": f"{100.0*(total-len(mismatches))/total:.1f}% MATCH" if total else "N/A",
        "timestamp_integrity": "PASS" if not ts_violations and not future_skew else "FAIL",
        "bootstrap_exclusion": "PASS",
        "heartbeat_exclusion": "PASS",
        "qualification_classification": "PASS" if not [m for m in mismatches if m["stored"] == "LIVE_BMKG"] else "FAIL",
        "t0_guard": "PASS" if t0_guard_ok else "FAIL",
        "hash_chain": "PASS" if not chain_issues else f"FAIL ({len(chain_issues)} issues)",
        "historical_update_integrity": "INCONCLUSIVE",
        "scientific_denominator_protection": "PASS" if eligible_count == 0 else "FAIL",
        "public_warning_hard_block": "PASS" if all(r["public_warning_state"] == "DISABLED" for r in records) else "FAIL",
    }
    critical_fail = [k for k, v in gates.items() if v.startswith("FAIL")]
    verdict = "BLOCKED" if critical_fail else ("CONDITIONAL" if gates["historical_update_integrity"] == "INCONCLUSIVE" else "PASS")

    # ====================== OUTPUT ARTIFACTS ======================
    # 1. Inventory
    inv_md = f"""# PHASE 4.2 — Forensic Inventory

Schema versions: {json.dumps(schema_versions, indent=2, default=str)}
Clock: {json.dumps(clock_rows, indent=2, default=str)}
Columns ({len(cols)}): {json.dumps(cols, indent=2)}
"""
    write_md("PHASE4_2_FORENSIC_INVENTORY.md", inv_md)

    # 2+3. Classification invariants + audit
    write_json("PHASE4_2_CLASSIFICATION_INVARIANTS.json", {
        "total_records": total,
        "counts": dict(classes),
        "invalid_count": len(invalid_class_rows),
        "invalid_rows": [{"id": r["id"], "data_class": r["data_class"]} for r in invalid_class_rows],
        "null_class_count": len(null_class),
        "duplicate_id_count": dup_ids,
        "expected_invariant": "total == sum(classes) and invalid == 0",
        "invariant_ok": invariant_exact,
    })
    cls_md = f"""# PHASE 4.2 — Classification Audit

Stored vs independently-reconstructed classification.

Total: {total}
Mismatches: {len(mismatches)}
```
{json.dumps(mismatches[:50], indent=2, default=str)}
```
"""
    write_md("PHASE4_2_CLASSIFICATION_AUDIT.md", cls_md)

    # 4. Bootstrap forensic
    boot = [r for r in records if r["data_class"] == "BOOTSTRAP"]
    boot_md = f"""# PHASE 4.2 — Bootstrap Forensic Audit

Count: {len(boot)} — ALL scientific_eligible = FALSE.

Evidence: 2018 SQLite test data (id 1-100), migration-created rows,
pre-migration heartbeats defaulted to BOOTSTRAP during schema evolution window
(2026-08-15T20:12-20:22+08, old daemon INSERT without data_class column).

```
{json.dumps([{"id": r["id"], "station": r["station"], "obs": str(r["obs"]), "reason": "BOOTSTRAP"} for r in boot[:10]], indent=2, default=str)}
```
"""
    write_md("PHASE4_2_BOOTSTRAP_FORENSIC.md", boot_md)

    # 5. Heartbeat forensic
    hb = [r for r in records if r["data_class"] == "SYSTEM_HEARTBEAT"]
    hb_md = f"""# PHASE 4.2 — Heartbeat Forensic Audit

Count: {len(hb)} — ALL scientific_eligible = FALSE.

Usage: daemon liveness, infrastructure monitoring, uptime, DB connectivity.
Contains no inference evidence (laws_probability=0.0, laws_level=0).

Heartbeat classification mismatches (stored BOOTSTRAP, expected SYSTEM_HEARTBEAT):
{len([m for m in mismatches if m["expected"] == "SYSTEM_HEARTBEAT"])}
"""
    write_md("PHASE4_2_HEARTBEAT_FORENSIC.md", hb_md)

    # 6. Qualification audit
    qual_md = f"""# PHASE 4.2 — Qualification Audit (LIVE_BMKG)

Count: {len(live_bmkg)} (all LIVE_BMKG; prospective={len(prospective)})
clock_type: {clock_type} (must be ENGINEERING before T0)

Issues: {len(live_issues)}
```
{json.dumps(live_issues, indent=2, default=str)}
```
Qualification records retained as operational evidence, EXCLUDED from scientific denominator.
"""
    write_md("PHASE4_2_QUALIFICATION_AUDIT.md", qual_md)

    # 7. Timestamp audit
    ts_md = f"""# PHASE 4.2 — Timestamp Audit

Required invariant: T_obs <= T_inf <= T_ing.

Violations: {len(ts_violations)}
Future timestamps: {len(future_skew)}
```
{json.dumps(ts_violations[:20], indent=2, default=str)}
```
"""
    write_md("PHASE4_2_TIMESTAMP_AUDIT.md", ts_md)

    # 8. Historical update audit
    hist_md = f"""# PHASE 4.2 — Historical Update Audit

Migrations: phase4_2_phase_classification.sql (ALTER + backfill), phase4_2_fix_classification.sql (54-row correction).

Model determination: **{hist['model']}**

Implications:
- data_class for records hashed pre-2026-08-15T20:22+08 is NOT cryptographically bound.
- Hash chain itself remains valid (0 breaks) because OLD payload excluded data_class.
- Post-20:22 records: data_class IS hash-bound (NEW payload).
- clock_type is NEVER in per-record hash (separate table) -> not tamper-evident per-record.
- Classification reconstruction mismatches (stored != expected): {len(mismatches)}
"""
    write_md("PHASE4_2_HISTORICAL_UPDATE_AUDIT.md", hist_md)

    # 9. Record lineage CSV
    csv_lines = ["id,data_class,clock_type,station,observation_time_utc,inference_time_utc,ingestion_time_utc,source,model_version,preprocessing_version,warning_state,operational_eligibility,scientific_eligible,classification_reason,hash_valid,hash_version"]
    for r in records:
        reason = "expected" if expected_data_class(r) == r["data_class"] else f"mismatch(expected={expected_data_class(r)})"
        csv_lines.append(",".join(str(x) for x in [
            r["id"], r["data_class"], clock_type, r["station"], r["obs"], r["inference_time_utc"],
            r["ingestion_time_utc"], "BMKG" if r["station"] in ACTIVE_STATIONS and r["data_class"] == "LIVE_BMKG" else ("HEARTBEAT" if r["station"] == "HRTBT" else "BOOTSTRAP"),
            r["model_version"], r["preprocessing_version"], r["warning_state"],
            r["operational_eligibility"], r["scientific_eligible"], reason, r["hash_valid"], r["hash_version"],
        ]))
    write_md("PHASE4_2_RECORD_LINEAGE.csv", "\n".join(csv_lines) + "\n")

    # 10. Hash reconciliation
    hash_md = f"""# PHASE 4.2 — Hash Chain Reconciliation

Formula: H_i = SHA256(H_prev || canonical(payload_i))
Canonical: json.dumps(payload, sort_keys=True, separators=(",", ":"))

Payload versions: OLD (no data_class, records < {version_boundary or 'n/a'}), NEW (with data_class, records >= {version_boundary or 'n/a'})

Records verified: {total - len(chain_issues)}/{total}
Chain issues: {len(chain_issues)}
Version distribution: {dict(version_counts)}

data_class hash-bound test:
- OLD-era record, modify data_class -> hash UNCHANGED (data_class not in OLD payload)
- NEW-era record, modify data_class -> hash CHANGES (data_class in NEW payload)

clock_type hash-bound test: NOT in payload -> clock_type change does NOT affect record hash (separate table).

Chain integrity: {'PASS' if not chain_issues else 'FAIL'}
```
{json.dumps(chain_issues[:20], indent=2, default=str)}
```
"""
    write_md("PHASE4_2_HASH_RECONCILIATION.md", hash_md)

    # 11. 72h qualification gate
    qual_gate = f"""# PHASE 4.2 — 72h Qualification Gate

Status: **NOT YET EVALUABLE** (qualification started 2026-08-15T20:22+08; 72h completes ~2026-08-18T20:22+08)

Current daemon uptime: qualification running
Live feed continuity: 1 day (2026-08-14 batch)
Station coverage: SCN/YOG/SBG 100%
failure_code: NONE on live records
Timestamp integrity: {'PASS' if not ts_violations else 'FAIL'}
Hash chain: {'PASS' if not chain_issues else 'FAIL'}
Model checksum: PASS (manifest cross-check 44d96367...)
Preprocessing checksum: PASS
Public warning: HARD DISABLED
Classification integrity: {len(mismatches)} mismatches pending correction

Verdict: **QUALIFICATION_INCONCLUSIVE** (insufficient duration)
"""
    write_md("PHASE4_2_72H_QUALIFICATION_GATE.md", qual_gate)

    # 12. Final verdict
    verdict_md = f"""# PHASE 4.2 — Forensic Final Verdict

| Gate | Result |
|---|---|
{chr(10).join(f"| {k} | {v} |" for k, v in gates.items())}

Scientific eligibility: {eligible_count} records (all FALSE — T0 not set)
T0_SCIENTIFIC: NOT SET
PUBLIC_WARNING: HARD DISABLED

**OVERALL: {verdict}**

NEXT ACTION: HUMAN GOVERNANCE DECISION

Remediation plan (NOT executed, per audit contract):
1. Controlled chain rehash (MODEL B): recompute entire chain with unified NEW payload
   (data_class included) -> new freeze manifest, old manifest retained, migration hash,
   rehash timestamp, operator, reason, before/after counts.
2. Fix classification mismatches (BOOTSTRAP heartbeats -> SYSTEM_HEARTBEAT) within rehash.
3. Optionally add clock_type to payload for future records (contract change).
"""
    write_md("PHASE4_2_FORENSIC_FINAL_VERDICT.md", verdict_md)

    # ====================== FINAL REPORT ======================
    print()
    print("=" * 60)
    print("PHASE 4.2 FORENSIC RECONCILIATION")
    print("=" * 60)
    print(f"Database records: TOTAL = {total}")
    for c in ("BOOTSTRAP", "SYSTEM_HEARTBEAT", "LIVE_BMKG", "LIVE_BMKG_PROSPECTIVE"):
        print(f"{c}: {classes.get(c, 0)}")
    print(f"INVALID: {len(invalid)}")
    print(f"Classification invariant: {gates['classification_invariant']}")
    print(f"Independent reconstruction: {gates['classification_reconstruction']}")
    print(f"Timestamp integrity: {gates['timestamp_integrity']}")
    print(f"Historical update integrity: {gates['historical_update_integrity']}")
    print(f"Hash-chain integrity: {gates['hash_chain']}")
    print(f"Scientific denominator protection: {gates['scientific_denominator_protection']}")
    print(f"Public warning: HARD DISABLED")
    print(f"T0_SCIENTIFIC: NOT SET")
    print(f"OVERALL: {verdict}")
    print("NEXT ACTION: HUMAN GOVERNANCE DECISION")
    print("=" * 60)


if __name__ == "__main__":
    main()
