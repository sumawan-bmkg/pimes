"""
PIMES V9.5-R Warning Center — Backend & API Routes
Authoritative 24-Station Canonical Network Registry with Dynamic Data Availability
FastAPI Routes for Operational Warning & Fully Evaluable Event Analysis Center
"""
import os, sys, json, csv, io
from datetime import datetime, timezone
from typing import Optional, List, Dict, Any

from fastapi import APIRouter, Request, Query, HTTPException, Response
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse

from .warning_center_engine import (
    get_current_operational_status,
    get_fully_evaluable_summary,
    get_event_decision_funnel,
    get_network_readiness_matrix,
    query_fully_evaluable_events,
    get_fully_evaluable_statistics,
    get_event_forensic_detail,
    get_fully_evaluable_map_geojson,
    get_historical_timeline,
    get_warning_record_details,
    query_historical_anomalies,
    get_historical_charts_data,
    get_historical_map_geojson,
    compare_historical_cases,
    generate_warning_geojson,
    get_canonical_stations_map
)
from .case_analysis_engine import (
    load_canonical_registry,
    get_canonical_station_registry,
    get_station_network_summary,
    CANONICAL_24_STATIONS,
    DATA_READY_13_STATIONS,
    DATA_UNAVAILABLE_11_STATIONS,
    EXPECTED_LAWS_HASH,
    EXPECTED_STLAF_HASH,
    EXPECTED_REGISTRY_HASH,
    STLAF_GLOBAL_THRESHOLD,
    M0_WATCH_THRESHOLD,
    M0_FORMAL_THRESHOLD,
    M0_QUORUM_THRESHOLD
)

router = APIRouter()

def get_db_cursor():
    """Retrieve DB helper functions from web.app."""
    from web.app import query, query_one, scalar, get_db
    return query, query_one, scalar, get_db

# ═══════════════════════════════════════════════════════════════
# 1. HTML PAGE ROUTES
# ═══════════════════════════════════════════════════════════════
@router.get("/warning-center", response_class=HTMLResponse)
def page_warning_center(
    request: Request,
    population: str = "fully_evaluable",
    decision: Optional[str] = None,
    id: Optional[str] = None,
    warning_id: Optional[str] = None,
    station: Optional[str] = None,
    mode: str = "EXAMINER"
):
    """
    Render M0 Operational Warning & Fully Evaluable Event Analysis Center.
    Supports all 24 Canonical Network Stations and Dynamic Data Availability.
    """
    from web.app import render

    current_status = get_current_operational_status()
    summary = get_fully_evaluable_summary(population=population)
    funnel = get_event_decision_funnel()
    stations_list = get_canonical_station_registry()
    net_summary = get_station_network_summary()
    _, reg_sha, is_reg_valid = load_canonical_registry()

    initial_event_id = id or warning_id or "WRN-bd794a2e9a"
    readiness_matrix = get_network_readiness_matrix()

    context = {
        "title": "Warning Center — PIMES V9.5-R",
        "active_page": "warning_center",
        "current_status": current_status,
        "summary": summary,
        "funnel": funnel,
        "network_readiness": readiness_matrix,
        "population": population,
        "decision_filter": decision or "ALL",
        "station_filter": station or "ALL",
        "initial_event_id": initial_event_id,
        "canonical_stations": stations_list,
        "canonical_24_stations": CANONICAL_24_STATIONS,
        "data_ready_13_stations": DATA_READY_13_STATIONS,
        "data_unavailable_11_stations": DATA_UNAVAILABLE_11_STATIONS,
        "network_summary": net_summary,
        "registry_hash": reg_sha,
        "registry_valid": is_reg_valid,
        "laws_hash": EXPECTED_LAWS_HASH,
        "stlaf_hash": EXPECTED_STLAF_HASH,
        "stlaf_threshold": STLAF_GLOBAL_THRESHOLD,
        "mode": mode.upper()
    }
    return render("warning_center.html", context)

@router.get("/warning-center/{id}", response_class=HTMLResponse)
def page_warning_center_with_id(request: Request, id: str):
    """Direct deep link to specific warning or event ID."""
    return page_warning_center(request, id=id)

@router.get("/warning-explorer", response_class=HTMLResponse)
def page_warning_explorer_alias(request: Request):
    """Backward compatibility alias for Warning Explorer."""
    return page_warning_center(request)

