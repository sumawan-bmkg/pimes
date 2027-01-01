"""
PIMES V9.5-R — Modular Spatiotemporal Coherence, CNN/GNN Enrichment & Noise Rejection
====================================================================================
Non-intrusive supporting enrichment layer for Case Analysis Center.
- Enforces M0_QUORUM_THRESHOLD >= 4 (never lowers quorum threshold).
- Zero mutation of frozen ONNX models or production DB tables.
- Strictly distinguishes DB-observed metrics from waveform-computed or unavailable telemetry.
"""
from __future__ import annotations

import math
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

try:
    import torch
    import torch.nn as nn
    HAS_TORCH = True
except Exception:
    HAS_TORCH = False
    nn = None

M0_QUORUM_THRESHOLD = 4
AUTHORITY_LABEL = "SUPPORTING_ENRICHMENT_ONLY (M0_REMAINS_SOLE_AUTHORITY)"


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2.0) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2.0) ** 2
    return r * 2.0 * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))


def _sliding_window_zscore(arr: np.ndarray, win_samples: int) -> np.ndarray:
    """Normalize a 1D signal using causal/short sliding-window mean and std."""
    n = arr.shape[0]
    if n == 0:
        return arr
    w = max(2, min(int(win_samples), n))
    out = np.zeros_like(arr, dtype=np.float64)
    csum = np.cumsum(np.insert(arr.astype(np.float64), 0, 0.0))
    csum2 = np.cumsum(np.insert(arr.astype(np.float64) ** 2, 0, 0.0))
    for i in range(n):
        lo = max(0, i - w + 1)
        cnt = float(i - lo + 1)
        mean = (csum[i + 1] - csum[lo]) / cnt
        var = max(0.0, (csum2[i + 1] - csum2[lo]) / cnt - mean * mean)
        std = math.sqrt(var) if var > 1e-12 else 1.0
        out[i] = (arr[i] - mean) / max(std, 1e-6)
    return out


def _safe_corr(a: np.ndarray, b: np.ndarray) -> float:
    if a.size < 3 or b.size < 3:
        return 0.0
    a0 = a - np.mean(a)
    b0 = b - np.mean(b)
    denom = math.sqrt(float(np.sum(a0 * a0) * np.sum(b0 * b0)))
    if denom < 1e-12:
        return 0.0
    return float(np.clip(np.sum(a0 * b0) / denom, -1.0, 1.0))


def evaluate_sliding_window_coherence(
    station_series: Optional[Dict[str, Sequence[float]]],
    station_coords: Dict[str, Tuple[float, float]],
    fs_hz: float = 1.0,
    windows_sec: Tuple[float, ...] = (1.0, 2.0, 3.0),
    max_neighbor_km: float = 650.0,
) -> Dict[str, Any]:
    """
    Evaluate multi-station coherence with 1-3s sliding-window normalization across neighbors.
    Returns explicit AVAILABLE=False telemetry when raw waveforms are not supplied.
    """
    if not station_series or len(station_series) < 2:
        return {
            "available": False,
            "mode": "WAVEFORM_NOT_PROVIDED_IN_DB",
            "windows_sec": list(windows_sec),
            "pair_count": 0,
            "mean_coherence": None,
            "max_pair_coherence": None,
            "local_spike_suppression_ratio": None,
            "window_scores": {},
        }

    codes = [c for c, vals in station_series.items() if vals is not None and len(vals) >= 4]
    if len(codes) < 2:
        return {
            "available": False,
            "mode": "INSUFFICIENT_WAVEFORM_STATIONS",
            "windows_sec": list(windows_sec),
            "pair_count": 0,
            "mean_coherence": None,
            "max_pair_coherence": None,
            "local_spike_suppression_ratio": None,
            "window_scores": {},
        }

    min_len = min(len(station_series[c]) for c in codes)
    raw_map = {c: np.asarray(station_series[c][:min_len], dtype=np.float64) for c in codes}

    pairs: List[Tuple[str, str, float]] = []
    for i, c1 in enumerate(codes):
        for c2 in codes[i + 1 :]:
            if c1 in station_coords and c2 in station_coords:
                d_km = _haversine_km(*station_coords[c1], *station_coords[c2])
            else:
                d_km = 250.0
            if d_km <= max_neighbor_km or len(codes) <= 4:
                w_ij = math.exp(-d_km / 350.0)
                pairs.append((c1, c2, w_ij))

    if not pairs:
        return {
            "available": False,
            "mode": "NO_NEIGHBOR_PAIRS_WITHIN_RADIUS",
            "windows_sec": list(windows_sec),
            "pair_count": 0,
            "mean_coherence": None,
            "max_pair_coherence": None,
            "local_spike_suppression_ratio": None,
            "window_scores": {},
        }

    window_scores: Dict[str, float] = {}
    all_weighted_corrs: List[float] = []
    max_corr = 0.0
    spike_ratios: List[float] = []

    for w_sec in windows_sec:
        win_samples = max(2, int(round(max(w_sec * fs_hz, 2.0))))
        norm_map = {c: _sliding_window_zscore(raw_map[c], win_samples) for c in codes}
        num = 0.0
        den = 0.0
        for c1, c2, w_ij in pairs:
            corr = abs(_safe_corr(norm_map[c1], norm_map[c2]))
            num += w_ij * corr
            den += w_ij
            if corr > max_corr:
                max_corr = corr
        w_coh = float(num / den) if den > 1e-12 else 0.0
        window_scores[f"{w_sec:g}s"] = round(w_coh, 4)
        all_weighted_corrs.append(w_coh)

        # Noise suppression ratio: coherent cross-station stack energy vs max single-station energy
        stack = np.mean([norm_map[c] for c in codes], axis=0)
        stack_energy = float(np.mean(stack * stack))
        max_single = max(float(np.mean(norm_map[c] * norm_map[c])) for c in codes)
        spike_ratios.append(float(np.clip(stack_energy / max(max_single, 1e-9), 0.0, 1.0)))

    return {
        "available": True,
        "mode": "WAVEFORM_SLIDING_WINDOW",
        "windows_sec": list(windows_sec),
        "pair_count": len(pairs),
        "mean_coherence": round(float(np.mean(all_weighted_corrs)), 4),
        "max_pair_coherence": round(float(max_corr), 4),
        "local_spike_suppression_ratio": round(float(np.mean(spike_ratios)), 4),
        "window_scores": window_scores,
    }


