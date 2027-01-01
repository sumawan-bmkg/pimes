"""
Scientific comparator — compares two ArtifactCollections.
Every metric computed, every deviation flagged.
"""
import hashlib
from dataclasses import dataclass, field
from typing import Any

import numpy as np

from .legacy_extractor import ArtifactCollection
from .config import TOL_PROB, TOL_MAG, TOL_AZ_DEG, TOL_TENSOR


@dataclass
class ComparisonResult:
    """Per-artifact comparison with full metrics."""
    name: str = ""
    shape_match: bool = False
    dtype_match: bool = False
    checksum_match: bool = False
    allclose: bool = False
    max_abs_error: float = -1.0
    rmse: float = -1.0
    mean_diff: float = -1.0
    std_diff: float = -1.0
    correlation: float = -1.0
    legacy_value: float = -1.0
    new_value: float = -1.0
    delta: float = -1.0
    passed: bool = False
    tolerance: float = -1.0
    details: str = ""

    @property
    def status(self) -> str:
        return "PASS" if self.passed else "FAIL"


@dataclass
class CertificationRow:
    """One row in the equivalence matrix."""
    station: str = ""
    date: str = ""
    scenario: str = ""
    tensor_passed: bool = False
    prob_passed: bool = False
    mag_passed: bool = False
    azimuth_passed: bool = False
    all_passed: bool = False
    prob_delta: float = -1.0
    mag_delta: float = -1.0
    az_delta: float = -1.0
    tensor_allclose: bool = False
    details: str = ""


def compare_tensors(
    legacy: ArtifactCollection,
    new: ArtifactCollection,
    name: str = "tensor",
) -> ComparisonResult:
    """Compare two numpy arrays with all metrics."""
    r = ComparisonResult(name=name)

    try:
        l_arr = getattr(legacy, "tensor", None)
        n_arr = getattr(new, "tensor", None)

        if l_arr is None or n_arr is None:
            r.details = f"{name} is None"
            return r

        if not isinstance(l_arr, np.ndarray) or not isinstance(n_arr, np.ndarray):
            r.details = "not ndarray"
            return r

        r.shape_match = l_arr.shape == n_arr.shape
        r.dtype_match = str(l_arr.dtype) == str(n_arr.dtype)
        r.checksum_match = hashlib.sha256(l_arr.tobytes()).hexdigest() == hashlib.sha256(n_arr.tobytes()).hexdigest()

        if r.shape_match:
            r.allclose = np.allclose(l_arr, n_arr, atol=TOL_TENSOR)
            diff = l_arr.astype(np.float64) - n_arr.astype(np.float64)
            r.max_abs_error = float(np.max(np.abs(diff)))
            r.rmse = float(np.sqrt(np.mean(diff**2)))
            r.mean_diff = float(np.mean(diff))
            r.std_diff = float(np.std(diff))
            # Correlation
            lf = l_arr.flatten().astype(np.float64)
            nf = n_arr.flatten().astype(np.float64)
            if np.std(lf) > 0 and np.std(nf) > 0:
                r.correlation = float(np.corrcoef(lf, nf)[0, 1])
            else:
                r.correlation = 1.0 if np.allclose(lf, nf) else 0.0
            r.passed = r.allclose
        else:
            r.details = f"shape mismatch: {l_arr.shape} vs {n_arr.shape}"
    except Exception as e:
        r.details = f"error: {e}"

    return r


def compare_scalar(
    legacy_val: float,
    new_val: float,
    name: str = "scalar",
    tolerance: float = 1e-6,
) -> ComparisonResult:
    """Compare two scalar values."""
    r = ComparisonResult(name=name, tolerance=tolerance)
    r.legacy_value = float(legacy_val)
    r.new_value = float(new_val)
    r.delta = abs(r.legacy_value - r.new_value)
    r.passed = r.delta < tolerance
    if not r.passed:
        r.details = f"delta={r.delta:.2e} > tol={tolerance:.2e}"
    return r


def compare_predictions(
    legacy: ArtifactCollection,
    new: ArtifactCollection,
) -> dict:
    """Compare prediction outputs."""
    fields = {
        "detection_prob": (TOL_PROB, "Probability"),
        "detection_class": (0, "Class"),
        "azimuth_deg": (TOL_AZ_DEG, "Azimuth"),
        "gate_value": (TOL_MAG, "Gate"),
    }
    results = {}
    for field_name, (tol, label) in fields.items():
        lv = getattr(legacy, field_name, 0.0)
        nv = getattr(new, field_name, 0.0)
        results[field_name] = compare_scalar(lv, nv, name=label, tolerance=tol)
    return results


def build_certification_row(
    station: str,
    date: str,
    scenario: str,
    legacy: ArtifactCollection,
    new: ArtifactCollection,
) -> CertificationRow:
    """Compare one day's full pipeline output."""
    row = CertificationRow(station=station, date=date, scenario=scenario)

    # Tensor
    tensor_cmp = compare_tensors(legacy, new)
    row.tensor_passed = tensor_cmp.passed
    row.tensor_allclose = tensor_cmp.allclose

    # Predictions
    preds = compare_predictions(legacy, new)
    row.prob_passed = preds.get("detection_prob", ComparisonResult()).passed
    row.prob_delta = preds.get("detection_prob", ComparisonResult()).delta
    row.azimuth_passed = preds.get("azimuth_deg", ComparisonResult()).passed
    row.az_delta = preds.get("azimuth_deg", ComparisonResult()).delta
    row.mag_passed = preds.get("gate_value", ComparisonResult()).passed
    row.mag_delta = preds.get("gate_value", ComparisonResult()).delta

    row.all_passed = all([
        row.tensor_passed,
        row.prob_passed,
        row.azimuth_passed,
        row.mag_passed,
    ])

    if not row.all_passed:
        fails = []
        if not row.tensor_passed:
            fails.append(f"tensor(allclose={tensor_cmp.allclose}, rmse={tensor_cmp.rmse:.2e})")
        if not row.prob_passed:
            fails.append(f"prob(delta={row.prob_delta:.2e})")
        if not row.azimuth_passed:
            fails.append(f"azimuth(delta={row.az_delta:.2e})")
        if not row.mag_passed:
            fails.append(f"gate(delta={row.mag_delta:.2e})")
        row.details = "; ".join(fails)

    return row
