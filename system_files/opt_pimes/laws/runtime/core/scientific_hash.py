"""
ScientificHash v2 — deterministic ordering.

Hash identical when input identical regardless of iteration order.
"""
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any


def _tobytes(data: Any) -> bytes:
    if data is None:
        return b"\x00"
    if hasattr(data, "tobytes"):
        return data.tobytes()
    if isinstance(data, bytes):
        return data
    if isinstance(data, str):
        return data.encode()
    return str(data).encode()


def sorted_numpy_arrays(arrays: list) -> list:
    """Sort list of arrays by sha256 of each array's tobytes for determinism."""
    if not arrays:
        return arrays
    with_hashes = []
    for a in arrays:
        h = hashlib.sha256(a.tobytes() if hasattr(a, "tobytes") else str(a).encode()).hexdigest()
        with_hashes.append((h, a))
    with_hashes.sort(key=lambda x: x[0])
    return [x[1] for x in with_hashes]


def compute_scientific_hash(
    raw_dict: dict[str, Any] | None = None,
    pc3_dict: dict[str, Any] | None = None,
    tensor_list: list | None = None,
    prediction_list: list[dict] | None = None,
    evidence_list: list | None = None,
    fusion_list: list | None = None,
    station_order: list[str] | None = None,
) -> str:
    """Deterministic SHA256 over full pipeline.

    All multi-station inputs are sorted by station_code.
    Hash is deterministic across runs.
    """
    h = hashlib.sha256()
    h.update(b"PIMES-SCIENTIFIC-HASH-v2.0")

    # RAW
    h.update(b"\x01RAW")
    if raw_dict:
        for field in ("H", "D", "Z"):
            arr = raw_dict.get(field)
            if arr is not None and hasattr(arr, "tobytes"):
                h.update(arr.tobytes())
    h.update(b"\x00")

    # PC3
    h.update(b"\x02PC3")
    if pc3_dict:
        for field in ("h_pc3", "d_pc3", "z_pc3"):
            arr = pc3_dict.get(field)
            if arr is not None and hasattr(arr, "tobytes"):
                h.update(arr.tobytes())
    h.update(b"\x00")

    # TENSORS (sorted by station_code for determinism)
    h.update(b"\x03TENSOR")
    if tensor_list:
        sorted_arrays = sorted(
            [t for t in tensor_list if hasattr(t, "tobytes")],
            key=lambda x: hashlib.sha256(x.tobytes()).hexdigest(),
        )
        for arr in sorted_arrays:
            h.update(arr.tobytes())
    h.update(b"\x00")

    # PREDICTIONS (sorted by station_code)
    h.update(b"\x04PREDICTIONS")
    if prediction_list:
        sorted_preds = sorted(prediction_list, key=lambda p: p.get("station_code", ""))
        for p in sorted_preds:
            for k in sorted(p.keys()):
                h.update(k.encode())
                v = p[k]
                _update_ordered(h, v)
    h.update(b"\x00")

    # EVIDENCE (sorted by station_code)
    h.update(b"\x05EVIDENCE")
    if evidence_list:
        try:
            sorted_evidence = sorted(
                evidence_list,
                key=lambda e: getattr(e, "station_code", ""),
            )
        except TypeError:
            sorted_evidence = evidence_list
        for ev in sorted_evidence:
            _update_ordered(h, ev)
    h.update(b"\x00")

    # FUSION
    h.update(b"\x06FUSION")
    _update_ordered(h, fusion_list)
    h.update(b"\x00")

    return h.hexdigest()


def _update_ordered(h: hashlib._Hash, data: Any) -> None:
    """Update hash with data in deterministic order."""
    if data is None:
        h.update(b"\x00")
    elif hasattr(data, "tobytes"):
        h.update(data.tobytes())
    elif isinstance(data, dict):
        for k in sorted(data.keys()):
            h.update(k.encode())
            _update_ordered(h, data[k])
    elif isinstance(data, (list, tuple)):
        # Sort by station_code if possible
        if data and hasattr(data[0], "__dict__") and hasattr(data[0], "station_code"):
            data = sorted(data, key=lambda x: getattr(x, "station_code", ""))
        for item in data:
            if hasattr(item, "__dict__"):
                d = item.__dict__ if hasattr(item, "__dict__") else {}
                _update_ordered(h, d)
            else:
                _update_ordered(h, item)
    elif isinstance(data, (int, float)):
        h.update(f"{data:.15e}".encode())
    elif isinstance(data, str):
        h.update(data.encode())
    else:
        if hasattr(data, "__dict__"):
            _update_ordered(h, data.__dict__)
        else:
            h.update(str(data).encode())