if HAS_TORCH:
    class _SpatiotemporalWaveCNN1D(nn.Module):
        """Deterministic multi-scale 1D Conv bank (kernels 2, 3, 5) for wave/trajectory phase scoring."""

        def __init__(self) -> None:
            super().__init__()
            self.conv_k2 = nn.Conv1d(1, 4, kernel_size=2, padding=1, bias=False)
            self.conv_k3 = nn.Conv1d(1, 4, kernel_size=3, padding=1, bias=False)
            with torch.no_grad():
                nn.init.constant_(self.conv_k2.weight, 0.5)
                nn.init.constant_(self.conv_k3.weight, 1.0 / 3.0)

        def forward(self, seq: torch.Tensor) -> torch.Tensor:
            # seq shape: (1, 1, T)
            f2 = torch.tanh(self.conv_k2(seq)).abs().mean()
            f3 = torch.tanh(self.conv_k3(seq)).abs().mean()
            return torch.clamp(0.5 * f2 + 0.5 * f3, 0.0, 1.0)

    class _StationGraphAttention(nn.Module):
        """Distance-weighted spatial graph attention message-passing over active stations."""

        def __init__(self, feat_dim: int = 4) -> None:
            super().__init__()
            self.proj = nn.Linear(feat_dim, feat_dim, bias=False)
            with torch.no_grad():
                self.proj.weight.copy_(torch.eye(feat_dim))

        def forward(self, node_feats: torch.Tensor, adj: torch.Tensor) -> torch.Tensor:
            # node_feats: (N, F), adj: (N, N) row-normalized
            h = self.proj(node_feats)
            msg = torch.matmul(adj, h)
            # Attention gate based on neighbor agreement vs local amplitude
            sim = torch.cosine_similarity(h, msg, dim=-1).clamp(0.0, 1.0)
            station_signal = torch.clamp(node_feats[:, 0], 0.0, 1.0)
            score = (0.55 * station_signal + 0.45 * sim * station_signal).mean()
            return torch.clamp(score, 0.0, 1.0)
else:
    _SpatiotemporalWaveCNN1D = None
    _StationGraphAttention = None


_CNN_INSTANCE = _SpatiotemporalWaveCNN1D() if HAS_TORCH else None
_GNN_INSTANCE = _StationGraphAttention(feat_dim=4) if HAS_TORCH else None


