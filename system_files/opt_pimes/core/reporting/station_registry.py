# -*- coding: utf-8 -*-
"""
PIMES V9.5-R — FROZEN GEOGRAPHIC STATION REFERENCE (FSR-V1)
Authoritative Single Source of Truth for all Geospatial Mapping, UI, API, and PDF Renderers.
"""

FROZEN_REGISTRY_VERSION = "FSR-V1"
CANONICAL_STATION_COUNT = 24
STLAF_CONFIGURED_COUNT = 22
ACTIVE_PHYSICAL_COUNT = 13

# 🔒 FROZEN STATION GEOGRAPHIC REFERENCE V1 (24/24 Canonically Frozen)
FROZEN_STATION_REGISTRY_V1 = {
    "SBG": {"lat": 5.876790, "lon": 95.338200, "name": "Sabang, Aceh, Sumatra", "region": "Aceh / Sumatra", "active": False},
    "SCN": {"lat": -0.545875, "lon": 100.298000, "name": "Sicincin, Sumatra Barat", "region": "Sumatera Barat", "active": False},
    "KPY": {"lat": -3.679990, "lon": 102.582000, "name": "Kepahyang, Bengkulu, Sumatra", "region": "Bengkulu", "active": False},
    "LWA": {"lat": -5.017440, "lon": 104.058000, "name": "Liwa, Lampung, Sumatra", "region": "Lampung", "active": False},
    "LPS": {"lat": -5.788700, "lon": 105.583000, "name": "Lampung Selatan, Sumatra", "region": "Lampung", "active": True},
    "SRG": {"lat": -6.171320, "lon": 106.051000, "name": "Serang, Banten", "region": "Banten", "active": False},
    "SKB": {"lat": -7.074420, "lon": 106.531000, "name": "Sukabumi, Jawa Barat", "region": "Jawa Barat", "active": True},
    "CLP": {"lat": -7.719400, "lon": 109.015000, "name": "Cilacap, Jawa Tengah", "region": "Jawa Tengah", "active": True},
    "YOG": {"lat": -7.731190, "lon": 110.354000, "name": "Yogyakarta", "region": "DIY / Jawa", "active": True},
    "TRT": {"lat": -7.705430, "lon": 112.635000, "name": "Tretes, Jawa Timur", "region": "Pasuruan / Jawa Timur", "active": True},
    "LUT": {"lat": -8.219590, "lon": 116.407000, "name": "Lombok Utara, Nusa Tenggara Barat", "region": "NTB", "active": True},
    "ALR": {"lat": -8.144230, "lon": 124.590000, "name": "Alor, Nusa Tenggara Timur", "region": "NTT", "active": True},
    "SMI": {"lat": -7.668850, "lon": 131.579000, "name": "Saumlaki, Maluku Tenggara", "region": "Maluku Tenggara", "active": False},
    "SRO": {"lat": -0.862834, "lon": 131.259000, "name": "Sorong, Papua", "region": "Papua Barat", "active": False},
    "TNT": {"lat": 0.812571, "lon": 127.367000, "name": "Ternate, Maluku Utara", "region": "Maluku Utara", "active": True},
    "TND": {"lat": 1.294620, "lon": 124.925000, "name": "Tondano, Sulawesi Utara", "region": "Sulawesi Utara", "active": False},
    "GTO": {"lat": 0.555972, "lon": 123.141000, "name": "Gorontalo", "region": "Sulawesi", "active": True},
    "LWK": {"lat": -1.000190, "lon": 122.784000, "name": "Luwuk, Sulawesi Tengah", "region": "Sulawesi Tengah", "active": True},
    "PLU": {"lat": -0.620270, "lon": 119.859000, "name": "Palu, Sulawesi Tengah", "region": "Sulawesi Tengah", "active": True},
    "TRD": {"lat": 2.136280, "lon": 117.424000, "name": "Tanjung Redep, Kalimantan", "region": "Kalimantan Timur", "active": False},
    "JYP": {"lat": -2.514470, "lon": 140.704000, "name": "Jayapura, Papua", "region": "Papua", "active": False},
    "AMB": {"lat": -3.675850, "lon": 128.111000, "name": "Ambon, Maluku", "region": "Maluku", "active": True},
    "GSI": {"lat": 1.303960, "lon": 97.575500, "name": "Gunung Sitoli, Sumatra", "region": "Sumatera Utara", "active": False},
    "MLB": {"lat": 4.049020, "lon": 96.247700, "name": "Meulaboh, Sumatra", "region": "Aceh / Sumatra", "active": True}
}

ACTIVE_13_PHYSICAL_STATIONS = [
    "ALR", "AMB", "CLP", "GTO", "LPS", "LUT", "LWK", "MLB",
    "PLU", "SKB", "TNT", "TRT", "YOG"
]

STLAF_22_STATIONS = [
    "ALR", "AMB", "CLP", "GTO", "KPY", "LPS", "LUT", "LWA",
    "LWK", "MLB", "PLU", "ROT", "SBG", "SCN", "SKB", "SMI",
    "SRG", "SRO", "TNT", "TRD", "TRT", "YOG"
]

CANONICAL_24_STATIONS = list(FROZEN_STATION_REGISTRY_V1.keys())

def resolve_station_coordinates(station_id: str) -> dict:
    if not station_id:
        return None
    code = station_id.strip().upper()
    return FROZEN_STATION_REGISTRY_V1.get(code)
