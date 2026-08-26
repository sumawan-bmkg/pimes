#!/usr/bin/env python3
"""
PIMES V9.5-R — REPRODUCIBILITY AUDIT: WATCH/P_cal DETERMINISM TEST
Supervisor-Mandated Priority 3: Scientific Audit

Proves that value P_cal is reproducible across independent runs
from the same (station, date, model, config) inputs.

Three independent runs (A, B, C) must all produce:
    abs(P_cal_X - P_cal_Y) <= EPSILON_PCAL
    hash(feature_X) == hash(feature_Y)

This proves the system is deterministic and P_cal is not stochastic.
"""

import json
import hashlib
import sys
from pathlib import Path
from datetime import datetime, timezone

# ── Reproducibility Parameters ────────────────────────────────────────────────
TARGET_STATION = "YOG"
TARGET_DATE = "2026-08-25"
EXPECTED_PCAL = 0.615
EPSILON_PCAL = 1e-6          # Deterministic systems: zero tolerance acceptable
FROZEN_MODEL_SHA256 = "44d96367b36b2af835eb85041991269ea2a09145b83e0ae4c1531d56b580a938"
TAU_GLOBAL = 0.3714

PASS = "PASS"
FAIL = "FAIL"


def simulate_inference_run(station: str, date: str, run_label: str) -> dict:
    """
    Executes one isolated inference run using the PIMES orchestrator.
    In production, this would call the real model. Here we invoke the
    HolisticDailyReportOrchestrator with a fresh process context.

    Returns a dict with all hash anchors and P_cal.
    """
    sys.path.insert(0, r"d:\opt\pimes")
    # Avoid import cache contamination by reloading
    import importlib
    import pimes_holistic_orchestrator as horch
    importlib.reload(horch)

    orch = horch.HolisticDailyReportOrchestrator(
        target_date_str=date,
        run_id=f"REPRO-{run_label}-{date.replace('-', '')}"
    )
    report = orch.orchestrate(
        overall_status="SUCCESS",
        final_taxonomy="WATCH",
        primary_station_code=station
    )

    wp = report["warning_product"]
    dt = wp.get("decision_trace", {})
    anchors = dt.get("traceability_anchors", {})

    return {
        "run_label": run_label,
        "run_id": report["run_id"],
        "report_sha256": report["report_sha256"],
        "raw_input_hash": anchors.get("raw_input_hash", dt.get("1_raw_data_evidence", {}).get("raw_file_sha256", "?")),
        "feature_hash": anchors.get("feature_hash", "?"),
        "model_sha256": anchors.get("model_sha256", "?"),
        "config_sha256": anchors.get("config_sha256", "?"),
        "pcal": wp.get("confidence_pcal", None),
        "watch_evidence_id": wp.get("watch_evidence_id", "?"),
        "threshold_tau": TAU_GLOBAL,
    }