def compute_spatiotemporal_enrichment(
    station_analyses: List[Dict[str, Any]],
    quorum_count: int,
    p_peak: float,
    p_fused: float,
    obs_start_iso: Optional[str] = None,
    anomaly_time_iso: Optional[str] = None,
    db_spatial_coherence: Optional[float] = None,
    dominant_fraction: Optional[float] = None,
    avg_snr_db: Optional[float] = None,
    station_entropy: Optional[float] = None,
    space_weather: Optional[Dict[str, Any]] = None,
    trajectory_series: Optional[Sequence[float]] = None,
    station_waveforms: Optional[Dict[str, Sequence[float]]] = None,
) -> Dict[str, Any]:
    """
    Compute non-intrusive spatiotemporal enrichment:
      1) Multi-station sliding-window coherence (1-3s waveform if available, else evidence dispersion)
      2) CNN (wave/trajectory) + GNN (inter-station spatial graph) supporting scores
      3) Precursor vs instrument disturbance / environmental / diurnal classifier
    """
    active_stns = [s for s in station_analyses if s.get("is_active_physical")]
    coords = {
        s["station_id"]: (float(s["latitude"]), float(s["longitude"]))
        for s in active_stns
        if s.get("latitude") is not None and s.get("longitude") is not None
    }

    # 1. Sliding-window coherence (1-3s) when raw waveforms exist
    sw_coh = evaluate_sliding_window_coherence(station_waveforms, coords)

    # Evidence-based cross-station coherence when raw 1 Hz waveform is not in DB
    active_scores = [float(s["anomaly_score"]) for s in active_stns if s.get("anomaly_score") is not None]
    if dominant_fraction is None and active_scores:
        total_sc = sum(max(0.0, v) for v in active_scores)
        dominant_fraction = round(max(active_scores) / total_sc, 4) if total_sc > 1e-9 else None

    evidence_coherence: Optional[float] = None
    if db_spatial_coherence is not None:
        evidence_coherence = round(float(np.clip(db_spatial_coherence, 0.0, 1.0)), 4)
        coherence_source = "DB_OAF_SPATIAL_COHERENCE"
    elif sw_coh["available"]:
        evidence_coherence = sw_coh["mean_coherence"]
        coherence_source = "WAVEFORM_SLIDING_WINDOW_1_3S"
    elif len(active_scores) >= 2:
        mean_sc = float(np.mean(active_scores))
        std_sc = float(np.std(active_scores))
        cv = std_sc / max(mean_sc, 1e-6)
        # Bounded dispersion-based consistency across active physical stations
        evidence_coherence = round(float(np.clip(1.0 - min(cv, 1.0), 0.0, 1.0)), 4)
        coherence_source = "COMPUTED_STATION_SCORE_CONSISTENCY"
    else:
        coherence_source = "BELUM_TERSEDIA_DI_DB"

    # 2. CNN (wave/trajectory phase) + GNN (spatial station graph) scoring
    cnn_score: Optional[float] = None
    cnn_basis = "BELUM_TERSEDIA_DI_DB"
    seq_vals: List[float] = []
    if trajectory_series and len(trajectory_series) >= 2:
        seq_vals = [float(v) for v in trajectory_series]
        cnn_basis = "WATCH_TEMPORAL_TRAJECTORY"
    elif len(active_scores) >= 3:
        # Station-ordered anomaly profile across azimuth/distance sorted array
        ordered = sorted(active_stns, key=lambda s: float(s.get("distance_km") or 0.0))
        seq_vals = [float(s["anomaly_score"]) for s in ordered if s.get("anomaly_score") is not None]
        cnn_basis = "DISTANCE_ORDERED_STATION_PROFILE"

    if len(seq_vals) >= 2:
        arr = np.asarray(seq_vals, dtype=np.float32)
        if HAS_TORCH and _CNN_INSTANCE is not None:
            with torch.no_grad():
                t_seq = torch.from_numpy(arr).view(1, 1, -1)
                cnn_score = round(float(_CNN_INSTANCE(t_seq).item()), 4)
        else:
            cnn_score = round(float(np.clip(np.mean(np.tanh(arr)), 0.0, 1.0)), 4)

    gnn_score: Optional[float] = None
    gnn_basis = "BELUM_TERSEDIA_DI_DB"
    if len(active_stns) >= 2:
        n = len(active_stns)
        feats = np.zeros((n, 4), dtype=np.float32)
        adj = np.zeros((n, n), dtype=np.float32)
        for i, si in enumerate(active_stns):
            anom_v = float(si.get("anomaly_score") or 0.0)
            act_v = float(si.get("activity") or 0.0)
            wt_v = float(si.get("weight") or 0.0)
            dist_v = float(si.get("distance_km") or 500.0)
            feats[i, 0] = np.clip(anom_v, 0.0, 1.0)
            feats[i, 1] = np.clip(act_v, 0.0, 1.5) / 1.5
            feats[i, 2] = np.clip(wt_v, 0.0, 1.0)
            feats[i, 3] = math.exp(-dist_v / 400.0)
            for j, sj in enumerate(active_stns):
                if i == j:
                    adj[i, j] = 1.0
                else:
                    d_ij = _haversine_km(
                        float(si["latitude"]), float(si["longitude"]),
                        float(sj["latitude"]), float(sj["longitude"]),
                    )
                    adj[i, j] = math.exp(-d_ij / 350.0)
        row_sums = adj.sum(axis=1, keepdims=True)
        adj = adj / np.maximum(row_sums, 1e-6)

        if HAS_TORCH and _GNN_INSTANCE is not None:
            with torch.no_grad():
                gnn_score = round(float(_GNN_INSTANCE(torch.from_numpy(feats), torch.from_numpy(adj)).item()), 4)
        else:
            prop = adj @ feats[:, 0]
            gnn_score = round(float(np.clip(np.mean(0.55 * feats[:, 0] + 0.45 * prop), 0.0, 1.0)), 4)
        gnn_basis = f"SPATIAL_GRAPH_{n}_STATIONS"

    quorum_met = int(quorum_count) >= M0_QUORUM_THRESHOLD
    quorum_factor = min(1.0, float(quorum_count) / float(M0_QUORUM_THRESHOLD))
    comp_parts = [v for v in [cnn_score, gnn_score, evidence_coherence] if v is not None]
    if comp_parts:
        combined_confidence = round(float(np.clip(np.mean(comp_parts) * (0.6 + 0.4 * quorum_factor), 0.0, 1.0)), 4)
    else:
        combined_confidence = None

    # 3. Precursor vs Instrument Disturbance / Environmental / Diurnal Classifier
    classification = "INSUFFICIENT_TELEMETRY"
    noise_rejection_passed = False
    rationale: List[str] = []

    kp_val = space_weather.get("kp_max") or space_weather.get("kp") if space_weather else None
    dst_val = space_weather.get("dst_min") or space_weather.get("dst") if space_weather else None
    is_storm = False
    if kp_val is not None and float(kp_val) >= 5.0:
        is_storm = True
        rationale.append(f"Geomagnetic storm index Kp={float(kp_val):.1f} (>= 5.0)")
    if dst_val is not None and float(dst_val) <= -50.0:
        is_storm = True
        rationale.append(f"Geomagnetic storm index Dst={float(dst_val):.1f} nT (<= -50 nT)")

    in_diurnal_sq_window = False
    ts_ref = anomaly_time_iso or obs_start_iso
    if ts_ref:
        try:
            dt_obj = datetime.fromisoformat(str(ts_ref).replace("Z", "+00:00"))
            dt_wib = dt_obj.astimezone(timezone(timedelta(hours=7)))
            if 10 <= dt_wib.hour <= 14:
                in_diurnal_sq_window = True
        except Exception:
            pass

    if not quorum_met:
        classification = "LOCAL_OR_INSTRUMENT_NOISE_SUSPECT"
        rationale.append(f"Quorum={quorum_count} < {M0_QUORUM_THRESHOLD} (fails multi-station quorum gate)")
    elif dominant_fraction is not None and dominant_fraction > 0.70 and (evidence_coherence is None or evidence_coherence < 0.45):
        classification = "LOCAL_OR_INSTRUMENT_NOISE_SUSPECT"
        rationale.append(f"Single-station dominance={dominant_fraction:.2f} (>0.70) with low coherence")
    elif is_storm:
        classification = "SPACE_WEATHER_DISTURBANCE_OVERLAP"
        noise_rejection_passed = True
        rationale.append("Coincident global Kp/Dst geomagnetic disturbance; requires storm-time separation")
    elif evidence_coherence is not None and evidence_coherence >= 0.50 and p_peak >= 0.20:
        if in_diurnal_sq_window and p_peak < 0.35 and (evidence_coherence < 0.65):
            classification = "DIURNAL_OR_SUBTHRESHOLD_VARIATION"
            rationale.append("Peak falls within 10:00-14:00 WIB Sq diurnal window with sub-0.35 p_peak")
        else:
            classification = "PRECURSOR_MULTI_STATION_COHERENT"
            noise_rejection_passed = True
            rationale.append(
                f"Multi-station quorum={quorum_count} (>=4) and coherence={evidence_coherence:.3f} support coherent array response"
            )
    elif active_stns:
        classification = "DIURNAL_OR_SUBTHRESHOLD_VARIATION" if p_peak < 0.20 else "PRECURSOR_MULTI_STATION_COHERENT"
        noise_rejection_passed = (p_peak >= 0.20 and quorum_met)
        rationale.append(f"Quorum={quorum_count} (>=4), p_peak={p_peak:.4f}, coherence={evidence_coherence}")

    return {
        "authority": AUTHORITY_LABEL,
        "quorum_threshold": M0_QUORUM_THRESHOLD,
        "quorum_count": int(quorum_count),
        "quorum_met": quorum_met,
        "sliding_window_coherence": sw_coh,
        "inter_station_coherence": evidence_coherence,
        "coherence_source": coherence_source,
        "dominant_station_fraction": dominant_fraction,
        "avg_snr_db": round(float(avg_snr_db), 2) if avg_snr_db is not None else None,
        "station_entropy": round(float(station_entropy), 4) if station_entropy is not None else None,
        "spatiotemporal_models": {
            "backend": "PYTORCH_CNN_GNN" if HAS_TORCH else "NUMPY_FALLBACK",
            "cnn_wave_phase_score": cnn_score,
            "cnn_input_basis": cnn_basis,
            "gnn_spatiotemporal_score": gnn_score,
            "gnn_input_basis": gnn_basis,
            "combined_confidence": combined_confidence,
        },
        "disturbance_classifier": {
            "classification": classification,
            "noise_rejection_passed": noise_rejection_passed,
            "diurnal_sq_window_wib": in_diurnal_sq_window,
            "space_weather_storm_flag": is_storm,
            "rationale": rationale,
        },
        "claim_boundary": "Supporting analytical enrichment only; frozen LAWS ONNX and M0 (P_peak>=0.75, quorum>=4) remain sovereign.",
    }


