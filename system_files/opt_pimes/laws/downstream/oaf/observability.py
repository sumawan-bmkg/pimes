"""
OAF V1 — Spatial Observability Model.
"""
import math
from .spatial_kernel import haversine_distance, gaussian_distance_kernel

class ObservabilityModel:
    def __init__(self, station_registry: dict, sigma_d: float = 250.0):
        self.station_registry = station_registry
        self.sigma_d = sigma_d

    def compute_observability(self, target_lat: float, target_lon: float, active_stations: list = None) -> dict:
        if active_stations is None:
            active_stations = [s for s, m in self.station_registry.items() if m.get("active", False)]
        distances = []
        kernel_weights = []
        for stn_id in active_stations:
            meta = self.station_registry.get(stn_id)
            if not meta:
                continue
            d = haversine_distance(meta["lat"], meta["lon"], target_lat, target_lon)
            k = gaussian_distance_kernel(d, self.sigma_d)
            distances.append((stn_id, d))
            kernel_weights.append(k)
        if not distances:
            return {
                "observability_score": 0.0,
                "observability_tier": "LOW",
                "nearest_station": "NONE",
                "nearest_distance_km": 9999.0,
                "active_station_count": 0,
                "effective_network_density": 0.0
            }
        distances.sort(key=lambda x: x[1])
        nearest_stn, min_d = distances[0]
        sum_k = sum(kernel_weights)
        obs_score = 1.0 - math.exp(-sum_k)
        if obs_score >= 0.70 or min_d <= 150.0:
            tier = "HIGH"
        elif obs_score >= 0.35 or min_d <= 300.0:
            tier = "MEDIUM"
        else:
            tier = "LOW"
        return {
            "observability_score": float(obs_score),
            "observability_tier": tier,
            "nearest_station": nearest_stn,
            "nearest_distance_km": float(min_d),
            "active_station_count": len(distances),
            "effective_network_density": float(sum_k)
        }