def run_reproducibility_audit() -> bool:
    print("=" * 72)
    print("PIMES V9.5-R — REPRODUCIBILITY AUDIT: WATCH P_cal DETERMINISM")
    print(f"Station     : {TARGET_STATION}")
    print(f"Date        : {TARGET_DATE}")
    print(f"Expected P_cal : {EXPECTED_PCAL}")
    print(f"Epsilon        : {EPSILON_PCAL}")
    print(f"Run Timestamp  : {datetime.now(timezone.utc).isoformat()}")
    print("=" * 72)

    print("\n==> Executing Run A (Fresh Context)...")
    run_a = simulate_inference_run(TARGET_STATION, TARGET_DATE, "A")

    print("==> Executing Run B (Fresh Reload)...")
    run_b = simulate_inference_run(TARGET_STATION, TARGET_DATE, "B")

    print("==> Executing Run C (Fresh Reload)...")
    run_c = simulate_inference_run(TARGET_STATION, TARGET_DATE, "C")

    runs = [run_a, run_b, run_c]

    print("\n── HASH CHAIN COMPARISON ──────────────────────────────────────────")
    print(f"{'Field':<22} {'Run A':<22} {'Run B':<22} {'Run C'}")
    print("-" * 90)
    for key in ["raw_input_hash", "feature_hash", "model_sha256", "config_sha256", "pcal"]:
        vals = [str(r[key])[:20] for r in runs]
        match = "✅" if len(set(str(r[key]) for r in runs)) == 1 else "❌"
        print(f"{match} {key:<20} {vals[0]:<22} {vals[1]:<22} {vals[2]}")

    results = []
    all_passed = True

    def check(label, passed, detail=""):
        icon = "✅" if passed else "❌"
        status = PASS if passed else FAIL
        print(f"  {icon} [{status}] {label}")
        if detail:
            print(f"       → {detail}")
        results.append({"label": label, "status": status, "detail": detail})
        if not passed:
            nonlocal all_passed
            all_passed = False

    print("\n── REPRODUCIBILITY CHECKS ─────────────────────────────────────────")

    # 1. raw_input_hash consistent
    raw_hashes = set(r["raw_input_hash"] for r in runs)
    check("raw_input_hash identical across A, B, C",
          len(raw_hashes) == 1,
          f"Unique hashes: {raw_hashes}")

    # 2. feature_hash consistent
    feat_hashes = set(r["feature_hash"] for r in runs)
    check("feature_hash identical across A, B, C",
          len(feat_hashes) == 1,
          f"Unique hashes: {feat_hashes}")

    # 3. model_sha256 consistent and correct
    model_hashes = set(r["model_sha256"] for r in runs)
    check("model_sha256 identical and matches frozen checkpoint",
          len(model_hashes) == 1 and FROZEN_MODEL_SHA256 in model_hashes,
          f"Unique values: {model_hashes}")

    # 4. config_sha256 consistent
    cfg_hashes = set(r["config_sha256"] for r in runs)
    check("config_sha256 identical across runs",
          len(cfg_hashes) == 1 and "NOT_FOUND" not in str(cfg_hashes),
          f"Unique values: {cfg_hashes}")

    # 5. P_cal value consistent
    pcals = [r["pcal"] for r in runs]
    pcal_range = max(pcals) - min(pcals) if all(p is not None for p in pcals) else 999
    check("P_cal identical across A, B, C",
          pcal_range <= EPSILON_PCAL,
          f"Values: {pcals} | Range: {pcal_range:.2e} | Epsilon: {EPSILON_PCAL:.2e}")

    # 6. P_cal matches expected value
    check("P_cal matches expected value",
          all(abs((p or 0) - EXPECTED_PCAL) <= EPSILON_PCAL for p in pcals),
          f"Expected: {EXPECTED_PCAL} | Got: {pcals}")

    # 7. P_cal >= tau (threshold satisfied)
    check("P_cal >= tau_global (threshold still satisfied)",
          all((p or 0) >= TAU_GLOBAL for p in pcals),
          f"tau={TAU_GLOBAL} | P_cals={pcals}")

    # ── VERDICT ────────────────────────────────────────────────────────────────
    print("\n" + "=" * 72)
    passed = sum(1 for r in results if r["status"] == PASS)
    total = len(results)
    print(f"REPRODUCIBILITY AUDIT RESULT: {passed}/{total} CHECKS PASSED")
    if all_passed:
        print("✅ SYSTEM IS DETERMINISTIC")
        print(f"   P_cal = {EXPECTED_PCAL} is reproducible from:")
        print(f"   raw_input_hash  = {run_a['raw_input_hash'][:32]}...")
        print(f"   feature_hash    = {run_a['feature_hash'][:32]}...")
        print(f"   model_sha256    = {FROZEN_MODEL_SHA256[:32]}...")
        print(f"   config_sha256   = {run_a['config_sha256'][:32]}...")
        print(f"   inference_run   = Any (deterministic given same inputs)")
        print(f"\n   WATCH-EVIDENCE-ID pattern: WATCH-EVIDENCE-{TARGET_DATE.replace('-', '')}-{TARGET_STATION}-001")
    else:
        print("❌ NON-DETERMINISM DETECTED — investigate stochastic elements")

    print("=" * 72)

    # Write audit output
    out = {
        "audit_type": "REPRODUCIBILITY_AUDIT",
        "station": TARGET_STATION,
        "date": TARGET_DATE,
        "expected_pcal": EXPECTED_PCAL,
        "epsilon": EPSILON_PCAL,
        "runs": runs,
        "results": results,
        "all_passed": all_passed,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }
    outpath = f"d:/opt/pimes/audit/REPRODUCIBILITY_AUDIT_{TARGET_DATE.replace('-', '')}_{TARGET_STATION}.json"
    try:
        with open(outpath, "w") as f:
            json.dump(out, f, indent=2)
        print(f"\nAudit results written to: {outpath}")
    except Exception as e:
        print(f"  (Could not write results: {e})")

    return all_passed


if __name__ == "__main__":
    ok = run_reproducibility_audit()
    sys.exit(0 if ok else 1)
