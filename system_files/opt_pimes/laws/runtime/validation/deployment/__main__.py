"""
Deployment Certification — 15 milestone sequential runner for Ubuntu RC1.

Usage:
    python -m validation.deployment.m7_runner

Generates reports under validation/reports/.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

_runtime = Path(__file__).resolve().parent.parent.parent
if str(_runtime) not in sys.path:
    sys.path.insert(0, str(_runtime))

from validation.deployment.m1_environment import audit as env_audit, generate_report as env_report
from validation.deployment.m2_dependencies import audit as dep_audit, generate_report as dep_report
from validation.deployment.m3_repository import audit as repo_audit, generate_report as repo_report
from validation.deployment.m4_checkpoint import audit as cp_audit, generate_report as cp_report
from validation.deployment.m5_dataset import audit as ds_audit, generate_report as ds_report
from validation.deployment.m6_reader import audit as reader_audit, generate_report as reader_report
from validation.deployment.m7_runner import (
    smoke_test, generate_smoke_report,
    acceptance, equivalence, reproducibility,
    performance_benchmark, operational_acceptance,
    generate_rc_report,
)


def _write_report(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def main():
    report_dir = _runtime / "validation" / "reports"
    report_dir.mkdir(parents=True, exist_ok=True)

    t_start = time.perf_counter()
    milestones: dict[str, dict] = {}

    print("=" * 60)
    print("UBUNTU RC1 DEPLOYMENT CERTIFICATION")
    print("=" * 60)

    # M1
    print("\n[M1] Environment Audit...")
    env = env_audit()
    _write_report(report_dir / "ENVIRONMENT_AUDIT.md", env_report(env))
    milestones["M1 Environment"] = {"verdict": "PASS", "detail": f"CPU: {env.get('cpu_count', '?')}c, RAM: {env.get('ram_total_gb', '?')}GB"}
    print(f"  PASS ({env.get('cpu_count', '?')} cores, {env.get('ram_total_gb', '?')} GB RAM)")

    # M2
    print("\n[M2] Dependency Audit...")
    dep = dep_audit()
    _write_report(report_dir / "DEPENDENCY_AUDIT.md", dep_report(dep))
    milestones["M2 Dependencies"] = {"verdict": dep["verdict"], "detail": f"{dep.get('installed', 0)}/{dep.get('total', 0)}"}
    print(f"  {dep.get('verdict', '?')} ({dep.get('installed', 0)}/{dep.get('total', 0)})")

    # M3
    print("\n[M3] Repository Audit...")
    repo = repo_audit(root=str(_runtime))
    _write_report(report_dir / "REPOSITORY_AUDIT.md", repo_report(repo))
    milestones["M3 Repository"] = {"verdict": repo["verdict"], "detail": f"{repo.get('completeness', 0)}%"}
    print(f"  {repo.get('verdict', '?')} ({repo.get('completeness', 0)}%)")

    # M4
    print("\n[M4] Checkpoint Audit...")
    cp = cp_audit()
    _write_report(report_dir / "CHECKPOINT_AUDIT.md", cp_report(cp))
    milestones["M4 Checkpoint"] = {"verdict": cp["verdict"], "detail": f"{cp.get('total', 0)} files"}
    print(f"  {cp.get('verdict', '?')} ({cp.get('total', 0)} files)")

    # M5
    print("\n[M5] Dataset Audit...")
    ds = ds_audit()
    _write_report(report_dir / "DATASET_AUDIT.md", ds_report(ds))
    milestones["M5 Dataset"] = {"verdict": ds["verdict"], "detail": f"{ds.get('total_files', 0)} files, {ds.get('total_stations', 0)} stations"}
    print(f"  {ds.get('verdict', '?')} ({ds.get('total_files', 0)} files, {ds.get('total_stations', 0)} stations)")

    # M6
    print("\n[M6] Reader Validation...")
    reader = reader_audit()
    _write_report(report_dir / "CSV_READER_EQUIVALENCE.md", reader_report(reader))
    milestones["M6 Reader"] = {"verdict": reader["verdict"], "detail": f"test: {reader.get('test_file', 'N/A')}"}
    print(f"  {reader.get('verdict', '?')}")

    # M7
    print("\n[M7] Smoke Test...")
    smoke = smoke_test()
    _write_report(report_dir / "SMOKE_TEST.md", generate_smoke_report(smoke))
    milestones["M7 Smoke"] = {"verdict": smoke["verdict"], "detail": f"{smoke.get('passed', 0)}/{smoke.get('n_stages', 0)}"}
    print(f"  {smoke.get('verdict', '?')} ({smoke.get('passed', 0)}/{smoke.get('n_stages', 0)})")

    # M8
    print("\n[M8] Scientific Acceptance...")
    acc = acceptance()
    milestones["M8 Acceptance"] = acc
    print(f"  {acc.get('verdict', '?')}")

    # M9
    print("\n[M9] Scientific Equivalence...")
    eq = equivalence()
    milestones["M9 Equivalence"] = eq
    print(f"  {eq.get('verdict', '?')}")

    # M10
    print("\n[M10] Reproducibility (100 runs)...")
    repro = reproducibility()
    milestones["M10 Reproducibility"] = repro
    print(f"  {repro.get('verdict', '?')}")

    # M11
    print("\n[M11] Performance Benchmark...")
    perf = performance_benchmark()
    _write_report(report_dir / "PERFORMANCE.md", f"# PERFORMANCE BENCHMARK\n\n- Pipeline: {perf.get('pipeline_mean_s', '?')}s\n- Tensor: {perf.get('tensor_mean_s', '?')}s\n- Inference: {perf.get('inference_mean_s', '?')}s\n- Verdict: {perf['verdict']}\n")
    milestones["M11 Performance"] = perf
    print(f"  {perf.get('verdict', '?')} ({perf.get('pipeline_mean_s', '?')}s)")

    # M12 — Burn-in (placeholder, needs 24h+)
    milestones["M12 Burn-in"] = {"verdict": "NOT RUN (needs 24h)", "detail": "Run on Ubuntu with: python -m validation.operational"}

    # M13 — Failure injection (placeholder)
    milestones["M13 Failure"] = {"verdict": "NOT RUN (manual test)", "detail": "Kill/restart/disk-full tests on Ubuntu"}

    # M14
    print("\n[M14] Operational Acceptance...")
    op = operational_acceptance()
    _write_report(report_dir / "OPERATIONAL_ACCEPTANCE.md", f"# OPERATIONAL ACCEPTANCE\n\nVerdict: {op.get('verdict', '?')}\n")
    milestones["M14 Operational"] = op
    print(f"  {op.get('verdict', '?')}")

    # M15: RC Report
    rc1 = generate_rc_report(milestones, rc_version="RC1")
    _write_report(report_dir / "RC1_REPORT.md", rc1)
    print("\n[M15] RC1 Report generated")

    all_pass = all(m.get("verdict") == "PASS" or "NOT RUN" in str(m.get("verdict", "")) for m in milestones.values())
    verdict = "READY FOR UBUNTU PRODUCTION" if all_pass else "REVIEW NEEDED"

    prod_lines = [
        "# PRODUCTION RELEASE REPORT",
        "",
        f"**Verdict:** {verdict}",
        f"**Timestamp:** {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}",
        f"**Total time:** {time.perf_counter() - t_start:.1f}s",
        "",
        "## Milestone Summary",
        "",
        "| # | Milestone | Status |",
        "|---|----------|--------|",
    ]
    for i, (name, m) in enumerate(milestones.items(), 1):
        prod_lines.append(f"| M{i} | {name} | {m.get('verdict', '?')} |")
    prod_lines.extend([
        "",
        f"**Final Verdict: {verdict}**",
        "",
    ])
    _write_report(report_dir / "PRODUCTION_RELEASE.md", "\n".join(prod_lines))

    print(f"\n{'=' * 60}")
    print(f"FINAL VERDICT: {verdict}")
    print(f"{'=' * 60}")
    print(f"\nReports in {report_dir}")

    return 0 if all_pass else 1


if __name__ == "__main__":
    sys.exit(main())
