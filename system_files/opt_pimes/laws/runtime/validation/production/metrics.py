"""
Metrics engine — computes all comparison metrics between two artifact sets.
"""
from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass
from typing import Any

import numpy as np


@dataclass
class MetricResult:
    """Single metric comparison between two arrays/values."""
    name: str = ""
    shape_match: bool = False
    dtype_match: bool = False
    checksum_match: bool = False
    rmse: float = -1.0
    mae: float = -1.0
    max_diff: float = -1.0
    mean_diff: float = -1.0
    pearson: float = -1.0
    cosine_sim: float = -1.0
    passed: bool = False
    details: str = ""


def compare_array_pair(
    legacy: np.ndarray | None,
    new: np.ndarray | None,
    name: str = "",
    rtol: float = 1e-6,
    atol: float = 1e-6,
) -> MetricResult:
    """Full metric suite comparison for two arrays."""
    r = MetricResult(name=name)

    if legacy is None or new is None:
        r.details = f"{'legacy' if legacy is None else 'new'} is None"
        return r

    if not isinstance(legacy, np.ndarray) or not isinstance(new, np.ndarray):
        r.details = "non-ndarray"
        return r

    r.shape_match = legacy.shape == new.shape
    r.dtype_match = str(legacy.dtype) == str(new.dtype)
    r.checksum_match = _checksum(legacy) == _checksum(new)

    if not r.shape_match:
        r.details = f"shape: {legacy.shape} vs {new.shape}"
        return r

    lf = legacy.astype(np.float64).flatten()
    nf = new.astype(np.float64).flatten()
    diff = lf - nf
    abs_diff = np.abs(diff)

    r.rmse = float(np.sqrt(np.mean(diff**2)))
    r.mae = float(np.mean(abs_diff))
    r.max_diff = float(np.max(abs_diff))
    r.mean_diff = float(np.mean(diff))

    # Pearson correlation
    ls, ns = np.std(lf), np.std(nf)
    if ls > 0 and ns > 0:
        r.pearson = float(np.corrcoef(lf, nf)[0, 1])
    elif np.allclose(lf, nf):
        r.pearson = 1.0
    else:
        r.pearson = 0.0

    # Cosine similarity
    lnorm = np.linalg.norm(lf)
    nnorm = np.linalg.norm(nf)
    if lnorm > 0 and nnorm > 0:
        r.cosine_sim = float(np.dot(lf, nf) / (lnorm * nnorm))
    elif np.allclose(lf, nf):
        r.cosine_sim = 1.0
    else:
        r.cosine_sim = 0.0

    r.passed = bool(np.allclose(lf, nf, rtol=rtol, atol=atol))
    return r


def compare_scalar_pair(
    legacy: float | int | None,
    new: float | int | None,
    name: str = "",
    tolerance: float = 1e-6,
) -> MetricResult:
    """Compare two scalar values."""
    r = MetricResult(name=name)
    if legacy is None or new is None:
        r.details = f"{'legacy' if legacy is None else 'new'} is None"
        return r

    r.shape_match = True
    r.dtype_match = True
    r.checksum_match = _checksum(str(legacy)) == _checksum(str(new))

    lv, nv = float(legacy), float(new)
    d = abs(lv - nv)
    r.max_diff = d
    r.rmse = d
    r.mae = d
    r.passed = d < tolerance
    r.pearson = 1.0 if d < tolerance else 0.0
    r.cosine_sim = 1.0 if d < tolerance else 0.0
    return r


def _checksum(obj: Any) -> str:
    """Fast SHA256 checksum."""
    if isinstance(obj, np.ndarray):
        return hashlib.sha256(obj.tobytes()).hexdigest()[:16]
    return hashlib.sha256(str(obj).encode()).hexdigest()[:16]
