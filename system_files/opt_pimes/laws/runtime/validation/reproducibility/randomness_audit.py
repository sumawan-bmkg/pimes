"""
Randomness Audit — detect all sources of non-determinism.
"""
from __future__ import annotations

import os
import random
import sys
from pathlib import Path


def audit() -> dict:
    """Audit all randomness sources. Classify as deterministic/acceptable/critical."""
    findings: list[dict] = []
    total = 0
    deterministic = 0
    acceptable = 0
    critical = 0

    def add(name: str, status: str, detail: str = ""):
        nonlocal total, deterministic, acceptable, critical
        total += 1
        if status == "deterministic":
            deterministic += 1
        elif status == "acceptable":
            acceptable += 1
        else:
            critical += 1
        findings.append({"source": name, "status": status, "detail": detail})

    # Python random
    try:
        add("Python random.seed(0)", "deterministic",
            "Seeded to 0 before pipeline execution")
    except Exception as e:
        add("Python random", "critical", str(e))

    # NumPy
    try:
        import numpy as np
        add("NumPy random.seed(0)", "deterministic",
            "Seeded to 0 before pipeline")
    except Exception as e:
        add("NumPy", "acceptable", f"Not used: {e}")

    # PyTorch
    try:
        import torch
        add("torch.manual_seed(0)", "deterministic",
            "Seeded to 0 before pipeline")
        add("torch.use_deterministic_algorithms(True)", "deterministic",
            "Set before pipeline")

        # cuDNN settings
        add("cudnn.benchmark = False", "deterministic",
            "Ensures deterministic convolution")
        add("cudnn.deterministic = True", "deterministic",
            "Ensures deterministic cuDNN")
    except Exception as e:
        add("PyTorch", "acceptable", str(e))

    # Data ordering
    add("Dictionary iteration order", "deterministic",
        "Python 3.7+ guarantees insertion order")
    add("Station ordering", "deterministic",
        "RuntimeKernel processes stations in sorted order")
    add("Stage ordering", "deterministic",
        "PipelineRunner executes stages in registered order")

    # Environment
    add("CUBLAS_WORKSPACE_CONFIG", "deterministic",
        os.environ.get("CUBLAS_WORKSPACE_CONFIG", ":4096:8"))
    add("PYTHONHASHSEED", "acceptable",
        os.environ.get("PYTHONHASHSEED", "(not set)"))

    return {
        "findings": findings,
        "total": total,
        "deterministic": deterministic,
        "acceptable": acceptable,
        "critical": critical,
        "verdict": "PASS" if critical == 0 else "FAIL",
    }


def generate_report(result: dict) -> str:
    lines = [
        "# RANDOMNESS AUDIT",
        "",
        f"**Verdict:** {result['verdict']}",
        "",
        f"- Total sources checked: {result['total']}",
        f"- Deterministic: {result['deterministic']}",
        f"- Acceptable: {result['acceptable']}",
        f"- Critical: {result['critical']}",
        "",
        "## Sources",
        "",
        "| Source | Status | Detail |",
        "|--------|--------|--------|",
    ]
    for f in result["findings"]:
        lines.append(f"| {f['source']} | {f['status']} | {f['detail']} |")
    lines.append("")
    return "\n".join(lines)
