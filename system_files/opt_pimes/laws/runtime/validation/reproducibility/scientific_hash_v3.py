"""
Scientific Hash V3 — per-artifact deterministic hashes.

Generates independent hashes for every pipeline artifact.
All hashes sorted by station_code for determinism.
"""
from __future__ import annotations

import hashlib
from typing import Any


def _arr_hash(arr: Any) -> str:
    if arr is None:
        return "0" * 16
    if hasattr(arr, "tobytes"):
        return hashlib.sha256(arr.tobytes()).hexdigest()[:16]
    return hashlib.sha256(str(arr).encode()).hexdigest()[:16]


def _sorted(arrs: list) -> list:
    if not arrs:
        return arrs
    try:
        keyed = [(hashlib.sha256(a.tobytes() if hasattr(a, "tobytes") else str(a).encode()).hexdigest(), a) for a in arrs]
        return [a for _, a in sorted(keyed)]
    except Exception:
        return arrs


def raw_hash(tensors: list | None = None) -> str:
    if not tensors:
        return "0" * 16
    h = hashlib.sha256()
    h.update(b"RAW-v3")
    for arr in _sorted(tensors):
        if hasattr(arr, "tobytes"):
            h.update(arr.tobytes())
    return h.hexdigest()[:16]


def pc3_hash(pc3_signals: list | None = None) -> str:
    if not pc3_signals:
        return "0" * 16
    h = hashlib.sha256()
    h.update(b"PC3-v3")
    for sig in _sorted(pc3_signals):
        arr = np.array(getattr(sig, "h_signal", []), dtype=np.float64) if hasattr(sig, "h_signal") else np.array([])
        if arr.size:
            h.update(arr.tobytes())
    return h.hexdigest()[:16]


def tensor_hash(tensors: list | None = None) -> str:
    if not tensors:
        return "0" * 16
    h = hashlib.sha256()
    h.update(b"TENSOR-v3")
    for arr in _sorted(tensors):
        if hasattr(arr, "tobytes"):
            h.update(arr.tobytes())
    return h.hexdigest()[:16]


def prediction_hash(predictions: list[dict] | None = None) -> str:
    if not predictions:
        return "0" * 16
    h = hashlib.sha256()
    h.update(b"PREDICTION-v3")
    sorted_preds = sorted(predictions, key=lambda p: p.get("station_code", ""))
    for p in sorted_preds:
        for k in sorted(p.keys()):
            h.update(k.encode())
            h.update(str(p[k]).encode())
    return h.hexdigest()[:16]


def evidence_hash(evidence_list: list | None = None) -> str:
    if not evidence_list:
        return "0" * 16
    h = hashlib.sha256()
    h.update(b"EVIDENCE-v3")
    try:
        sorted_ev = sorted(evidence_list, key=lambda e: getattr(e, "station_code", ""))
    except Exception:
        sorted_ev = evidence_list
    for ev in sorted_ev:
        d = ev.__dict__ if hasattr(ev, "__dict__") else {}
        for k in sorted(d.keys()):
            if k == "uuid":  # Skip random UUID
                continue
            v = d[k]
            if hasattr(v, "tobytes"):
                h.update(v.tobytes())
            else:
                h.update(str(v).encode())
    return h.hexdigest()[:16]


def fusion_hash(fusion_result: Any = None) -> str:
    if fusion_result is None:
        return "0" * 16
    # FusionResult is a dataclass; convert to dict
    if hasattr(fusion_result, "__dict__"):
        d = fusion_result.__dict__
    elif isinstance(fusion_result, dict):
        d = fusion_result
    else:
        return hashlib.sha256(str(fusion_result).encode()).hexdigest()[:16]
    h = hashlib.sha256()
    h.update(b"FUSION-v3")
    for k in sorted(d.keys()):
        v = d[k]
        if k in ("timestamp", "uuid", "provenance"):
            continue
        if hasattr(v, "tobytes"):
            h.update(v.tobytes())
        else:
            h.update(str(v).encode())
    return h.hexdigest()[:16]


def alert_hash(alert_list: list | None = None) -> str:
    if not alert_list:
        return "0" * 16
    h = hashlib.sha256()
    h.update(b"ALERT-v3")
    for alert in alert_list:
        d = alert.__dict__ if hasattr(alert, "__dict__") else {}
        for k in sorted(d.keys()):
            if k == "uuid":
                continue
            h.update(str(d[k]).encode())
    return h.hexdigest()[:16]


def compute_all_hashes(
    tensors: list | None = None,
    pc3_signals: list | None = None,
    predictions: list | None = None,
    evidence_list: list | None = None,
    fusion_result: dict | None = None,
    alert_list: list | None = None,
) -> dict[str, str]:
    """Compute all per-artifact hashes. Returns dict of hash_name -> hash."""
    return {
        "raw_hash": raw_hash(tensors),
        "pc3_hash": pc3_hash(pc3_signals),
        "tensor_hash": tensor_hash(tensors),
        "prediction_hash": prediction_hash(predictions),
        "evidence_hash": evidence_hash(evidence_list),
        "fusion_hash": fusion_hash(fusion_result),
        "alert_hash": alert_hash(alert_list),
    }


def generate_report(hashes: dict[str, str]) -> str:
    lines = [
        "# ARTIFACT HASH REPORT (v3)",
        "",
        "| Artifact | Hash |",
        "|----------|------|",
    ]
    for name, h in hashes.items():
        lines.append(f"| {name} | `{h}` |")
    lines.append("")
    return "\n".join(lines)
