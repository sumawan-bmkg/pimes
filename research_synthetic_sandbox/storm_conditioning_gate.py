"""Isolated pre-training gate & geomagnetic storm conditioning module.

STRICT ISOLATION:
- Does NOT connect to or write to PostgreSQL `pocc`.
- Does NOT modify M0_QUORUM_THRESHOLD = 4 or notification_dispatcher.py.
- Blocks training if Kp/Dst are constant static fallback values (2.7, -12.0).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence
import numpy as np

KP_MAX = 9.0
DST_REF = 250.0
STATIC_FALLBACK_KP = 2.7
STATIC_FALLBACK_DST = -12.0


@dataclass(frozen=True)
class RegimeDecision:
    regime: str          # "quiet" | "moderate" | "storm"
    sample_weight: float
    excluded_for_precursor_init: bool
    kp_norm: float
    dst_norm: float
    ddst_dt_norm: float


def clamp01(x: float) -> float:
    return float(max(0.0, min(1.0, x)))


def normalize_geomag(kp: float, dst: float, ddst_dt: float = 0.0, ddst_scale: float = 50.0) -> tuple[float, float, float]:
    """Normalize Kp, Dst, and dDst/dt into bounded ranges ([0, 1] for Kp/Dst, [-1, 1] for dDst/dt)."""
    kp_n = clamp01(kp / KP_MAX)
    dst_n = clamp01(abs(min(dst, 0.0)) / DST_REF)
    ddst_n = float(max(-1.0, min(1.0, ddst_dt / max(ddst_scale, 1e-6))))
    return kp_n, dst_n, ddst_n


def classify_geomag_regime(
    kp: float,
    dst: float,
    ddst_dt: float = 0.0,
    exclude_pure_storm: bool = True,
) -> RegimeDecision:
    """Stratify windows into quiet / moderate / storm with exclusion or down-weighting."""
    kp_n, dst_n, ddst_n = normalize_geomag(kp, dst, ddst_dt)
    if kp <= 3.0 and dst > -30.0:
        return RegimeDecision("quiet", 1.0, False, kp_n, dst_n, ddst_n)
    if kp >= 5.0 or dst <= -50.0:
        return RegimeDecision("storm", 0.0 if exclude_pure_storm else 0.15, exclude_pure_storm, kp_n, dst_n, ddst_n)
    return RegimeDecision("moderate", 0.5, False, kp_n, dst_n, ddst_n)


def assert_not_static_cosmic_fallback(kp_series: Sequence[float], dst_series: Sequence[float]) -> None:
    """Prevent end-to-end training from static fallback (2.7, -12.0) masquerading as real variation."""
    if len(kp_series) == 0 or len(dst_series) == 0:
        raise ValueError("Empty Kp/Dst series: ingest public.geomagnetic_space_weather_daily first.")
    kp_arr = np.asarray(kp_series, dtype=float)
    dst_arr = np.asarray(dst_series, dtype=float)
    all_static = bool(np.allclose(kp_arr, STATIC_FALLBACK_KP) and np.allclose(dst_arr, STATIC_FALLBACK_DST))
    zero_var = bool(np.std(kp_arr) == 0.0 and np.std(dst_arr) == 0.0)
    if all_static or zero_var:
        raise RuntimeError(
            "BLOCKED [TEMUAN/ANOMALI]: Kp/Dst series is constant or matches static fallback (2.7, -12.0). "
            "End-to-end precursor training on real data requires active geomagnetic ingest."
        )


def compute_coi_mask(n_freqs: int, n_times: int, periods_sec: np.ndarray, dt_sec: float = 1.0, e_folding: float = np.sqrt(2.0)) -> np.ndarray:
    """Return boolean mask (n_freqs, n_times) where True indicates inside valid Cone of Influence."""
    t_edge = np.minimum(np.arange(n_times), np.arange(n_times)[::-1]) * dt_sec
    coi_period = t_edge / e_folding
    return periods_sec[:, None] <= coi_period[None, :]


def geomagnetic_penalty_loss(kp: float, dst: float, l_gap: float = 0.0, alpha: float = 0.5, beta: float = 0.1) -> float:
    """Bounded geomagnetic penalty loss term clamped to [0, 1]."""
    kp_n, dst_n, _ = normalize_geomag(kp, dst)
    raw = alpha * kp_n + (1.0 - alpha) * dst_n + beta * clamp01(l_gap)
    return clamp01(raw)


def loco_cluster_split(cluster_ids: Sequence[str], holdout_clusters: Sequence[str]) -> tuple[np.ndarray, np.ndarray]:
    """Leave-One-Cluster-Out (LOCO) split indices, e.g. isolating b1b078 and d3750a."""
    hold = set(holdout_clusters)
    train_idx = np.array([i for i, cid in enumerate(cluster_ids) if cid not in hold], dtype=int)
    test_idx = np.array([i for i, cid in enumerate(cluster_ids) if cid in hold], dtype=int)
    return train_idx, test_idx
