"""
OAF V1 — Geodesic Distance and Spatial Kernel Module.
"""
import math

def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371.0088
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)
    a = math.sin(delta_phi / 2.0)**2 + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2.0)**2
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return R * c

def gaussian_distance_kernel(d_km: float, sigma_d: float = 250.0) -> float:
    if sigma_d <= 0:
        return 0.0
    return math.exp(- (d_km / sigma_d)**2)

def dobrovolsky_radius(magnitude: float) -> float:
    if magnitude is None or magnitude <= 0:
        return None
    return 10.0**(0.43 * float(magnitude))
