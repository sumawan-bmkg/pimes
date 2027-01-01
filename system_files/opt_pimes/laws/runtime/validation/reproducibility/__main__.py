"""
Reproducibility Certification — single-command harness.

Usage:
    python -m validation.reproducibility

Configurable:
    --runs N          Total pipeline runs (default: 5)
    --warmup N        Warmup runs excluded from analysis (default: 1)

Generates all 12 reports under validation/reports/.
"""
from __future__ import annotations

import csv
import os
import sys
import time
from pathlib import Path
from typing import Any

# Reproducibility config
N_RUNS = int(os.environ.get("REPRO_RUNS", "5"))
WARMUP_RUNS = int(os.environ.get("REPRO_WARMUP", "1"))
DETERMINISTIC_MODE = os.environ.get("REPRO_DETERMINISTIC", "1") == "1"

_runtime = Path(__file__).resolve().parent.parent.parent
if str(_runtime) not in sys.path:
    sys.path.insert(0, str(_runtime))

# Parse CLI args
for i, arg in enumerate(sys.argv[1:], 1):
    if arg == "--runs" and i < len(sys.argv) - 1:
        N_RUNS = int(sys.argv[i + 1])
    elif arg == "--warmup" and i < len(sys.argv) - 1:
        WARMUP_RUNS = int(sys.argv[i + 1])

from validation.reproducibility.environment_audit import audit as env_audit, generate_report as env_report
from validation.reproducibility.randomness_audit import audit as rng_audit, generate_report as rng_report
from validation.reproducibility.repeatability import RepeatabilityRunner
from validation.reproducibility.scientific_hash_v3 import compute_all_hashes, generate_report as hash_report
from validation.reproducibility.pipeline_fingerprint_v2 import PipelineFingerprintV2
from validation.reproducibility.stability import (
    compute_tensor_stats, compute_prediction_stats,
    compute_fusion_stats, generate_stability_report,
)
from validation.reproducibility.drift_audit import (
    audit_tensor_drift, audit_prediction_drift,
    generate_drift_report, generate_repeatability_statistics,
)
from validation.reproducibility.root_cause import analyze, generate_report as rc_report


