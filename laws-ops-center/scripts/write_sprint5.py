#!/usr/bin/env python3
"""Write Sprint 5 backend — stations, resources, export."""
import os

base = r"d:\opt\pimes\laws-ops-center\backend\routes"

code = """from fastapi import APIRouter
from db import query, query_scalar

router = APIRouter()

# Station coordinates (approximate BMKG network)
STATIONS = {
    "TNG": {"name": "Tangerang", "lat": -6.18, "lon": 106.63, "region": "Banten"},
    "CLP": {"name": "Cilacap", "lat": -7.73, "lon": 109.02, "region": "Jawa Tengah"},
    "GSI": {"name": "Gunung Sitoli", "lat": 1.28, "lon": 97.62, "region": "Sumatera Utara"},
    "BTN": {"name": "Benteng", "lat": -3.61, "lon": 119.62, "region": "Sulawesi Selatan"},
    "BYN": {"name": "Boyolangu", "lat": -8.12, "lon": 113.36, "region": "Jawa Timur"},
    "ALR": {"name": "Alor", "lat": -8.27, "lon": 124.58, "region": "NTT"},
    "AMB": {"name": "Ambon", "lat": -3.70, "lon": 128.18, "region": "Maluku"},
    "DNP": {"name": "Denpasar", "lat": -8.65, "lon": 115.22, "region": "Bali"},
    "GTO": {"name": "Gorontalo", "lat": 0.53, "lon": 123.06, "region": "Gorontalo"},
    "JYP": {"name": "Jayapura", "lat": -2.53, "lon": 140.70, "region": "Papua"},
    "KPG": {"name": "Kupang", "lat": -10.17, "lon": 123.60, "region": "NTT"},
    "KPY": {"name": "Kendari", "lat": -3.98, "lon": 122.52, "region": "Sulawesi Tenggara"},
    "LPS": {"name": "Lampung", "lat": -5.45, "lon": 105.30, "region": "Lampung"},
    "MKB": {"name": "Manado", "lat": 1.49, "lon": 124.84, "region": "Sulawesi Utara"},
}

GOVERNANCE_TIMELINE = [
    {"date": "2026-07-16", "event": "RC4 Scientific Audit Complete", "type": "milestone", "detail": "10/10 audit prompts passed"},
    {"date": "2026-07-17", "event": "Production Acceptance Test (PAT) PASS", "type": "milestone", "detail": "FAT + PAT all checks green"},
    {"date": "2026-07-19", "event": "RC Manifest Locked", "type": "milestone", "detail": "RC-MANIFEST-20260719 frozen"},
    {"date": "2026-07-20", "event": "ORR Final Review", "type": "milestone", "detail": "All 4 ORR domains assessed"},
    {"date": "2026-07-21", "event": "OBS-01: NTP drift (False positive)", "type": "observation", "detail": "Server NTP confirmed accurate. Local Windows clock issue."},
    {"date": "2026-07-21", "event": "OBS-02: Dir path bug in download worker", "type": "observation", "detail": "Critical open. Validation gets /SData as file path."},
    {"date": "2026-07-21", "event": "OBS-CRC: Python 3.14 crc32 fix", "type": "observation", "detail": "Resolved. zlib.crc32 replacement applied."},
    {"date": "2026-07-21", "event": "DB credentials discovered", "type": "observation", "detail": "PGDATABASE=pocc, PGUSER=bmkg. Not precusor_laws."},
    {"date": "2026-07-21", "event": "Stage-1 Evidence Collection PASS", "type": "milestone", "detail": "15 evidence items verified. OBS-02 found."},
    {"date": "2026-07-21", "event": "ORR Checklist Complete", "type": "milestone", "detail": "6/6 checklist items PASS. 1 open observation."},
    {"date": "2026-07-23", "event": "Shadow Operation Day 1", "type": "milestone", "detail": "Read-only mode. LOC deployed."},
    {"date": "2026-07-23", "event": "LOC Sprint 1-4 Deployed", "type": "milestone", "detail": "Executive, Pipeline, Services, Trend, Governance, Observations"},
]


@router.get("/stations/health")
async def stations_health():
    data = await query("""
    SELECT station, COUNT(*) as predictions,
           MAX(created_at) as last_seen
    FROM predictions GROUP BY station
    """)
    result = {}
    for row in data:
        s = row["station"]
        result[s] = {
            "name": STATIONS.get(s, {}).get("name", s),
            "lat": STATIONS.get(s, {}).get("lat", 0),
            "lon": STATIONS.get(s, {}).get("lon", 0),
            "region": STATIONS.get(s, {}).get("region", ""),
            "predictions": row["predictions"],
            "last_seen": row["last_seen"],
            "status": "healthy",
        }
    return {"stations": result, "total": len(result), "codes": list(STATIONS.keys())}


@router.get("/stations/{code}")
async def station_detail(code: str):
    preds = await query("""
    SELECT prediction_uuid, timestamp, probability, confidence, magnitude,
           latency_ms, model_name, explanation, created_at
    FROM predictions WHERE station = $1
    ORDER BY created_at DESC LIMIT 20
    """, code.upper())
    decisions = await query("""
    SELECT decision_uuid, level, probability, confidence, created_at
    FROM decisions WHERE station = $1
    ORDER BY created_at DESC LIMIT 10
    """, code.upper())
    info = STATIONS.get(code.upper(), {})
    return {
        "code": code.upper(),
        "info": info,
        "predictions": preds,
        "decisions": decisions,
        "predictions_count": len(preds),
    }


@router.get("/governance/timeline")
async def governance_timeline():
    return {"events": GOVERNANCE_TIMELINE}


@router.get("/resource")
async def resource():
    import subprocess
    out = {}
    try:
        r, s, _ = subprocess.Popen(["top", "-bn1"], stdout=subprocess.PIPE).communicate()
        lines = r.decode().split("\\n")
        for line in lines:
            if "%Cpu(s)" in line:
                parts = line.split(",")
                out["cpu_idle"] = float(parts[3].strip().split()[0])
            elif "MiB Mem" in line:
                parts = line.split(",")
                out["mem_total_mb"] = float(parts[0].split()[1])
                out["mem_free_mb"] = float(parts[1].split()[0])
                out["mem_used_mb"] = float(parts[2].split()[0])
        r, _, _ = subprocess.Popen(["df", "-h", "/"], stdout=subprocess.PIPE).communicate()
        lines = r.decode().split("\\n")
        if len(lines) > 1:
            parts = lines[1].split()
            out["disk_size"] = parts[1]
            out["disk_used"] = parts[2]
            out["disk_avail"] = parts[3]
            out["disk_use_pct"] = parts[4]
        out["uptime"] = open("/proc/uptime").read().split()[0]
    except Exception as e:
        out["error"] = str(e)
    return {"resource": out}


@router.get("/export/evidence")
async def export_evidence():
    from governance import EVIDENCE, OBSERVATIONS_REGISTER
    lines = ["sep=,", "Evidence Chain,,,,,"]
    lines.append("ID,Category,Check,Status,Detail")
    for e in EVIDENCE:
        lines.append(f'"{e["id"]}","{e["category"]}","{e["check"]}","{e["status"]}","{e["detail"]}"')
    lines.append("")
    lines.append("Observation Register,,,,,")
    lines.append("ID,Severity,Area,Description,Status,Date")
    for o in OBSERVATIONS_REGISTER:
        lines.append(f'"{o["id"]}","{o["severity"]}","{o["area"]}","{o["description"]}","{o["status"]}","{o["date"]}"')
    from fastapi.responses import PlainTextResponse
    return PlainTextResponse("\\n".join(lines), media_type="text/csv",
                             headers={"Content-Disposition": "attachment; filename=loc_audit_export.csv"})
"""

path = os.path.join(base, "sprint5.py")
with open(path, "w", encoding="utf-8") as f:
    f.write(code)
print("Wrote sprint5.py")

import py_compile
py_compile.compile(path, doraise=True)
print("Compile OK")
