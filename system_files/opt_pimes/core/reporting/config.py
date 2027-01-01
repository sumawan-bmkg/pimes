# -*- coding: utf-8 -*-
"""
PIMES V9.5-R — Scientific Evidence Reporting Configuration
Downstream Read-Only Reporting Engine with Frozen Geographic Reference V1.
"""
import os, hashlib
from .station_registry import (
    FROZEN_REGISTRY_VERSION, CANONICAL_STATION_COUNT, STLAF_CONFIGURED_COUNT, ACTIVE_PHYSICAL_COUNT,
    FROZEN_STATION_REGISTRY_V1, ACTIVE_13_PHYSICAL_STATIONS, STLAF_22_STATIONS, CANONICAL_24_STATIONS,
    resolve_station_coordinates
)

EXP_LAWS_HASH = "57085b6850a87d74361177d1142e3d4f6865d5c835e27b9e9776292e7b8da818"
EXP_STLAF_HASH = "4b28193b21be66745344f1d1cbd10258fcc079996b811432cd2ee61db52389e9"
EXP_PRIORS_HASH = "2dfd6133086a93f322db1a396fe1566d1771e4a5bed972ad5090db8b1ad89015"
EXP_STATIONS_HASH = "a7db641bad280d42423acb932090a6b4958725c8929c1f6ac8146a81459ab88b"

LAWS_ONNX_PATH = "/opt/pimes/laws/core/weights/v8_supcon_merged.onnx"
STLAF_CODE_PATH = "/opt/pimes/laws/downstream/lt_laf/station_activity.py"
PRIORS_NPY_PATH = "/opt/pimes/laws/edge/models/priors_stacked.npy"
STATIONS_JSON_PATH = "/opt/pimes/laws/edge/models/stations.json"

TAU_GLOBAL = 0.3714
P_FUSED_MONITORING = 0.20
P_PEAK_WARNING = 0.62
P_WATCH_THRESHOLD = 0.55
MIN_REGIONAL_QUORUM = 2
CLUSTER_RADIUS_KM = 350.0

STATION_COORDINATES = FROZEN_STATION_REGISTRY_V1
AUTHORITATIVE_24_REGISTRY = FROZEN_STATION_REGISTRY_V1

SCIENTIFIC_CLAIM_BOUNDARY = (
    "PIMES V9.5-R merupakan sistem decision-support berbasis anomali geomagnetik. "
    "Laporan ini merekam hasil operasional scientific pipeline dan rekonsiliasi dengan Ground Truth BMKG. "
    "P_fused dan P_peak adalah operational decision scores dan bukan probabilitas gempa yang telah terkalibrasi. "
    "DCA merupakan indikator respons geomagnetik arah dan tidak secara otomatis merepresentasikan azimuth sumber gempa. "
    "Spatial Evidence merupakan prior-weighted spatial evidence dan bukan probabilitas kejadian gempa. "
    "Hasil Ground Truth reconciliation menunjukkan korespondensi event-level berdasarkan aturan matching yang terdokumentasi "
    "dan tidak dengan sendirinya membuktikan hubungan kausal precursor atau prediksi deterministik gempa."
)

EVIDENCE_ROOT = "/opt/pimes/evidence"
DAILY_EVIDENCE_DIR = "/opt/pimes/evidence/daily"
MONTHLY_EVIDENCE_DIR = "/opt/pimes/evidence/monthly"
LEDGER_DIR = "/opt/pimes/evidence/ledger"