# ═══════════════════════════════════════════════════════════════
# 2. CANONICAL STATION NETWORK APIs
# ═══════════════════════════════════════════════════════════════
@router.get("/api/v2/stations/network")
def api_stations_network():
    """Authoritative 24-station canonical registry metadata endpoint."""
    stations = get_canonical_station_registry()
    _, sha, is_valid = load_canonical_registry()
    summary = get_station_network_summary()
    return {
        "registry_version": "1.0",
        "registry_sha256": sha,
        "is_valid": is_valid,
        "network_total": summary["network_total"],
        "data_ready": summary["data_ready"],
        "data_unavailable": summary["data_unavailable"],
        "forensic_controls": summary["forensic_controls"],
        "stations": stations
    }

@router.get("/api/v2/warning-center/network-readiness")
def api_warning_center_network_readiness():
    """24-Station Canonical Network Readiness Matrix & Observational Availability."""
    return get_network_readiness_matrix()

@router.get("/api/v2/stations/status")
def api_stations_status():
    """Dynamic 24-station data availability status from PostgreSQL pocc view."""
    query, _, _, _ = get_db_cursor()
    rows = query("""
        SELECT 
            station_id,
            station_name,
            region,
            latitude,
            longitude,
            elevation_m,
            registry_status,
            data_status,
            first_available_timestamp,
            latest_data_timestamp,
            observation_window_status,
            evaluability_status,
            is_canonical,
            is_data_ready,
            is_event_contributor,
            total_predictions_count
        FROM v_station_network_status
        ORDER BY is_data_ready DESC, station_id ASC;
    """)
    summary = get_station_network_summary()
    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "database": "pocc",
        "view": "v_station_network_status",
        "network_total": summary["network_total"],
        "data_ready": summary["data_ready"],
        "data_unavailable": summary["data_unavailable"],
        "stations_status": rows
    }

# ═══════════════════════════════════════════════════════════════
# 3. WARNING CENTER APIS (POPULATION & EXAMINER SUITE)
# ═══════════════════════════════════════════════════════════════
@router.get("/api/v2/warning-center/summary")
def api_warning_center_summary(population: str = "fully_evaluable"):
    """Top-level dynamic summary metrics for selected population."""
    return get_fully_evaluable_summary(population=population)

@router.get("/api/v2/warning-center/funnel")
def api_warning_center_funnel():
    """Event Decision Funnel node counts."""
    return get_event_decision_funnel()

@router.get("/api/v2/warning-center/events")
def api_warning_center_events(
    population: str = "fully_evaluable",
    decision: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    magnitude_min: Optional[float] = None,
    distance_min: Optional[float] = None,
    distance_max: Optional[float] = None,
    distance_range: Optional[str] = None,
    station: Optional[str] = None,
    gt_status: Optional[str] = None,
    search: Optional[str] = None,
    limit: int = 100,
    offset: int = 0,
    sort_by: str = "event_date",
    sort_order: str = "DESC"
):
    """Filtered event queries with pagination across 24 stations."""
    return query_fully_evaluable_events(
        population=population,
        decision=decision,
        start_date=start_date,
        end_date=end_date,
        magnitude_min=magnitude_min,
        distance_min=distance_min,
        distance_max=distance_max,
        distance_range=distance_range,
        station=station,
        gt_status=gt_status,
        search=search,
        limit=limit,
        offset=offset,
        sort_by=sort_by,
        sort_order=sort_order
    )

@router.get("/api/v2/warning-center/statistics")
def api_warning_center_statistics(population: str = "fully_evaluable"):
    """Chart datasets for Examiner statistical visualizations."""
    return get_fully_evaluable_statistics(population=population)

@router.get("/api/v2/warning-center/event/{event_id}")
def api_warning_center_event_detail(event_id: str):
    """Full 14-section forensic detail for selected event or warning."""
    return get_event_forensic_detail(event_id)

@router.get("/api/v2/warning-center/map")
def api_warning_center_map(
    population: str = "fully_evaluable",
    decision: Optional[str] = None,
    station: Optional[str] = None,
    limit: int = 500
):
    """GeoJSON FeatureCollection for Leaflet map with 24-station markers."""
    return get_fully_evaluable_map_geojson(
        population=population,
        decision=decision,
        station=station,
        limit=limit
    )

@router.get("/api/v2/warning-center/compare")
def api_warning_center_compare(ids: str = Query("WRN-bd794a2e9a,EVT-OAF-2026-0001")):
    """Side-by-side comparison for 2 to 5 cases."""
    case_ids = [c.strip() for c in ids.split(",") if c.strip()]
    return compare_historical_cases(case_ids)

