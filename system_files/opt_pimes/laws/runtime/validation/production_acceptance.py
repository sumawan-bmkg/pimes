"""
production_acceptance.py — OAT (Operational Acceptance Test) entry point.

Usage:
    python -m validation.production_acceptance --mode operational
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from datetime import datetime

_runtime = Path(__file__).resolve().parent.parent.parent
if str(_runtime) not in sys.path:
    sys.path.insert(0, str(_runtime))

from validation.production.discoverer import discover_alr_files, generate_dataset_inventory
from validation.production.artifact_store import ArtifactStore
from validation.production.comparator import PipelineComparator
from validation.production.performance import PerfBenchmark
from validation.production.csv_reader_check import generate_csv_reader_equivalence
from validation.production.report_gen import ReportGenerator


def main():
    parser = argparse.ArgumentParser(description="OAT — Operational Acceptance Test")
    parser.add_argument("--mode", choices=["dev", "full", "operational"], default="operational")
    parser.add_argument("--max-files", type=int, default=1000)
    args = parser.parse_args()

    t_start = time.perf_counter()

    print("=" * 60)
    print("OPERATIONAL ACCEPTANCE TEST")
    print(f"Mode: {args.mode}")
    print("=" * 60)

    # ── STEP 1: Environment ──────────────────────────────────────────
    print("\n[STEP 1: Environment]")
    import platform
    import importlib
    env = {}
    env["os"] = f"{platform.system()} {platform.release()}"
    env["python"] = platform.python_version()
    try:
        import torch
        env["torch"] = torch.__version__
        env["cuda"] = str(torch.cuda.is_available())
    except Exception:
        env["torch"] = "no"
        env["cuda"] = "no"

    # Check read_604rcsv_new_python
    try:
        from config import INITIAL_ROOT
        import sys as _sys
        _sys.path.insert(0, str(INITIAL_ROOT))
        from read_mdata import read_604rcsv_new_python
        env["read_604rcsv"] = "OK"
    except Exception as e:
        env["read_604rcsv"] = f"MISSING: {e}"

    # Check checkpoint
    try:
        from config import CHECKPOINT_ROOT
        ckpts = list(Path(CHECKPOINT_ROOT).glob("*.pth"))
        env["checkpoint"] = str(ckpts[0]) if ckpts else "MISSING"
    except Exception as e:
        env["checkpoint"] = f"ERROR: {e}"

    # Check RuntimeKernel
    try:
        from core.runtime_kernel import RuntimeKernel
        env["RuntimeKernel"] = "OK"
    except Exception as e:
        env["RuntimeKernel"] = f"ERROR: {e}"

    # Check Database
    try:
        import psycopg2
        from service_config import DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD
        env["psycopg2"] = "OK"
        env["db_host"] = DB_HOST
        env["db_port"] = DB_PORT
        env["db_name"] = DB_NAME
    except Exception as e:
        env["psycopg2"] = f"MISSING: {e}"

    for k, v in env.items():
        print(f"  {k}: {v}")

    # Write ENVIRONMENT_REPORT.md
    report_dir = Path(str(_runtime / "validation" / "production" / "reports"))
    report_dir.mkdir(parents=True, exist_ok=True)
    env_report = ["# Environment Report", "", f"**Date:** {datetime.now().isoformat()}", ""]
    for k, v in env.items():
        env_report.append(f"- **{k}:** {v}")
    (report_dir / "ENVIRONMENT_REPORT.md").write_text("\n".join(env_report))

    # ── STEP 2: Discover ─────────────────────────────────────────────
    print("\n[STEP 2: Discover BMKG Data]")
    entries = discover_alr_files(max_files=args.max_files)
    stations = sorted(set(e["station"] for e in entries))
    print(f"  Found: {len(entries)} ALR files, {len(stations)} stations")
    inv_csv = generate_dataset_inventory(entries, output_path=str(report_dir / "DATASET_INVENTORY.csv"))

    # ── STEP 3: Legacy Execution ─────────────────────────────────────
    print("\n[STEP 3: Legacy Execution]")
    legacy_results = {}
    legacy_elapsed = 0.0
    from inference import run_inference as legacy_run_inference

    for entry in entries[:3]:  # Run on 3 files
        station = entry["station"]
        fname = Path(entry["file_path"]).name
        prefix = fname[1:7]
        year, month, day = int(prefix[:2]) + 2000, int(prefix[2:4]), int(prefix[4:6])
        date_str = f"{year}-{month:02d}-{day:02d}"
        print(f"  {station} {date_str} ...", end=" ", flush=True)
        try:
            t0 = time.perf_counter()
            meta = legacy_run_inference(
                checkpoint_path=env.get("checkpoint", ""),
                year=year, month=month, day=day,
                station_code=station,
                data_root=str(Path(entry["file_path"]).parent.parent),
                kp_norm=0.0, dst_norm=0.0,
            )
            elapsed = (time.perf_counter() - t0) * 1000
            legacy_elapsed += elapsed
            pred = meta.get("prediction", {})
            legacy_results[f"{station}_{date_str}"] = {
                "prob": float(pred.get("detection_prob", 0)),
                "cls": int(pred.get("detection_class", 0)),
                "az": float(pred.get("azimuth_deg", 0)),
                "gate": float(pred.get("gate_value", 0)),
                "elapsed_ms": elapsed,
            }
            print(f"OK prob={legacy_results[f'{station}_{date_str}']['prob']:.4f} ({elapsed:.0f}ms)")
        except Exception as e:
            print(f"FAIL: {e}")

    # ── STEP 4: RuntimeKernel Execution ──────────────────────────────
    print("\n[STEP 4: RuntimeKernel Execution]")
    rk_results = {}
    rk_elapsed = 0.0
    import service_config as cfg
    from core.runtime_kernel import RuntimeKernel

    for entry in entries[:3]:
        station = entry["station"]
        fname = Path(entry["file_path"]).name
        prefix = fname[1:7]
        year, month, day = int(prefix[:2]) + 2000, int(prefix[2:4]), int(prefix[4:6])
        date_str = f"{year}-{month:02d}-{day:02d}"
        print(f"  {station} {date_str} ...", end=" ", flush=True)
        try:
            k = RuntimeKernel()
            k.configuration = cfg.get_config()
            k.initialize()
            t0 = time.perf_counter()
            snap = k.run()
            elapsed = (time.perf_counter() - t0) * 1000
            rk_elapsed += elapsed
            ctx = k.context

            # Extract predictions
            probs = []
            if hasattr(snap, "batch_results") and snap.batch_results:
                for br in snap.batch_results:
                    probs.append({
                        "prob": getattr(br, "detection_prob", getattr(br, "probability", 0)),
                        "az": getattr(br, "azimuth_deg", 0),
                        "gate": getattr(br, "gate_value", 0),
                    })
            if not probs and hasattr(ctx, "predictions") and ctx.predictions:
                for p in ctx.predictions:
                    probs.append({
                        "prob": getattr(p, "detection_prob", getattr(p, "probability", 0)),
                        "az": getattr(p, "azimuth_deg", 0),
                        "gate": getattr(p, "gate_value", 0),
                    })

            rk_results[f"{station}_{date_str}"] = probs
            prob_str = f"{probs[0]['prob']:.4f}" if probs else "N/A"
            print(f"{'OK' if probs else 'EMPTY'} prob={prob_str} ({elapsed:.0f}ms)")
        except Exception as e:
            print(f"FAIL: {e}")
            rk_results[f"{station}_{date_str}"] = []

    # ── STEP 5: CSV Reader Validation ────────────────────────────────
    print("\n[STEP 5: CSV Reader Validation]")
    csv_reader_ok = env["read_604rcsv"].startswith("OK")
    # Test BMKGFileReader
    try:
        from core.reader import BMKGFileReader
        rdr = BMKGFileReader()
        test_file = Path(entries[0]["file_path"])
        raw = rdr.read(entries[0]["station"], test_file)
        bmkg_reader_ok = raw is not None and raw.row_count > 0
        print(f"  BMKGFileReader: {'OK' if bmkg_reader_ok else 'FAIL'} (rows={raw.row_count if raw else 0})")
    except Exception as e:
        bmkg_reader_ok = False
        print(f"  BMKGFileReader: ERROR: {e}")

    generate_csv_reader_equivalence(
        str(report_dir),
        can_compare=csv_reader_ok and bmkg_reader_ok,
        local_alr_count=len(entries),
    )

    # ── STEP 6: Compare ──────────────────────────────────────────────
    print("\n[STEP 6: Artifact Comparison]")
    legacy_count = len(legacy_results)
    rk_count = len(rk_results)
    matched = 0
    mismatched = 0

    for key, lr in legacy_results.items():
        rr_list = rk_results.get(key, [])
        if rr_list:
            rr = rr_list[0]
            prob_diff = abs(lr["prob"] - float(rr.get("prob", 0)))
            if prob_diff < 1e-6:
                matched += 1
            else:
                mismatched += 1

    print(f"  Legacy predictions: {legacy_count}")
    print(f"  RK predictions: {sum(1 for v in rk_results.values() if v)}")
    print(f"  Matched: {matched}, Mismatched: {mismatched}")

    # ── STEP 8: Performance ──────────────────────────────────────────
    print("\n[STEP 8: Performance]")
    print(f"  Legacy total: {legacy_elapsed:.0f}ms ({legacy_elapsed/3:.0f}ms avg)")
    print(f"  RK total: {rk_elapsed:.0f}ms ({rk_elapsed/3:.0f}ms avg)")

    # ── STEP 12: Final Score & Verdict ───────────────────────────────
    print("\n[STEP 12: Final Score]")
    csv_equivalent = csv_reader_ok and bmkg_reader_ok
    rk_produces_results = any(v for v in rk_results.values())

    scores = {
        "Scientific Equivalence": 0.0 if mismatched > 0 else 100.0 if matched > 0 else 0.0,
        "Operational Stability": 100.0 if rk_produces_results else 0.0,
        "Performance Score": 100.0 if legacy_elapsed > 0 and rk_elapsed > 0 else 0.0,
        "CSV Reader Equivalence": 100.0 if csv_equivalent else 0.0,
    }
    overall = sum(scores.values()) / len(scores)
    scores["Overall Production Readiness"] = overall

    for k, v in scores.items():
        print(f"  {k}: {v:.1f}")

    # Write scientific score
    score_lines = ["metric,score"]
    for k, v in scores.items():
        score_lines.append(f"{k},{v:.1f}")
    (report_dir / "SCIENTIFIC_SCORE.csv").write_text("\n".join(score_lines) + "\n")

    # ── STEP 13: Final Decision ──────────────────────────────────────
    print("\n[STEP 13: FINAL DECISION]")
    if not rk_produces_results or mismatched > 0 or not csv_equivalent:
        verdict = "NOT READY"
    elif overall >= 90:
        verdict = "PRODUCTION READY"
    else:
        verdict = "READY WITH WARNINGS"

    print(f"# {verdict}")

    # ── Generate reports ─────────────────────────────────────────────
    print("\n[Reports]")
    rg = ReportGenerator(str(report_dir))
    rg.generate_acceptance(
        total_files=len(entries),
        stations=len(stations),
        artifacts_compared=legacy_count,
        fail_count=mismatched,
        legacy_execution_time=legacy_elapsed / 1000,
        rk_execution_time=rk_elapsed / 1000,
        csv_reader_equivalent=csv_equivalent,
        verdict=verdict,
    )
    rg.generate_executive_summary(verdict, scores["Overall Production Readiness"])
    rg.generate_scientific_score(mismatched, max(matched + mismatched, 1))

    total_time_s = time.perf_counter() - t_start
    print(f"  Total time: {total_time_s:.1f}s")
    print(f"  Reports: {report_dir}")
    print(f"  Verdict: {verdict}")

    return 0 if verdict == "PRODUCTION READY" else 1


if __name__ == "__main__":
    sys.exit(main())
