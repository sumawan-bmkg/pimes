"""
PIMES V9.5-R Case Analysis Center — Forensic Engine
Frozen Scientific Reference & Authoritative 24-Station Canonical Network Lineage
"""
import os, sys, json, hashlib, math, re
from datetime import datetime, timezone, date, timedelta
from typing import Dict, Any, List, Optional, Tuple

# Expected Frozen Scientific Hashes
EXPECTED_LAWS_HASH = "57085b6850a87d74361177d1142e3d4f6865d5c835e27b9e9776292e7b8da818"
EXPECTED_STLAF_HASH = "4b28193b21be66745344f1d1cbd10258fcc079996b811432cd2ee61db52389e9"
EXPECTED_REGISTRY_HASH = "a5c7fdc56608527c446b16844b5afcc261dec8284d6cd4611d3c5fef65ed3324"
EXPECTED_PRIORS_HASH = "2dfd6133086a93f322db1a396fe1566d1771e4a5bed972ad5090db8b1ad89015"

STLAF_GLOBAL_THRESHOLD = 0.3714
M0_WATCH_THRESHOLD = 0.20
M0_FORMAL_THRESHOLD = 0.75
M0_QUORUM_THRESHOLD = 4

# Authoritative 24-Station Canonical Network Registry
CANONICAL_24_STATIONS = [
    "ALR", "LUT", "LWK", "PLU", "AMB", "TRT", "GTO", "SMI", "TND", "YOG", 
    "TNT", "TRD", "CLP", "SRO", "SKB", "SRG", "LPS", "LWA", "KPY", "JYP", 
    "SCN", "GSI", "MLB", "SBG"
]

# Current Dynamic Observational Data Subsets
DATA_READY_13_STATIONS = [
    "ALR", "AMB", "CLP", "GTO", "LPS", "LUT", "LWK", "MLB", "PLU", "SKB", "TNT", "TRT", "YOG"
]
ACTIVE_13_STATIONS = DATA_READY_13_STATIONS  # Backward-compatible alias

DATA_UNAVAILABLE_11_STATIONS = [
    "GSI", "JYP", "KPY", "LWA", "SBG", "SCN", "SMI", "SRG", "SRO", "TND", "TRD"
]

FORENSIC_CONTROL_STATIONS = ["SRG", "KPY"]

def get_registry_path() -> str:
    candidates = [
        "/opt/pimes/config/canonical_station_registry.json",
        os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config", "canonical_station_registry.json"),
        "d:/opt/pimes/config/canonical_station_registry.json"
    ]
    for c in candidates:
        if os.path.exists(c):
            return c
    return candidates[0]

def load_canonical_registry() -> Tuple[Dict[str, Any], str, bool]:
    path = get_registry_path()
    if not os.path.exists(path):
        raise FileNotFoundError(f"Canonical station registry not found at {path}")
    with open(path, "rb") as f:
        content = f.read()
        sha = hashlib.sha256(content).hexdigest()
    data = json.loads(content.decode("utf-8"))
    is_valid = (sha == EXPECTED_REGISTRY_HASH)
    return data, sha, is_valid