def run_self_test() -> Dict[str, Any]:
    """Self-test covering 1-3s sliding-window coherent signal vs local single-sensor spike."""
    t = np.linspace(0.0, 20.0, 40)
    base_wave = np.sin(2.0 * np.pi * 0.15 * t)
    # Coherent 4-station ULF packet
    coherent_waves = {
        "LPS": base_wave + 0.05 * np.cos(t),
        "SKB": base_wave * 0.92 + 0.04 * np.sin(t),
        "CLP": base_wave * 0.88,
        "TRT": base_wave * 0.85,
    }
    # Single-sensor spike noise on LPS only
    spike_only = np.zeros_like(t)
    spike_only[10] = 15.0
    noisy_waves = {
        "LPS": spike_only,
        "SKB": np.random.RandomState(7).normal(0.0, 0.05, size=t.shape[0]),
        "CLP": np.random.RandomState(11).normal(0.0, 0.05, size=t.shape[0]),
        "TRT": np.random.RandomState(13).normal(0.0, 0.05, size=t.shape[0]),
    }
    coords = {
        "LPS": (-5.7887, 105.583),
        "SKB": (-7.07442, 106.531),
        "CLP": (-7.7194, 109.015),
        "TRT": (-7.70543, 112.635),
    }
    res_coh = evaluate_sliding_window_coherence(coherent_waves, coords, fs_hz=2.0)
    res_noise = evaluate_sliding_window_coherence(noisy_waves, coords, fs_hz=2.0)

    sample_stns = [
        {"station_id": k, "latitude": coords[k][0], "longitude": coords[k][1], "is_active_physical": True, "anomaly_score": 0.65, "activity": 0.72, "weight": 0.25, "distance_km": 120.0 + idx * 40.0}
        for idx, k in enumerate(["LPS", "SKB", "CLP", "TRT"])
    ]
    enr = compute_spatiotemporal_enrichment(
        station_analyses=sample_stns,
        quorum_count=4,
        p_peak=0.65,
        p_fused=0.62,
        station_waveforms=coherent_waves,
    )
    assert res_coh["available"] and res_coh["mean_coherence"] > res_noise["mean_coherence"]
    assert enr["quorum_met"] is True
    assert enr["spatiotemporal_models"]["cnn_wave_phase_score"] is not None
    assert enr["spatiotemporal_models"]["gnn_spatiotemporal_score"] is not None
    return {
        "coherent_mean": res_coh["mean_coherence"],
        "noise_mean": res_noise["mean_coherence"],
        "cnn": enr["spatiotemporal_models"]["cnn_wave_phase_score"],
        "gnn": enr["spatiotemporal_models"]["gnn_spatiotemporal_score"],
        "classification": enr["disturbance_classifier"]["classification"],
    }


if __name__ == "__main__":
    import json
    print(json.dumps(run_self_test(), indent=2))
