"""
Milestone 2 — Dependency Audit for Ubuntu RC1.
"""
from __future__ import annotations

import importlib.metadata
from typing import Any

REQUIRED_PACKAGES = [
    "torch", "numpy", "scipy", "opencv-python", "pywavelets",
    "pandas", "fastapi", "uvicorn", "psycopg2-binary", "scikit-learn",
]

CRITICAL = ["torch", "numpy", "scipy", "pandas"]


def audit() -> dict:
    info: dict[str, Any] = {
        "packages": [],
        "missing": [],
        "version_mismatch": [],
    }

    for pkg in REQUIRED_PACKAGES:
        try:
            ver = importlib.metadata.version(pkg)
            info["packages"].append({"name": pkg, "version": ver, "status": "OK"})
        except importlib.metadata.PackageNotFoundError:
            info["packages"].append({"name": pkg, "version": "", "status": "MISSING"})
            info["missing"].append(pkg)

    info["total"] = len(REQUIRED_PACKAGES)
    info["installed"] = len([p for p in info["packages"] if p["status"] == "OK"])
    info["missing_count"] = len(info["missing"])
    info["verdict"] = "PASS" if info["missing_count"] == 0 else "FAIL"

    return info


def generate_report(info: dict) -> str:
    lines = [
        "# DEPENDENCY AUDIT",
        "",
        f"**Verdict:** {info.get('verdict', '?')}",
        f"**Installed:** {info.get('installed', 0)}/{info.get('total', 0)}",
        "",
        "| Package | Version | Status |",
        "|---------|---------|--------|",
    ]
    for p in info.get("packages", []):
        lines.append(f"| {p['name']} | {p['version']} | {p['status']} |")

    if info.get("missing"):
        lines.extend(["", "## Missing", ""])
        for m in info["missing"]:
            flag = "CRITICAL" if m in CRITICAL else "OPTIONAL"
            lines.append(f"- {m} ({flag})")
    lines.append("")
    return "\n".join(lines)
