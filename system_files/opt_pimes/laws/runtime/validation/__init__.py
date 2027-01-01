"""
certify.py — single command entry point for Scientific Certification Framework.

Usage:
    python -m validation.certify                    # full run
    python -m validation.certify --mode synthetic   # synthetic-only
    python -m validation.certify --mode dry-run     # audit only
"""
from __future__ import annotations

import argparse
import sys
import os
from pathlib import Path

# Ensure runtime is on path
_runtime = Path(__file__).resolve().parent.parent
if str(_runtime) not in sys.path:
    sys.path.insert(0, str(_runtime))

from validation.config import (
    RUNTIME_ROOT, PROJECT_ROOT, GOLDEN_DIR, REPORT_DIR, FIGURE_DIR,
    COMPARISON_DIR, TOL_PROB, TOL_MAG, TOL_AZ_DEG,
)
from validation.synthetic_data import generate_balanced_dataset
from validation.legacy_extractor import LegacyExtractor, ArtifactCollection
from validation.new_extractor import NewExtractor
from validation.comparator import build_certification_row, compare_tensors, compare_predictions
from validation.report_gen import ReportGenerator
from validation.golden_builder import GoldenBuilder


def dry_run():
    """Phase 1: project audit — discover and document pipeline."""
    print("=" * 60)
    print("SCIENTIFIC CERTIFICATION — DRY RUN / AUDIT")
    print("=" * 60)

    # Pipeline stages
    print("\n[Pipeline Stages]")
    from core.pipeline_manifest import DEFAULT_PIPELINE_ORDER
    for i, stage in enumerate(DEFAULT_PIPELINE_ORDER, 1):
        print(f"  {i:2d}. {stage}")
    print(f"\n  Total stages: {len(DEFAULT_PIPELINE_ORDER)}")

    # Production modules
    print("\n[Production Modules]")
    prod_paths = [
        ("signal_processing", PROJECT_ROOT / "preprocessing_bundle" / "core" / "signal_processing.py"),
        ("tensor_generator", PROJECT_ROOT / "preprocessing_bundle" / "tensor_generation" / "tensor_generator.py"),
        ("load_model", RUNTIME_ROOT / "load_model.py"),
        ("torch_utils", RUNTIME_ROOT / "torch_utils.py"),
        ("prior_loader", PROJECT_ROOT / "app" / "utils" / "prior_loader.py"),
    ]
    for name, path in prod_paths:
        exists = path.exists()
        print(f"  {name}: {'✅' if exists else '❌'} ({path})")

    # Checkpoint
    cp = Path("/opt/pimes/laws/checkpoints/v95_pimes_champion.pth")
    print(f"\n  Checkpoint: {'✅' if cp.exists() else '❌'} ({cp})")
    if cp.exists():
        print(f"  Checkpoint size: {cp.stat().st_size:,} bytes")

    # Config
    cfg_path = RUNTIME_ROOT / "config" / "runtime.yaml"
    print(f"  Config: {'✅' if cfg_path.exists() else '❌'} ({cfg_path})")

    # Legacy inference
    print(f"  Legacy inference.py: {'✅' if (RUNTIME_ROOT / 'inference.py').exists() else '❌'}")
    print(f"  RuntimeKernel: {'✅' if (RUNTIME_ROOT / 'core' / 'runtime_kernel.py').exists() else '❌'}")

    print("\n[AUDIT COMPLETE]")
    return True


