"""
Report generator — produces markdown certification reports (ASCII-safe).
"""
from __future__ import annotations

import os
from datetime import datetime

from .comparator import CertificationRow


class ReportGenerator:
    """Generates markdown reports for Scientific Certification."""

    def __init__(self, output_dir: str):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)

    def generate_certification(self, rows: list[CertificationRow]) -> str:
        total = len(rows)
        passed = sum(1 for r in rows if r.all_passed)
        failed = total - passed
        cert_status = "CERTIFIED" if failed == 0 else "NOT CERTIFIED"

        lines = []
        lines.append("# Scientific Certification Report")
        lines.append("")
        lines.append(f"**Date:** {datetime.now().isoformat()}")
        lines.append(f"**Status:** {cert_status}")
        lines.append("")
        lines.append("## Summary")
        lines.append("")
        lines.append("| Metric | Value |")
        lines.append("|--------|-------|")
        lines.append(f"| Total days | {total} |")
        lines.append(f"| Passed | {passed} |")
        lines.append(f"| Failed | {failed} |")
        lines.append(f"| Pass rate | {100 * passed / max(total, 1):.1f}% |")
        lines.append("")
        lines.append("## Equivalence Matrix")
        lines.append("")
        lines.append("| Station | Date | Scenario | Tensor | Prob (D) | Azimuth (D) | Gate (D) | Result |")
        lines.append("|---------|------|----------|--------|----------|-------------|----------|--------|")
        for r in rows:
            lines.append(
                f"| {r.station} | {r.date} | {r.scenario} "
                f"| {'PASS' if r.tensor_passed else 'FAIL'} "
                f"| {'PASS' if r.prob_passed else 'FAIL'} (D={r.prob_delta:.2e}) "
                f"| {'PASS' if r.azimuth_passed else 'FAIL'} (D={r.az_delta:.2e}) "
                f"| {'PASS' if r.mag_passed else 'FAIL'} (D={r.mag_delta:.2e}) "
                f"| {'PASS' if r.all_passed else 'FAIL'} |"
            )
        if failed > 0:
            lines.append("")
            lines.append("## Failures")
            lines.append("")
            for r in rows:
                if not r.all_passed:
                    lines.append(f"- {r.station} ({r.date}, {r.scenario}): {r.details}")
        lines.append("")
        lines.append("## Acceptance Criteria")
        lines.append("")
        lines.append("| Item | Target | Status |")
        lines.append("|------|--------|--------|")
        for item, target in [
            ("Tensor", "Identik"),
            ("Probability", "D < 1e-6"),
            ("Gate/Magnitude", "D < 1e-6"),
            ("Azimuth", "D < 0.01 deg"),
        ]:
            all_pass = all(
                (r.tensor_passed if item == "Tensor" else 
                 r.prob_passed if item == "Probability" else
                 r.mag_passed if "Gate" in item or "Magnitude" in item else
                 r.azimuth_passed)
                for r in rows
            )
            lines.append(f"| {item} | {target} | {'PASS' if all_pass else 'FAIL'} |")
        lines.append("")
        lines.append("## Verdict")
        lines.append("")
        lines.append(f"# {cert_status}")
        lines.append("")

        report = "\n".join(lines)
        path = os.path.join(self.output_dir, "SCIENTIFIC_CERTIFICATION_REPORT.md")
        with open(path, "w", encoding="utf-8") as f:
            f.write(report)
        return path

    def generate_executive_summary(self, rows: list[CertificationRow]) -> str:
        total = len(rows)
        passed = sum(1 for r in rows if r.all_passed)
        cert_status = "CERTIFIED" if passed == total else "NOT CERTIFIED"
        lines = [
            "# Executive Summary",
            "",
            f"**Date:** {datetime.now().isoformat()}",
            f"**Status:** {cert_status}",
            f"**Total cases:** {total}",
            f"**Passed:** {passed}",
            f"**Failed:** {total - passed}",
            "",
            f"New runtime is {'scientifically equivalent' if passed == total else 'NOT equivalent'} to legacy runtime.",
            "",
            f"Probability max D: {max(r.prob_delta for r in rows):.2e}",
            f"Azimuth max D: {max(r.az_delta for r in rows):.2e} deg",
            f"Tensor allclose: {all(r.tensor_allclose for r in rows)}",
            "",
        ]
        report = "\n".join(lines)
        path = os.path.join(self.output_dir, "EXECUTIVE_SUMMARY.md")
        with open(path, "w", encoding="utf-8") as f:
            f.write(report)
        return path

    def generate_golden_dataset_manifest(self, rows: list[CertificationRow]) -> str:
        path = os.path.join(self.output_dir, "golden_dataset_manifest.csv")
        with open(path, "w", encoding="utf-8") as f:
            f.write("station,date,scenario,passed\n")
            for r in rows:
                f.write(f"{r.station},{r.date},{r.scenario},{'PASS' if r.all_passed else 'FAIL'}\n")
        return path