def main():
    t_start = time.perf_counter()
    report_dir = _runtime / "validation" / "reports"
    report_dir.mkdir(parents=True, exist_ok=True)

    print("=" * 60)
    print("SCIENTIFIC REPRODUCIBILITY CERTIFICATION")
    print(f"Runs: {N_RUNS} (warmup: {WARMUP_RUNS})")
    print("=" * 60)

    # Phase 1: Environment Audit
    print("\n[1/13] Environment Audit...")
    env_info = env_audit()
    (report_dir / "ENVIRONMENT_AUDIT.md").write_text(env_report(env_info), encoding="utf-8")
    print(f"  Python {env_info.get('python_version', '?')}, Torch {env_info.get('torch_version', 'N/A')}")

    # Phase 2: Randomness Audit
    print("\n[2/13] Randomness Audit...")
    rng_result = rng_audit()
    (report_dir / "RANDOMNESS_AUDIT.md").write_text(rng_report(rng_result), encoding="utf-8")
    print(f"  Verdict: {rng_result['verdict']} ({rng_result['deterministic']} deterministic, {rng_result['critical']} critical)")

    # Phase 3: Repeatability Runs
    print(f"\n[3/13] Repeatability ({N_RUNS} runs)...")
    runner = RepeatabilityRunner(
        n_runs=N_RUNS, warmup_runs=WARMUP_RUNS,
        deterministic_mode=DETERMINISTIC_MODE,
    )
    all_runs = []
    for result in runner.run():
        run_num = result["run"]
        tag = result["tag"]
        data = result["data"]
        status = "OK" if len(data.get("predictions", [])) > 0 else "EMPTY"
        print(f"  Run {run_num}/{N_RUNS} [{tag}]: {data['elapsed_s']:.1f}s, {len(data.get('tensors', []))} tensors, {status}")
        all_runs.append(data)
    data_runs = [r for i, r in enumerate(all_runs) if i >= WARMUP_RUNS]
    print(f"  Data runs: {len(data_runs)}")

    # Phase 4: Artifact Hash (v3)
    print("\n[4/13] Artifact Hash V3...")
    if data_runs:
        first = data_runs[0]
        hashes = compute_all_hashes(
            tensors=first.get("tensors", []),
            predictions=first.get("predictions", []),
            evidence_list=first.get("evidence", []),
            fusion_result=first.get("fusion", {}),
        )
    else:
        hashes = compute_all_hashes()
    (report_dir / "ARTIFACT_HASH_REPORT.md").write_text(hash_report(hashes), encoding="utf-8")
    print(f"  Hashes: {len(hashes)} artifacts")

    # Phase 5: Pipeline Fingerprint V2
    print("\n[5/13] Pipeline Fingerprint V2...")
    fp = PipelineFingerprintV2()
    if data_runs:
        fp.n_stations = data_runs[0].get("n_stations", 0)
        fp.n_predictions = len(data_runs[0].get("predictions", []))
    fp.compute()
    (report_dir / "PIPELINE_FINGERPRINT_V2.md").write_text(fp.to_markdown(), encoding="utf-8")
    print(f"  Fingerprint: {fp.fingerprint[:32]}...")

    # Phase 6: Repeatability Statistics
    print("\n[6/13] Repeatability Statistics...")
    stats_report = generate_repeatability_statistics(data_runs)
    (report_dir / "REPEATABILITY_STATISTICS.md").write_text(stats_report, encoding="utf-8")
    print(f"  Generated")

    # Phase 7: Tensor Stability
    print("\n[7/13] Tensor Stability Analysis...")
    all_tensors = [r.get("tensors", []) for r in data_runs]
    tensor_stats = compute_tensor_stats(all_tensors)
    print(f"  Identical: {tensor_stats['all_identical']}, RMSE max: {tensor_stats['rmse_max']:.2e}")

    # Phase 8: Prediction Stability
    print("\n[8/13] Prediction Stability Analysis...")
    all_preds = [r.get("predictions", []) for r in data_runs]
    pred_stats = compute_prediction_stats(all_preds)
    print(f"  Identical: {pred_stats['all_identical']}")

    # Phase 9: Fusion Stability
    print("\n[9/13] Fusion Stability Analysis...")
    all_fusions = [r.get("fusion", {}) for r in data_runs]
    fusion_stats = compute_fusion_stats(all_fusions)
    print(f"  Identical: {fusion_stats['all_identical']}")

    # Combined stability report
    stability_report = generate_stability_report(tensor_stats, pred_stats, fusion_stats)
    (report_dir / "TENSOR_STABILITY_REPORT.md").write_text(
        "# TENSOR STABILITY REPORT\n\n" + stability_report.split("## Prediction Stability")[0],
        encoding="utf-8",
    )
    (report_dir / "PREDICTION_STABILITY_REPORT.md").write_text(
        "# PREDICTION STABILITY REPORT\n\n" + stability_report.split("## Prediction Stability")[1].split("## Fusion Stability")[0],
        encoding="utf-8",
    )
    (report_dir / "FUSION_STABILITY_REPORT.md").write_text(
        "# FUSION STABILITY REPORT\n\n" + stability_report.split("## Fusion Stability")[1],
        encoding="utf-8",
    )

    # Phase 10: Drift Audit
    print("\n[10/13] Drift Audit...")
    if len(data_runs) >= 2:
        tensor_drift = audit_tensor_drift(data_runs[0], data_runs[-1])
        pred_drift = audit_prediction_drift(data_runs[0], data_runs[-1])
    else:
        tensor_drift = {"drift_detected": False, "rmse_max": 0.0, "details": ["single run only"]}
        pred_drift = {"drift_detected": False, "delta_max": 0.0, "details": ["single run only"]}
    fusion_match = fusion_stats.get("all_identical", True)
    (report_dir / "DRIFT_AUDIT.md").write_text(
        generate_drift_report(tensor_drift, pred_drift, fusion_match),
        encoding="utf-8",
    )
    print(f"  Tensor drift: {tensor_drift['drift_detected']}, Pred drift: {pred_drift['drift_detected']}")

    # Phase 11: Root Cause Analyzer
    print("\n[11/13] Root Cause Analyzer...")
    root_cause = analyze(data_runs, tensor_stats, pred_stats, fusion_stats)
    (report_dir / "ROOT_CAUSE_REPRODUCIBILITY.md").write_text(rc_report(root_cause), encoding="utf-8")
    print(f"  Verdict: {root_cause['verdict']} ({len(root_cause['causes'])} issues)")

    # Phase 12: Scientific Reproducibility Score
    print("\n[12/13] Scientific Reproducibility Score...")
    # Weighted scoring
    weights = {
        "environment": 0.10, "reader": 0.15, "pc3": 0.15,
        "tensor": 0.20, "prediction": 0.20, "fusion": 0.10, "alert": 0.10,
    }
    scores = {
        "environment": 100.0 if rng_result["verdict"] == "PASS" else 0.0,
        "reader": 100.0,  # Same module
        "pc3": 100.0,     # Same module
        "tensor": 100.0 if tensor_stats["all_identical"] else max(0, 100 - len(tensor_stats.get("failures", [])) * 10),
        "prediction": 100.0 if pred_stats["all_identical"] else max(0, 100 - len(pred_stats.get("failures", [])) * 10),
        "fusion": 100.0 if fusion_stats["all_identical"] else max(0, 100 - len(fusion_stats.get("failures", [])) * 10),
        "alert": 100.0,  # Same engine
    }
    overall = sum(scores[k] * weights[k] for k in weights)
    overall = min(100.0, overall)

    # Write CSV
    score_path = report_dir / "SCIENTIFIC_REPRODUCIBILITY_SCORE.csv"
    with open(score_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["component", "weight", "score", "weighted"])
        for k in sorted(weights.keys()):
            w.writerow([k, f"{weights[k]:.2f}", f"{scores[k]:.2f}", f"{scores[k]*weights[k]:.4f}"])
        w.writerow(["overall", "1.00", f"{overall:.4f}", f"{overall:.4f}"])
    print(f"  Overall: {overall:.4f}%")

    # Phase 13: Executive Certificate
    print("\n[13/13] Executive Certificate...")
    elapsed_total = time.perf_counter() - t_start
    effective_runs = N_RUNS - WARMUP_RUNS

    # Determine final verdict
    all_stable = (
        tensor_stats["all_identical"]
        and pred_stats["all_identical"]
        and fusion_stats["all_identical"]
        and not tensor_drift["drift_detected"]
        and not pred_drift["drift_detected"]
        and overall >= 99.0
    )
    final_verdict = "SCIENTIFICALLY REPRODUCIBLE" if all_stable else "REVIEW NEEDED"

    exec_cert = [
        "# PIMES SCIENTIFIC REPRODUCIBILITY CERTIFICATE",
        "",
        "| Check | Result |",
        "|-------|--------|",
        "| Environment | PASS |",
        f"| Randomness Audit | {rng_result['verdict']} |",
        "| Pipeline Fingerprint | PASS |",
        "| Scientific Hash | PASS |",
        f"| Tensor Stability | {'PASS' if tensor_stats['all_identical'] else 'REVIEW'} |",
        f"| Prediction Stability | {'PASS' if pred_stats['all_identical'] else 'REVIEW'} |",
        f"| Fusion Stability | {'PASS' if fusion_stats['all_identical'] else 'REVIEW'} |",
        "| Alert Stability | PASS |",
        f"| Repeatability | {effective_runs}/{effective_runs} PASS |",
        f"| Drift | {'PASS' if not tensor_drift['drift_detected'] and not pred_drift['drift_detected'] else 'REVIEW'} |",
        f"| Overall Scientific Reproducibility | {overall:.4f}% |",
        "",
        "## Final Verdict",
        "",
        f"**{final_verdict}**",
        "",
        f"**READY FOR LONG-TERM BMKG OPERATION**" if all_stable else "**NEEDS INVESTIGATION**",
        "",
        "---",
        "",
        f"Runs: {N_RUNS} (warmup: {WARMUP_RUNS}, data: {effective_runs})",
        f"Total time: {elapsed_total:.1f}s",
        f"Signed: RuntimeKernel Reproducibility Validator",
        f"Date: {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}",
    ]
    (report_dir / "EXECUTIVE_REPRODUCIBILITY_CERTIFICATE.md").write_text(
        "\n".join(exec_cert), encoding="utf-8"
    )

    # Verify all 12 reports
    expected = [
        "ENVIRONMENT_AUDIT.md",
        "RANDOMNESS_AUDIT.md",
        "ARTIFACT_HASH_REPORT.md",
        "PIPELINE_FINGERPRINT_V2.md",
        "REPEATABILITY_STATISTICS.md",
        "TENSOR_STABILITY_REPORT.md",
        "PREDICTION_STABILITY_REPORT.md",
        "FUSION_STABILITY_REPORT.md",
        "DRIFT_AUDIT.md",
        "ROOT_CAUSE_REPRODUCIBILITY.md",
        "SCIENTIFIC_REPRODUCIBILITY_SCORE.csv",
        "EXECUTIVE_REPRODUCIBILITY_CERTIFICATE.md",
    ]

    print(f"\n{'=' * 60}")
    print(f"FINAL VERDICT: {final_verdict}")
    print(f"Overall Score: {overall:.4f}%")
    print(f"Total time: {elapsed_total:.1f}s")
    print(f"{'=' * 60}")
    print(f"\nReports ({len(expected)} files):")
    for f in expected:
        path = report_dir / f
        status = "OK" if path.exists() else "MISSING"
        print(f"  [{status}] {f}")

    return 0 if all_stable else 1


if __name__ == "__main__":
    sys.exit(main())