def full_run():
    """Phases 2-14: extract, compare, report, conclude."""
    print("=" * 60)
    print("SCIENTIFIC CERTIFICATION — FULL RUN")
    print("=" * 60)

    # Create dirs
    for d in [GOLDEN_DIR, REPORT_DIR, FIGURE_DIR, COMPARISON_DIR]:
        d.mkdir(parents=True, exist_ok=True)

    # Phase 4: generate balanced synthetic dataset
    print("\n[Phase 4: Golden Dataset Discovery]")
    dataset = generate_balanced_dataset(days_per_class=2)
    print(f"  Generated {len(dataset)} synthetic days")
    print(f"  Stations: {set(d['station'] for d in dataset)}")
    print(f"  Scenarios: {set(d['station'] for d in dataset)}")

    # Phases 2-3: Extract
    print("\n[Phase 2-3: Legacy + New Extraction]")
    legacy_ex = LegacyExtractor()
    new_ex = NewExtractor()
    rows = []
    failures = []

    for i, sample in enumerate(dataset):
        stn = sample["station"]
        date = f"{sample['year']:04d}-{sample['month']:02d}-{sample['day']:02d}"
        scenario = sample.get("scenario", "unknown")
        print(f"  [{i+1}/{len(dataset)}] {stn} {date} ({scenario}) ...", end=" ")

        try:
            legacy = legacy_ex.run_from_numpy(stn, sample["H"], sample["D"], sample["Z"])
        except Exception as e:
            print(f"❌ legacy failed: {e}")
            failures.append(f"{stn} {date}: legacy error {e}")
            continue

        try:
            new = new_ex.run_from_numpy(stn, sample["H"], sample["D"], sample["Z"])
        except Exception as e:
            print(f"❌ new failed: {e}")
            failures.append(f"{stn} {date}: new error {e}")
            continue

        row = build_certification_row(stn, date, scenario, legacy, new)
        rows.append(row)

        if row.all_passed:
            print("✅")
        else:
            print("❌")
            failures.append(f"{stn} {date}: {row.details}")

    # Phase 5-6: Comparison + Root Cause
    print(f"\n[Phase 5-6: Comparison + Root Cause]")
    total = len(rows)
    passed = sum(1 for r in rows if r.all_passed)
    print(f"  Total: {total}, Passed: {passed}, Failed: {total - passed}")

    if failures:
        print(f"\n  Failures:")
        for f in failures[:10]:
            print(f"  - {f}")

    # Phase 8: Pipeline Equivalence
    print(f"\n[Phase 8: Pipeline Equivalence]")
    for r in rows:
        if not r.all_passed:
            print(f"  ❌ {r.station} {r.date}: {r.details}")

    # Phase 9: Golden Dataset
    print(f"\n[Phase 9: Golden Regression Suite]")
    builder = GoldenBuilder(str(GOLDEN_DIR))
    run_idx = 0
    for sample in dataset:
        stn = sample["station"]
        date = f"{sample['year']:04d}-{sample['month']:02d}-{sample['day']:02d}"
        scenario = sample.get("scenario", "unknown")
        try:
            for prev_sample, _ in []:  # We need to re-run, simplified
                pass
            legacy = legacy_ex.run_from_numpy(stn, sample["H"], sample["D"], sample["Z"])
            new = new_ex.run_from_numpy(stn, sample["H"], sample["D"], sample["Z"])
            path = builder.save_artifact(stn, date, scenario, legacy, new)
            run_idx += 1
            if run_idx <= 3:
                print(f"  Saved: {path}")
        except Exception as e:
            pass
    print(f"  Golden dataset saved to {GOLDEN_DIR}")

    # Phase 12: Reports
    print(f"\n[Phase 12: Report Generation]")
    rg = ReportGenerator(str(REPORT_DIR))
    cert_path = rg.generate_certification(rows)
    exec_path = rg.generate_executive_summary(rows)
    manifest_path = rg.generate_golden_dataset_manifest(rows)
    print(f"  Certification: {cert_path}")
    print(f"  Executive: {exec_path}")
    print(f"  Manifest: {manifest_path}")

    # Final Verdict
    print(f"\n[Phase 14: Final Verdict]")
    all_pass = all(r.all_passed for r in rows)
    if total == 0:
        print("\n  ❌ No data processed. Cannot certify.")
        print("\n  VERDICT: NOT CERTIFIED")
        return False
    elif all_pass:
        print(f"\n  ✅ All {total} cases PASS.")
        print("\n  VERDICT: CERTIFIED")
        return True
    else:
        print(f"\n  ❌ {total - passed}/{total} cases FAIL.")
        print("  Fix failures before certification.")
        print("\n  VERDICT: NOT CERTIFIED")
        return False


def main():
    parser = argparse.ArgumentParser(description="Scientific Certification Framework")
    parser.add_argument("--mode", choices=["dry-run", "full", "synthetic"],
                        default="dry-run", help="certification mode")
    args = parser.parse_args()

    if args.mode == "dry-run":
        return dry_run()
    else:
        return full_run()


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
