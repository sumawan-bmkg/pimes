#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
verify_deploy_v95.py — Server-side deployment completeness tester
==================================================================

Run on the BMKG Ubuntu production server (10.20.229.43, conda env pimes-prod):

    source ~/miniconda3/envs/pimes-prod/bin/activate
    python3 /opt/pimes/laws/scripts/verify_deploy_v95.py

Checks all Model V9.5 production components and prints a PASS/FAIL report.
Exit code 0 = all critical checks pass, 1 = at least one critical failure.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

LAWS = Path("/opt/pimes/laws")

# (component, relative path, critical)
COMPONENTS = [
    ("Checkpoint (frozen weights)", "checkpoints/optA/best_epoch24.pt", True),
    ("Calibrator pickle", "calibration/artifacts/calibrator_v95.pkl", True),
    ("Calibrator meta", "calibration/artifacts/calibrator_v95_meta.json", True),
    ("Tau-opt threshold", "calibration/artifacts/tau_opt.json", True),
    ("Before/After report", "calibration/artifacts/report_before_after.json", True),
    ("V9.5 model", "app/models/v95_model.py", True),
    ("Calibrator module", "calibration/calibrator.py", True),
    ("Two-stage gatekeeper", "app/pipelines/two_stage_gatekeeper.py", True),
    ("Temporal aggregator", "app/pipelines/temporal_aggregator.py", True),
    ("Audit script", "scripts/audit_blindtest_2026_opta.py", True),
    ("Metrics artifact", "artifacts/blindtest_2026_opta_fixed/metrics_2026_opta.json", True),
    ("Predictions CSV", "artifacts/blindtest_2026_opta_fixed/predictions_2026_opta.csv", True),
    ("Audit report", "artifacts/blindtest_2026_opta_fixed/AUDIT_REPORT_2026.md", True),
    ("Defense dashboard", "app/dashboard_v95_defense.py", True),
    ("H5 scalograms", "h5/", False),  # count >= 100 as sane
]

# Expected SHA-256 for the three frozen artifacts (byte-exact integrity gate).
EXPECTED_SHA = {
    "checkpoints/optA/best_epoch24.pt": "44d96367b36b2af835eb85041991269ea2a09145b83e0ae4c1531d56b580a938",
    "calibration/artifacts/calibrator_v95.pkl": "65a1a8d38a5c98f4da4a66bdcd4fd6dcef46bbfd7425670a5939b56ba15a0b93",
    "calibration/artifacts/tau_opt.json": "7ef3831ab636e3d78ff980779526e8351fd22b359f380f2764235153b950e221",
}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def py_compile_ok(path: Path) -> bool:
    try:
        subprocess.run(
            [sys.executable, "-m", "py_compile", str(path)],
            check=True, capture_output=True, timeout=60,
        )
        return True
    except (subprocess.SubprocessError, OSError):
        return False