@router.get("/api/v2/warning-center/export/csv")
def api_warning_center_export_csv(
    population: str = "fully_evaluable",
    decision: Optional[str] = None,
    station: Optional[str] = None,
    limit: int = 2000
):
    """Export filtered events as standard CSV format."""
    res = query_fully_evaluable_events(population=population, decision=decision, station=station, limit=limit, offset=0)
    events = res.get("events", [])

    output = io.StringIO()
    writer = csv.writer(output)

    # Header
    writer.writerow([
        "Target ID", "Event ID", "Event Date", "Origin Time UTC", "Magnitude",
        "Depth (km)", "Latitude", "Longitude", "Coverage Class", "Decision Category",
        "P_peak", "P_fused", "Quorum", "Contributing Stations",
        "Dmin (km)", "Nearest Station", "GT Status", "BMKG ID", "GT Distance (km)"
    ])

    for ev in events:
        writer.writerow([
            ev.get("target_id", ""),
            ev.get("event_id", ""),
            ev.get("event_date", ""),
            ev.get("origin_time_utc", ""),
            ev.get("magnitude_observed", ""),
            ev.get("depth_km", ""),
            ev.get("latitude", ""),
            ev.get("longitude", ""),
            ev.get("coverage_class", ""),
            ev.get("decision_category", ""),
            ev.get("p_peak", ""),
            ev.get("p_fused", ""),
            ev.get("quorum", ""),
            ev.get("contributing_stations", ""),
            ev.get("dmin_km", ""),
            ev.get("nearest_station", ""),
            ev.get("gt_status", ""),
            ev.get("gt_bmkg_id", ""),
            ev.get("gt_distance_km", "")
        ])

    csv_data = output.getvalue()
    filename = f"pimes_events_{population}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    return Response(
        content=csv_data,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )

@router.get("/api/v2/warning-center/export/json")
def api_warning_center_export_json(
    population: str = "fully_evaluable",
    decision: Optional[str] = None,
    station: Optional[str] = None,
    limit: int = 2000
):
    """Export filtered events as JSON."""
    return query_fully_evaluable_events(population=population, decision=decision, station=station, limit=limit, offset=0)

# ═══════════════════════════════════════════════════════════════
# 4. BACKWARD COMPATIBLE /api/v2/warnings/* ENDPOINTS
# ═══════════════════════════════════════════════════════════════
@router.get("/api/v2/warnings/current")
def api_warnings_current():
    return get_current_operational_status()

@router.get("/api/v2/warnings/stats")
def api_warnings_stats():
    return get_fully_evaluable_summary("fully_evaluable")

@router.get("/api/v2/warnings/timeline")
def api_warnings_timeline():
    return {"timeline": get_historical_timeline()}

@router.get("/api/v2/warnings/charts")
def api_warnings_charts():
    return get_historical_charts_data()

@router.get("/api/v2/warnings/map-geojson")
def api_warnings_map_geojson():
    return get_fully_evaluable_map_geojson("fully_evaluable")

@router.get("/api/v2/warnings/history")
def api_warnings_history(
    state: Optional[str] = None,
    decision: Optional[str] = None,
    population: str = "fully_evaluable",
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    station: Optional[str] = None,
    limit: int = 100,
    offset: int = 0
):
    dec = decision or state
    if dec:
        dec = dec.replace(" ", "_").upper()
    res = query_fully_evaluable_events(
        population=population,
        decision=dec,
        start_date=start_date,
        end_date=end_date,
        station=station,
        limit=limit,
        offset=offset
    )
    res["total"] = res.get("total_records", 0)
    return res

@router.get("/api/v2/warnings/{warning_id}/details")
def api_warning_id_details(warning_id: str):
    return get_event_forensic_detail(warning_id)

@router.get("/api/v2/warnings/{warning_id}/geojson")
def api_warning_id_geojson(warning_id: str):
    return generate_warning_geojson(warning_id)

@router.get("/api/v2/warnings/{warning_id}/evidence")
def api_warning_id_evidence(warning_id: str):
    return get_event_forensic_detail(warning_id)

@router.get("/api/v2/warnings/compare")
def api_warnings_compare_alias(ids: str = Query("WRN-bd794a2e9a,EVT-OAF-2026-0001")):
    case_ids = [c.strip() for c in ids.split(",") if c.strip()]
    return compare_historical_cases(case_ids)

@router.get("/api/v2/warnings/export/csv")
def api_warnings_export_csv_alias():
    return api_warning_center_export_csv()

@router.get("/api/v2/warnings/export/json")
def api_warnings_export_json_alias():
    return api_warning_center_export_json()