def get_canonical_station_registry() -> List[Dict[str, Any]]:
    """
    Authoritative single service returning all 24 canonical network stations
    with real-time dynamic data availability status.
    """
    raw_data, sha, is_valid = load_canonical_registry()
    stations_list = raw_data.get("stations", [])
    
    registry = []
    for s in stations_list:
        sid = s.get("station_id")
        is_ready = sid in DATA_READY_13_STATIONS
        is_control = sid in FORENSIC_CONTROL_STATIONS
        
        if is_ready:
            data_status = "DATA_READY"
            obs_status = "CONTINUOUS_MONITORING"
            eval_status = "EVALUABLE"
        elif is_control:
            data_status = "CONTROL_ONLY"
            obs_status = "FORENSIC_CONTROL_MONITORING"
            eval_status = "CONTROL_BENCHMARK"
        else:
            data_status = "DATA_NOT_AVAILABLE"
            obs_status = "AWAITING_INTEGRATION"
            eval_status = "NOT_EVALUABLE_IN_PRODUCTION_DATASET"
        
        registry.append({
            "station_id": sid,
            "canonical_name": s.get("canonical_name", sid),
            "region": s.get("region", "INDONESIA"),
            "latitude": float(s.get("latitude", 0.0)),
            "longitude": float(s.get("longitude", 0.0)),
            "elevation_m": float(s.get("elevation_m", 0.0)),
            "hardware": s.get("hardware", "Tri-Axial Fluxgate Magnetometer"),
            "sampling_rate_hz": s.get("sampling_rate_hz", 1),
            "model_token": s.get("model_token", sid),
            "embedding_index": s.get("embedding_index"),
            "token_type": s.get("token_type", "DIRECT"),
            "registry_status": "CANONICAL",
            "data_status": data_status,
            "is_canonical": True,
            "is_data_ready": is_ready,
            "is_control": is_control,
            "observation_window_status": obs_status,
            "evaluability_status": eval_status
        })
    return registry

def get_station_network_summary() -> Dict[str, Any]:
    """Get high-level 24-station network metrics."""
    reg = get_canonical_station_registry()
    total = len(reg)
    ready = sum(1 for s in reg if s["is_data_ready"])
    unavailable = total - ready
    controls = sum(1 for s in reg if s["is_control"])
    
    return {
        "network_total": total,
        "data_ready": ready,
        "data_unavailable": unavailable,
        "forensic_controls": controls,
        "banner_registered": f"{total}/{total} NETWORK REGISTERED",
        "banner_ready": f"{ready}/{total} DATA READY",
        "scientific_claim": "PIMES V9.5-R maintains a canonical network registry of 24 geomagnetic stations. At the current production snapshot, observational data are available from 13 stations. The remaining registered stations are retained in the canonical network for progressive data integration and are not treated as observational contributors until valid production data become available."
    }

# WGS-84 Great Circle & Geodesic Calculations
WGS84_A = 6378137.0 # meters (equatorial radius)
WGS84_F = 1 / 298.257223563 # flattening
WGS84_B = 6356752.314245 # polar radius

def haversine_distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in kilometers using Haversine formula on spherical Earth."""
    r = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlam = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2)**2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlam / 2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return r * c

def vincenty_distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """WGS-84 Geodesic distance in kilometers using Vincenty formula."""
    if abs(lat1 - lat2) < 1e-9 and abs(lon1 - lon2) < 1e-9:
        return 0.0
    a = WGS84_A
    b = WGS84_B
    f = WGS84_F
    
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    u1 = math.atan((1 - f) * math.tan(phi1))
    u2 = math.atan((1 - f) * math.tan(phi2))
    L = math.radians(lon2 - lon1)
    
    sin_u1 = math.sin(u1)
    cos_u1 = math.cos(u1)
    sin_u2 = math.sin(u2)
    cos_u2 = math.cos(u2)
    
    lam = L
    for _ in range(100):
        sin_lam = math.sin(lam)
        cos_lam = math.cos(lam)
        sin_sigma = math.sqrt((cos_u2 * sin_lam)**2 + (cos_u1 * sin_u2 - sin_u1 * cos_u2 * cos_lam)**2)
        if sin_sigma == 0:
            return 0.0
        cos_sigma = sin_u1 * sin_u2 + cos_u1 * cos_u2 * cos_lam
        sigma = math.atan2(sin_sigma, cos_sigma)
        sin_alpha = (cos_u1 * cos_u2 * sin_lam) / sin_sigma
        cos2_alpha = 1 - sin_alpha**2
        cos2_sigma_m = cos_sigma - (2 * sin_u1 * sin_u2 / cos2_alpha) if cos2_alpha != 0 else 0
        
        C = (f / 16) * cos2_alpha * (4 + f * (4 - 3 * cos2_alpha))
        lam_prev = lam
        lam = L + (1 - C) * f * sin_alpha * (sigma + C * sin_sigma * (cos2_sigma_m + C * cos_sigma * (-1 + 2 * cos2_sigma_m**2)))
        if abs(lam - lam_prev) < 1e-12:
            break
    
    u_sq = cos2_alpha * (a**2 - b**2) / (b**2)
    A = 1 + (u_sq / 16384) * (4096 + u_sq * (-768 + u_sq * (320 - 175 * u_sq)))
    B = (u_sq / 1024) * (256 + u_sq * (-128 + u_sq * (74 - 47 * u_sq)))
    delta_sigma = B * sin_sigma * (cos2_sigma_m + 0.25 * B * (cos_sigma * (-1 + 2 * cos2_sigma_m**2) - (B / 6) * cos2_sigma_m * (-3 + 4 * sin_sigma**2) * (-3 + 4 * cos2_sigma_m**2)))
    s = b * A * (sigma - delta_sigma)
    return s / 1000.0

def initial_bearing_deg(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Initial bearing from (lat1, lon1) to (lat2, lon2) in degrees (0-360)."""
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dlam = math.radians(lon2 - lon1)
    y = math.sin(dlam) * math.cos(phi2)
    x = math.cos(phi1) * math.sin(phi2) - math.sin(phi1) * math.cos(phi2) * math.cos(dlam)
    b = math.degrees(math.atan2(y, x))
    return (b + 360.0) % 360.0

