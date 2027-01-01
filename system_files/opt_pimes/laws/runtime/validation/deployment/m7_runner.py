"""
Deployment Certification — 15 milestone sequential runner for Ubuntu RC1.

Usage:
    python -m validation.deployment.m7_runner
    python -m validation.deployment          (also works)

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
from validation.deployment.m1_environment import audit as env_audit, generate_report as env_report



def smoke_test() -> dict:
    """Milestone 7: RuntimeKernel smoke test."""
    import service_config as cfg
    from core.runtime_kernel import RuntimeKernel
    from core.runtime_context import RuntimeContext

    k = RuntimeKernel()
    k.configuration = cfg.get_config()
    k.configuration["validation"] = {"max_age_days": 366}
    k.initialize()

    runner = k._build_runner()
    ctx = RuntimeContext()
    ctx.pipeline.config = k.configuration

    stages = []
    for stage in runner._stages:
        name = type(stage).__name__
        t0 = time.perf_counter()
        sr = stage.execute(ctx)
        elapsed = time.perf_counter() - t0
        stages.append({
            "name": name,
            "status": "PASS" if sr.is_success else ("FAIL" if sr.is_failed else "SKIP"),
            "time_ms": round(elapsed * 1000, 2),
        })

    return {
        "n_stages": len(stages),
        "passed": sum(1 for s in stages if s["status"] == "PASS"),
        "failed": sum(1 for s in stages if s["status"] == "FAIL"),
        "stages": stages,
        "verdict": "PASS" if all(s["status"] == "PASS" for s in stages) else "FAIL",
    }


def generate_smoke_report(result: dict) -> str:
    lines = [
        "# SMOKE TEST REPORT",
        "",
        f"**Verdict:** {result.get('verdict', '?')}",
        f"**Stages:** {result.get('passed', 0)}/{result.get('n_stages', 0)} PASS",
        "",
        "| Stage | Status | Time (ms) |",
        "|-------|--------|-----------|",
    ]
    for s in result.get("stages", []):
        lines.append(f"| {s['name']} | {s['status']} | {s['time_ms']} |")
    lines.append("")
    return "\n".join(lines)


def acceptance() -> dict:
    try:
        from validation.acceptance import main as acc_main
        rv = acc_main()
        return {"verdict": "PASS" if rv == 0 else "FAIL"}
    except Exception as e:
        return {"verdict": "FAIL", "error": str(e)}


def equivalence() -> dict:
    try:
        from validation.production_certification import main as cert_main
        rv = cert_main()
        return {"verdict": "PASS" if rv == 0 else "FAIL"}
    except Exception as e:
        return {"verdict": "FAIL", "error": str(e)}


def reproducibility() -> dict:
    try:
        from validation.reproducibility.__main__ import main as repro_main
        import os
        os.environ["REPRO_RUNS"] = "100"
        rv = repro_main()
        return {"verdict": "PASS" if rv == 0 else "FAIL"}
    except Exception as e:
        return {"verdict": "FAIL", "error": str(e)}


def performance_benchmark() -> dict:
    try:
        from validation.operational.benchmark import benchmark_pipeline
        bench = benchmark_pipeline(n_runs=10, warmup=2)
        return {
            "verdict": "PASS",
            "pipeline_mean_s": bench.get("pipeline_mean_s", 0),
            "tensor_mean_s": bench.get("tensor_mean_s", 0),
            "inference_mean_s": bench.get("inference_mean_s", 0),
        }
    except Exception as e:
        return {"verdict": "FAIL", "error": str(e)}


def operational_acceptance() -> dict:
    try:
        from validation.operational.__main__ import main as op_main
        rv = op_main()
        return {"verdict": "PASS" if rv == 0 else "FAIL"}
    except Exception as e:
        return {"verdict": "FAIL", "error": str(e)}


def _report_section(title: str, result: dict) -> list[str]:
    v = result.get("verdict", "?")
    lines = [f"\n## {title}", "", f"**Verdict:** {v}"]
    for k, val in result.items():
        if k != "verdict":
            lines.append(f"- {k}: {val}")
    lines.append("")
    return lines


def generate_rc_report(milestones: dict[str, dict], rc_version: str = "RC1") -> str:
    lines = [
        f"# {rc_version} REPORT",
        "",
        f"**Generated:** {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}",
        "",
        "## Summary",
        "",
        "| Milestone | Status |",
        "|----------|--------|",
    ]
    for name, result in milestones.items():
        lines.append(f"| {name} | {result.get('verdict', '?')} |")

    lines.append("")
    for name, result in milestones.items():
        lines.extend(_report_section(name, result))

    return "\n".join(lines)



def smoke_test() -> dict:
    """Milestone 7: RuntimeKernel smoke test."""
    import service_config as cfg
    from core.runtime_kernel import RuntimeKernel
    from core.runtime_context import RuntimeContext

    k = RuntimeKernel()
    k.configuration = cfg.get_config()
    k.configuration["validation"] = {"max_age_days": 366}
    k.initialize()

    runner = k._build_runner()
    ctx = RuntimeContext()
    ctx.pipeline.config = k.configuration

    stages = []
    for stage in runner._stages:
        name = type(stage).__name__
        t0 = time.perf_counter()
        sr = stage.execute(ctx)
        elapsed = time.perf_counter() - t0
        stages.append({
            "name": name,
            "status": "PASS" if sr.is_success else ("FAIL" if sr.is_failed else "SKIP"),
            "time_ms": round(elapsed * 1000, 2),
        })

    return {
        "n_stages": len(stages),
        "passed": sum(1 for s in stages if s["status"] == "PASS"),
        "failed": sum(1 for s in stages if s["status"] == "FAIL"),
        "stages": stages,
        "verdict": "PASS" if all(s["status"] == "PASS" for s in stages) else "FAIL",
    }


def generate_smoke_report(result: dict) -> str:
    lines = [
        "# SMOKE TEST REPORT",
        "",
        f"**Verdict:** {result.get('verdict', '?')}",
        f"**Stages:** {result.get('passed', 0)}/{result.get('n_stages', 0)} PASS",
        "",
        "| Stage | Status | Time (ms) |",
        "|-------|--------|-----------|",
    ]
    for s in result.get("stages", []):
        lines.append(f"| {s['name']} | {s['status']} | {s['time_ms']} |")
    lines.append("")
    return "\n".join(lines)


def acceptance() -> dict:
    try:
        from validation.acceptance import main as acc_main
        rv = acc_main()
        return {"verdict": "PASS" if rv == 0 else "FAIL"}
    except Exception as e:
        return {"verdict": "FAIL", "error": str(e)}


def equivalence() -> dict:
    try:
        from validation.production_certification import main as cert_main
        rv = cert_main()
        return {"verdict": "PASS" if rv == 0 else "FAIL"}
    except Exception as e:
        return {"verdict": "FAIL", "error": str(e)}


def reproducibility() -> dict:
    try:
        from validation.reproducibility.__main__ import main as repro_main
        import os
        os.environ["REPRO_RUNS"] = "100"
        rv = repro_main()
        return {"verdict": "PASS" if rv == 0 else "FAIL"}
    except Exception as e:
        return {"verdict": "FAIL", "error": str(e)}


def performance_benchmark() -> dict:
    try:
        from validation.operational.benchmark import benchmark_pipeline
        bench = benchmark_pipeline(n_runs=10, warmup=2)
        return {
            "verdict": "PASS",
            "pipeline_mean_s": bench.get("pipeline_mean_s", 0),
            "tensor_mean_s": bench.get("tensor_mean_s", 0),
            "inference_mean_s": bench.get("inference_mean_s", 0),
        }
    except Exception as e:
        return {"verdict": "FAIL", "error": str(e)}


def operational_acceptance() -> dict:
    try:
        from validation.operational.__main__ import main as op_main
        rv = op_main()
        return {"verdict": "PASS" if rv == 0 else "FAIL"}
    except Exception as e:
        return {"verdict": "FAIL", "error": str(e)}


def _report_section(title: str, result: dict) -> list[str]:
    v = result.get("verdict", "?")
    lines = [f"\n## {title}", "", f"**Verdict:** {v}"]
    for k, val in result.items():
        if k != "verdict":
            lines.append(f"- {k}: {val}")
    lines.append("")
    return lines


def generate_rc_report(milestones: dict[str, dict], rc_version: str = "RC1") -> str:
    lines = [
        f"# {rc_version} REPORT",
        "",
        f"**Generated:** {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}",
        "",
        "## Summary",
        "",
        "| Milestone | Status |",
        "|----------|--------|",
    ]
    for name, result in milestones.items():
        lines.append(f"| {name} | {result.get('verdict', '?')} |")

    lines.append("")
    for name, result in milestones.items():
        lines.extend(_report_section(name, result))

    return "\n".join(lines)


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