def main() -> int:
    print("=" * 64)
    print("EEWS V9.5 — SERVER DEPLOYMENT COMPLETENESS TESTER")
    print(f"Server : {__file__}")
    print(f"Root   : {LAWS}")
    print("=" * 64)

    failures: list[str] = []
    warnings: list[str] = []

    # ------------------------------------------------------------------ #
    # 1. Component presence
    # ------------------------------------------------------------------ #
    print("\n[1/6] Component presence")
    for name, rel, critical in COMPONENTS:
        path = LAWS / rel
        if rel == "h5/":
            n_h5 = len(list(path.glob("*.h5")))
            ok = n_h5 >= 100
            msg = f"{name}: {n_h5} files"
            print(f"  {'[OK]' if ok else '[WARN]'} {msg}")
            if not ok:
                warnings.append(f"H5 scalograms: only {n_h5} files")
            continue
        ok = path.exists()
        print(f"  {'[OK]' if ok else '[FAIL]'} {name} — {rel}")
        if not ok and critical:
            failures.append(f"Missing: {rel}")

    # ------------------------------------------------------------------ #
    # 2. Frozen artifact SHA-256 integrity
    # ------------------------------------------------------------------ #
    print("\n[2/6] Frozen artifact SHA-256 integrity")
    for rel, expected in EXPECTED_SHA.items():
        path = LAWS / rel
        if not path.exists():
            continue
        actual = sha256(path)
        ok = actual == expected
        print(f"  {'[OK]' if ok else '[FAIL]'} {rel}")
        if not ok:
            failures.append(f"SHA mismatch: {rel}")

    # ------------------------------------------------------------------ #
    # 3. Python compile of core modules
    # ------------------------------------------------------------------ #
    print("\n[3/6] Python compile (core modules)")
    core_py = [
        "app/models/v95_model.py",
        "calibration/calibrator.py",
        "app/pipelines/two_stage_gatekeeper.py",
        "app/pipelines/temporal_aggregator.py",
        "scripts/audit_blindtest_2026_opta.py",
        "app/dashboard_v95_defense.py",
    ]
    for rel in core_py:
        ok = py_compile_ok(LAWS / rel)
        print(f"  {'[OK]' if ok else '[FAIL]'} {rel}")
        if not ok:
            failures.append(f"Compile failed: {rel}")

    # ------------------------------------------------------------------ #
    # 4. Key dependency imports
    # ------------------------------------------------------------------ #
    print("\n[4/6] Runtime dependencies")
    deps = ["torch", "h5py", "numpy", "pandas", "sklearn", "matplotlib", "streamlit", "plotly"]
    for dep in deps:
        ok = subprocess.run(
            [sys.executable, "-c", f"import {dep}"],
            capture_output=True, timeout=60,
        ).returncode == 0
        print(f"  {'[OK]' if ok else '[FAIL]'} import {dep}")
        if not ok:
            failures.append(f"Dependency missing: {dep}")

    # ------------------------------------------------------------------ #
    # 5. Artifact JSON parse + value sanity
    # ------------------------------------------------------------------ #
    print("\n[5/6] Artifact JSON parse & value sanity")
    try:
        metrics = json.loads((LAWS / "artifacts/blindtest_2026_opta_fixed/metrics_2026_opta.json").read_text())
        auroc = metrics["re_evaluation"]["all_stations"]["auroc"]
        n_pos = metrics["re_evaluation"]["all_stations"]["n_positive"]
        n_neg = metrics["re_evaluation"]["all_stations"]["n_negative"]
        print(f"  [OK] metrics AUROC(all)={auroc:.4f}  pos={n_pos} neg={n_neg}")
        if abs(auroc - 0.7089) > 1e-3 or n_pos != 2856 or n_neg != 48:
            failures.append("metrics values differ from audit anchors")
    except (KeyError, json.JSONDecodeError, OSError) as exc:
        failures.append(f"metrics parse: {exc}")

    try:
        ba = json.loads((LAWS / "calibration/artifacts/report_before_after.json").read_text())
        ece_b, ece_a = ba["ece_before"], ba["ece_after"]
        print(f"  [OK] calibration ECE {ece_b:.4f} -> {ece_a:.4f}")
        if ece_b > 0.25 or ece_a > 0.05:
            failures.append("ECE values out of expected range")
    except (KeyError, json.JSONDecodeError, OSError) as exc:
        failures.append(f"before_after parse: {exc}")

    # ------------------------------------------------------------------ #
    # 6. Summary
    # ------------------------------------------------------------------ #
    print("\n" + "=" * 64)
    if failures:
        print(f"RESULT: FAIL — {len(failures)} critical issue(s)")
        for f in failures:
            print(f"  ✗ {f}")
    else:
        print("RESULT: PASS — all critical deploy components verified")
    if warnings:
        print(f"Warnings ({len(warnings)}):")
        for w in warnings:
            print(f"  ⚠ {w}")
    print("=" * 64)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