def generate_deterministic_case_id(analysis_date_str: str, anomaly_id: str, scope: str, station_ids: List[str], version: str = "v1") -> str:
    """Generate reproducible immutable Case ID in format CASE-YYYYMMDD-XXXXXXXX."""
    d_clean = analysis_date_str.replace("-", "")[:8]
    seed_str = f"{d_clean}|{anomaly_id or ''}|{scope}|{','.join(sorted(station_ids))}|{version}"
    h = hashlib.sha256(seed_str.encode("utf-8")).hexdigest()[:8].upper()
    return f"CASE-{d_clean}-{h}"

def generate_circle_geojson(center_lat: float, center_lon: float, radius_km: float, num_points: int = 72) -> List[List[float]]:
    """Generate GeoJSON polygon coordinates for a circle on WGS-84 sphere."""
    coordinates = []
    r_earth = 6371.0
    d_r = radius_km / r_earth
    lat_rad = math.radians(center_lat)
    lon_rad = math.radians(center_lon)
    
    for i in range(num_points + 1):
        bearing = math.radians((i * 360.0) / num_points)
        pt_lat = math.asin(math.sin(lat_rad) * math.cos(d_r) + math.cos(lat_rad) * math.sin(d_r) * math.cos(bearing))
        pt_lon = lon_rad + math.atan2(
            math.sin(bearing) * math.sin(d_r) * math.cos(lat_rad),
            math.cos(d_r) - math.sin(lat_rad) * math.sin(pt_lat)
        )
        coordinates.append([round(math.degrees(pt_lon), 6), round(math.degrees(pt_lat), 6)])
    return coordinates

def evaluate_case_verdict(m0_status: str, p_peak: float, p_fused: float, quorum: int, formal_warning: bool, gt_matched: bool) -> str:
    """Determine forensic verdict based strictly on operational evidence."""
    if formal_warning or (p_peak >= M0_FORMAL_THRESHOLD and quorum >= M0_QUORUM_THRESHOLD):
        if gt_matched:
            return "FORMAL_WARNING_GT_MATCHED"
        return "FORMAL_WARNING"
    
    if m0_status == "WATCH" or p_peak >= M0_WATCH_THRESHOLD or p_fused >= M0_WATCH_THRESHOLD:
        if gt_matched:
            return "WATCH_GT_MATCHED_POST_HOC"
        return "ANALYTICAL_WATCH"
    
    if p_peak is not None and p_peak > 0:
        return "NOMINAL_MONITORING"
    
    return "NOMINAL"
