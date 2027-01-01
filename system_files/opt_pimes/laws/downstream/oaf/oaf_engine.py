"""
OAF V1 — Observability-Aware Evidence Fusion Engine.
"""
import math
from .spatial_kernel import haversine_distance, gaussian_distance_kernel, dobrovolsky_radius
from .station_reliability import StationReliabilityEvaluator
from .observability import ObservabilityModel

class OAFEngine:
    def __init__(self, station_registry: dict, sigma_d: float = 250.0, reliability_mode: str = "BASELINE_EQUAL_WEIGHT"):
        self.station_registry = station_registry
        self.sigma_d = sigma_d
        self.reliability_eval = StationReliabilityEvaluator(mode=reliability_mode)
        self.observability_model = ObservabilityModel(station_registry, sigma_d=sigma_d)

    def fuse_evidence(self, target_lat: float, target_lon: float, station_observations: dict, magnitude: float = None) -> dict:
        obs_diag = self.observability_model.compute_observability(target_lat, target_lon)
        r_d = dobrovolsky_radius(magnitude) if magnitude else None
        weights = []
        evidences = []
        details = []
        for stn_id, obs_data in station_observations.items():
            stn_meta = self.station_registry.get(stn_id)
            if not stn_meta:
                continue
            e_val = obs_data.get("anomaly_evidence")
            if e_val is None:
                continue
            e_val = float(e_val)
            d_km = haversine_distance(stn_meta["lat"], stn_meta["lon"], target_lat, target_lon)
            k_i = gaussian_distance_kernel(d_km, self.sigma_d)
            q_i = self.reliability_eval.evaluate_quality(stn_id, obs_data.get("telemetry_meta"))
            g_i = 1.0
            w_i = q_i * k_i * g_i
            weights.append(w_i)
            evidences.append(e_val)
            details.append({
                "station_id": stn_id,
                "lat": stn_meta["lat"],
                "lon": stn_meta["lon"],
                "distance_km": float(d_km),
                "anomaly_evidence": e_val,
                "quality_weight": float(q_i),
                "distance_weight": float(k_i),
                "composite_weight": float(w_i)
            })
        n_valid = len(evidences)
        sum_w = sum(weights)
        sum_w_sq = sum([w**2 for w in weights])
        if sum_w > 0:
            e_spatial = sum([w * e for w, e in zip(weights, evidences)]) / sum_w
            n_eff = (sum_w**2) / sum_w_sq if sum_w_sq > 0 else float(n_valid)
        else:
            e_spatial = None
            n_eff = 0.0
        status_tags = []
        if n_valid == 1:
            status_tags.append("SINGLE_STATION_EVIDENCE")
        elif n_valid == 2:
            status_tags.append("MULTI_STATION_CORROBORATED")
        elif n_valid >= 3:
            status_tags.append("SPATIAL_EVIDENCE")
        else:
            status_tags.append("NO_VALID_EVIDENCE")
        if obs_diag["observability_tier"] == "LOW":
            status_tags.append("LOW_OBSERVABILITY")
        if n_eff < 1.5 and n_valid > 1:
            status_tags.append("HIGH_UNCERTAINTY")
        oaf_status = " + ".join(status_tags)
        return {
            "spatial_evidence": float(e_spatial) if e_spatial is not None else None,
            "n_valid_stations": n_valid,
            "n_eff": float(n_eff),
            "observability_score": obs_diag["observability_score"],
            "observability_tier": obs_diag["observability_tier"],
            "nearest_station": obs_diag["nearest_station"],
            "nearest_distance_km": obs_diag["nearest_distance_km"],
            "dobrovolsky_R_D_km": float(r_d) if r_d is not None else None,
            "oaf_status": oaf_status,
            "station_details": details
        }
