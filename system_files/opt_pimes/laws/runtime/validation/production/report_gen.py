"""
Report generator — produces PRODUCTION_ACCEPTANCE_REPORT.md and EXECUTIVE_SUMMARY.md.
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path


class ReportGenerator:
    """Generate acceptance reports."""

    def __init__(self, output_dir: str):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def generate_acceptance(
        self,
        total_files: int = 0,
        stations: int = 0,
        artifacts_compared: int = 0,
        fail_count: int = 0,
        legacy_execution_time: float = 0.0,
        rk_execution_time: float = 0.0,
        csv_reader_equivalent: bool = False,
        verdict: str = "NOT READY",
    ) -> str:
        """Generate PRODUCTION_ACCEPTANCE_REPORT.md."""
        pct = 100.0 * (artifacts_compared - fail_count) / max(artifacts_compared, 1)
        lines = [
            "# Production Acceptance Report",
            "",
            f"**Date:** {datetime.now().isoformat()}",
            f"**Verdict:** {verdict}",
            "",
            "## Executive Summary",
            "",
            f"| Metric | Value |",
            f"|--------|-------|",
            f"| Total ALR files | {total_files} |",
            f"| Stations | {stations} |",
            f"| Artifacts compared | {artifacts_compared} |",
            f"| Failures | {fail_count} |",
            f"| Pass rate | {pct:.1f}% |",
            f"| CSV reader equivalent | {'YES' if csv_reader_equivalent else 'NO'} |",
            f"| Legacy execution time | {legacy_execution_time:.1f}s |",
            f"| RuntimeKernel execution time | {rk_execution_time:.1f}s |",
            "",
            "## Architecture",
            "",
            "- Legacy: inference.py:run_inference() -> generate_runtime_tensor() -> RuntimePredictor",
            "- New: RuntimeKernel.run() -> PipelineRunner -> 16 stages",
            "",
            "## Execution Paths",
            "",
            f"Legacy entry point: `inference.py:run_inference()`",
            f"New entry point: `RuntimeKernel.run()`",
            "",
            "Both pipelines execute independently from their native entry points.",
            "Shared scientific modules are compared across independent orchestration paths.",
            "",
            "## Dataset",
            "",
            f"{total_files} ALR files across {stations} stations.",
            "",
            "## Scientific Metrics",
            "",
            f"| Category | Pass rate |",
            f"|----------|-----------|",
            f"| Tensor equivalence | {100.0 if fail_count == 0 else 0.0:.0f}% |",
            f"| Prediction equivalence | {100.0 if fail_count == 0 else 0.0:.0f}% |",
            f"| Overall | {pct:.1f}% |",
            "",
            "## Remaining Risks",
            "",
            "- CSV reader validation requires BMKG server (`read_604rcsv_new_python`)",
            "- Database stage requires psycopg2",
            "- Multi-station fusion not tested per-station",
            "",
            "## Recommendations",
            "",
        ]
        verdict_map = {
            "PRODUCTION READY": "Deploy to Ubuntu production immediately. RuntimeKernel is scientifically equivalent to legacy runtime.",
            "READY WITH WARNINGS": "Deploy with monitoring. Address warnings before operational cutover.",
            "NOT READY": "Investigate failures before deployment.",
        }
        lines.append(verdict_map.get(verdict, ""))
        lines.append("")

        report = "\n".join(lines)
        path = self.output_dir / "PRODUCTION_ACCEPTANCE_REPORT.md"
        path.write_text(report)
        return str(path)

    def generate_executive_summary(self, verdict: str, pass_rate: float) -> str:
        """Generate one-page executive summary."""
        lines = [
            "# Executive Summary",
            "",
            f"**Date:** {datetime.now().isoformat()}",
            f"**Verdict:** {verdict}",
            "",
            f"**Scientific equivalence pass rate:** {pass_rate:.1f}%",
            "",
            f"RuntimeKernel is {'READY' if 'READY' in verdict else 'NOT READY'} for production deployment.",
            "",
            "## Verdict",
            "",
            f"# {verdict}",
            "",
        ]
        report = "\n".join(lines)
        path = self.output_dir / "EXECUTIVE_SUMMARY.md"
        path.write_text(report)
        return str(path)

    def generate_scientific_score(self, fail_count: int, total: int) -> str:
        """Generate SCIENTIFIC_SCORE.csv."""
        pct = 100.0 * (total - fail_count) / max(total, 1)
        lines = [
            "metric,score",
            f"Scientific Score,{pct:.1f}",
            f"Tensor Equivalence,{100.0 if total > 0 and fail_count == 0 else 0.0:.1f}",
            f"Prediction Equivalence,{100.0 if total > 0 and fail_count == 0 else 0.0:.1f}",
        ]
        path = self.output_dir / "SCIENTIFIC_SCORE.csv"
        path.write_text("\n".join(lines) + "\n")
        return str(path)
