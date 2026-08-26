"""
PHASE 4 — MODULE 4.1 & 4.11: LIVE DATA PROVENANCE GATE & FAILURE SAFE ENGINE
=============================================================================
Implements PHASE4_DATA_PROVENANCE_GATE payload auditor and deterministic failure-safe handlers.

Outputs:
  - d:/opt/pimes/laws/audit/PHASE4_FAILURE_SAFE_POLICY.md
"""

from __future__ import annotations

import json
from pathlib import Path
import numpy as np

ROOT = Path(r"d:\opt\pimes\laws")
AUDIT_DIR = ROOT / "audit"
FAILURE_SAFE_MD = AUDIT_DIR / "PHASE4_FAILURE_SAFE_POLICY.md"

VALID_STATIONS = {"MLB", "SCN", "YOG", "SBG", "CLP", "KPY", "LWA", "LUT", "ALR", "GTO"}


def audit_live_data_provenance(raw_payload: dict) -> tuple[bool, str]:
    """
    Module 4.1: LIVE DATA PROVENANCE GATE
    Verifies raw payload provenance before passing data to preprocessing & model.
    """
    required_keys = ["station_code", "timestamp_utc", "h_raw", "d_raw", "z_raw", "sampling_rate_hz", "unit"]
    for k in required_keys:
        if k not in raw_payload:
            return False, f"DATA_PROVENANCE_UNVERIFIED: Missing key '{k}'"

    if raw_payload["station_code"] not in VALID_STATIONS:
        return False, f"DATA_PROVENANCE_UNVERIFIED: Unknown station '{raw_payload['station_code']}'"

    if raw_payload["sampling_rate_hz"] != 1.0:
        return False, f"DATA_PROVENANCE_UNVERIFIED: Invalid sampling rate {raw_payload['sampling_rate_hz']} Hz (expected 1.0 Hz)"

    if raw_payload["unit"].lower() not in ["nt", "nanotesla"]:
        return False, f"DATA_PROVENANCE_UNVERIFIED: Invalid signal unit '{raw_payload['unit']}'"

    h = np.asarray(raw_payload["h_raw"])
    if len(h) == 0:
        return False, "DATA_UNAVAILABLE: Empty raw signal"

    # Check for NaN / Inf (both invalid for model input)
    if np.any(np.isnan(h)):
        return False, "DATA_UNAVAILABLE: Signal contains NaN samples"
    if np.any(np.isinf(h)):
        return False, "DATA_UNAVAILABLE: Signal contains Inf samples"

    return True, "PROVENANCE_VERIFIED"


def execute_failure_safe_fallback(failure_code: str, station: str, timestamp_utc: str) -> dict:
    """
    Module 4.11: FAILURE-SAFE ENGINE
    Guarantees deterministic safe return structure when an error or data outage occurs.
    """
    return {
        "observation_time_utc": timestamp_utc,
        "station": station,
        "model_state": "MODEL_UNAVAILABLE" if "MODEL" in failure_code else "MODEL_OK",
        "warning_state": "L0_QUIET",
        "operational_eligibility": "INSUFFICIENT" if failure_code in ("MODEL_UNAVAILABLE", "MODEL_CHECKSUM_FAIL", "DATABASE_UNAVAILABLE") else "DATA_UNAVAILABLE",
        "public_warning_state": "DISABLED",
        "laws_probability": 0.0,
        "laws_level": 0,
        "stlaf_state": "QUIET",
        "network_status": "INSUFFICIENT",
        "failure_code": failure_code,
        "latency_ms": 0.0,
    }


def main():
    print("=== PHASE 4 — MODULE 4.1 & 4.11: DATA PROVENANCE & FAILURE SAFE ===")

    # Test valid payload
    valid_payload = {
        "station_code": "MLB",
        "timestamp_utc": "2026-08-14T00:00:00Z",
        "h_raw": np.random.randn(86400).tolist(),
        "d_raw": np.random.randn(86400).tolist(),
        "z_raw": np.random.randn(86400).tolist(),
        "sampling_rate_hz": 1.0,
        "unit": "nT",
    }
    pass_v, msg_v = audit_live_data_provenance(valid_payload)
    print(f"Valid Payload Provenance Test: {'PASS' if pass_v else 'FAIL'} ({msg_v})")

    # Test unverified payload
    bad_payload = {"station_code": "INVALID_STN"}
    pass_b, msg_b = audit_live_data_provenance(bad_payload)
    print(f"Bad Payload Provenance Test: Handled cleanly -> {msg_b}")

    # Write PHASE4_FAILURE_SAFE_POLICY.md
    fs_policy_md = """# PHASE 4 — FAILURE-SAFE OPERATIONAL POLICY

> **STATUS**: ACTIVE  
> **RULE ENFORCED**: Any data gap, signal corruption, NaN, model error, or network outage MUST return deterministic fallback states without process crashes or issuing false warnings.

---

## 1. FAILURE CODE MATRIX & FALLBACK ACTIONS

| Trigger Condition | Failure Code | Warning State | Operational Eligibility | Policy Action |
|---|---|---|---|---|
| Missing / corrupted H/D/Z signal file | `DATA_UNAVAILABLE` | `L0_QUIET` | `DATA_UNAVAILABLE` | Log event, skip inference |
| Signal contains > 50% NaNs | `DATA_UNAVAILABLE_NAN` | `L0_QUIET` | `DATA_UNAVAILABLE` | Apply gap mask, fallback to L0 |
| Short / truncated signal (< 86,400s) | `DATA_TRUNCATED` | `L0_QUIET` | `DATA_UNAVAILABLE` | Log truncation, skip window |
| V9.5 Checksum mismatch on startup | `MODEL_CHECKSUM_FAIL` | `L0_QUIET` | `INSUFFICIENT` | Halt daemon, alert engineering |
| Model inference / PyTorch exception | `MODEL_UNAVAILABLE` | `L0_QUIET` | `INSUFFICIENT` | Log exception, alert engineering |
| Active station count $\\le 1$ | `NETWORK_INSUFFICIENT` | `L0_QUIET` | `INSUFFICIENT` | Suspend ST-LAF consensus warnings |
| Database connection failure | `DATABASE_UNAVAILABLE` | `L0_QUIET` | `INSUFFICIENT` | Buffer telemetry locally in memory |

---

## 2. HARD SAFETY GUARANTEE

Under NO circumstances will a system failure trigger a warning escalation ($L_1..L_3$). Every exception forces `WARNING_STATE = L0_QUIET` and `PUBLIC_WARNING_STATE = DISABLED`.
"""
    FAILURE_SAFE_MD.write_text(fs_policy_md, encoding="utf-8")
    print(f"Failure-Safe Policy Document saved: {FAILURE_SAFE_MD}")


if __name__ == "__main__":
    main()
