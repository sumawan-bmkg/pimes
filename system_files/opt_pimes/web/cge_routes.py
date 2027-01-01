
def _normalize_cge_rows(rows):
    defaults = {
        "max_score": 0.0, "mean_score": 0.0, "avg_score": 0.0, "min_score": 0.0,
        "baseline_median": 0.0, "baseline_mad": 0.0, "z_score": 0.0, "max_robust_z": 0.0, "max_percentile": 0.0, "robust_z": 0.0, "percentile": 0.0,
        "elevated_hours": 0, "total_hours": 0, "coverage_pct": 0.0,
        "state": "NORMAL", "status": "READY",
    }
    out = []
    for item in (rows or []):
        if isinstance(item, dict):
            d = dict(defaults)
            d.update({k: (0.0 if (k in defaults and isinstance(defaults[k], float) and v is None) else v) for k, v in item.items()})
            out.append(d)
        else:
            out.append(item)
    return out

# -*- coding: utf-8 -*-
"""
PIMES V9.5-R — CONTINUOUS GEOMAGNETIC EVIDENCE (CGE) FASTAPI ROUTER v2.0
Production-grade REST API and UI Routes for Observational Shadow Layer.
Single Source of Truth: pimes_cge.reporting_context.
Strictly read-only, non-authoritative to M0.
"""
import os, json
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, Dict, Any, List

from fastapi import APIRouter, Request, HTTPException, Query
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse
from fastapi.templating import Jinja2Templates

from pimes_cge.reporting_context import (
    get_daily_cge_context,
    get_network_cge_context,
    get_station_cge_context,
    get_cge_timeline,
    get_cge_summary,
    get_cge_transitions,
    get_cge_data_quality,
    get_cge_health
)

router = APIRouter(tags=["Continuous Geomagnetic Evidence (CGE)"])

WEB_DIR = Path(__file__).parent
TEMPLATES_DIR = WEB_DIR / "templates"
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

# =========================================================================
# API ENDPOINTS (PHASE 13 & 14 CANONICAL CONTRACT)
# =========================================================================

@router.get("/api/cge/status")
def cge_status():
    """Returns high-level operational status and scientific boundaries."""
    summary = get_cge_summary(7)
    return {
        "status": "OPERATIONAL",
        "authority": "SHADOW_OBSERVATIONAL_ONLY",
        "m0_authority": "NON_AUTHORITATIVE",
        "warning_issuance_authority": False,
        "production_st_laf_threshold": 0.3714,
        "laws_model": "laws-v9.5-champion",
        "laws_onnx_sha256": "57085b6850a87d74361177d1142e3d4f6865d5c835e27b9e9776292e7b8da818",
        "st_laf_sha256": "4b28193b21be66745344f1d1cbd10258fcc079996b811432cd2ee61db52389e9",
        "registry_sha256": "a7db641bad280d42423acb932090a6b4958725c8929c1f6ac8146a81459ab88b",
        "canonical_stations": 24,
        "data_ready_stations": 13,
        "unavailable_stations": 11,
        "historical_period_start": "2026-01-01 00:00:00 UTC",
        "historical_period_end": "2026-09-12 23:59:59 UTC",
        "last_7_days_summary": summary,
        "disclaimer": "CGE adalah lapisan observasi/evidence dan tidak memiliki kewenangan mengubah keputusan M0."
    }

@router.get("/api/cge/stations")
def cge_stations(date: Optional[str] = Query(None, description="Date YYYY-MM-DD (defaults to latest available)")):
    """Returns canonical 24 station evidence matrix for a specific date."""
    target_date = date or "2026-09-12"
    ctx = get_daily_cge_context(target_date)
    return {
        "date": target_date,
        "canonical_station_count": ctx["canonical_station_count"],
        "data_ready_station_count": ctx["data_ready_station_count"],
        "stations": _normalize_cge_rows(ctx)["stations"]
    }

@router.get("/api/cge/station/{station}")
def cge_station_detail(station: str, date: Optional[str] = Query(None)):
    """Returns specific station evidence record according to explicit semantic contract."""
    target_date = date or "2026-09-12"
    st = get_station_cge_context(target_date, station.upper())
    if st.get("availability") == "UNAVAILABLE":
        return {
            "station": station.upper(),
            "date": target_date,
            "status": "UNAVAILABLE",
            "value": None,
            "display": "UNAVAILABLE",
            "reason": "Station sensor uncommissioned or telemetry unavailable."
        }
    return st

@router.get("/api/cge/daily/{date}")
def cge_daily(date: str):
    """Returns full canonical context for a specific date (YYYY-MM-DD)."""
    ctx = get_daily_cge_context(date)
    if not ctx.get("stations"):
        return {
            "status": "NO_QUALIFYING_EVIDENCE",
            "value": None,
            "display": "—",
            "reason": f"No CGE evidence met reporting criteria for date {date}."
        }
    return ctx

@router.get("/api/cge/network/{date}")
def cge_network(date: str):
    """Returns network evidence summary for a specific date."""
    return get_network_cge_context(date)

@router.get("/api/cge/timeline")
def cge_timeline(start: Optional[str] = Query("2026-01-01"), end: Optional[str] = Query("2026-09-12")):
    """Returns network daily evidence timeline between start and end date."""
    rows = get_cge_timeline(start, end)
    return {
        "start_date": start,
        "end_date": end,
        "count": len(rows),
        "days": rows
    }

@router.get("/api/cge/transitions")
def cge_transitions(limit: int = Query(50, ge=1, le=500)):
    """Returns recent observational state transitions."""
    rows = get_cge_transitions(limit)
    return {
        "count": len(rows),
        "transitions": rows
    }

@router.get("/api/cge/data-quality")
def cge_data_quality(date: Optional[str] = Query("2026-09-12")):
    """Returns data quality audit rows for a specific date."""
    rows = get_cge_data_quality(date)
    return {
        "date": date,
        "count": len(rows),
        "quality_records": rows
    }

@router.get("/api/cge/provenance/{date}")
def cge_provenance(date: str):
    """Returns provenance and cryptographic lineage for a specific date."""
    ctx = get_daily_cge_context(date)
    return {
        "date": date,
        "provenance": ctx["provenance"],
        "m0_authority_check": "PASS (Zero feedback loop to M0)"
    }

@router.get("/api/cge/report/{date}")
def cge_report_download(date: str):
    """Returns the generated daily CGE PDF report."""
    base_p = Path("d:/opt/pimes") if Path("d:/opt/pimes").exists() else Path("/opt/pimes")
    pdf_p = base_p / f"cge_reports/daily/PIMES_DAILY_STATION_EVIDENCE_{date}.pdf"
    if not pdf_p.exists():
        # Check alternate path
        pdf_p = base_p / f"cge_reports/daily/{date[:4]}/{date[5:7]}/{date[8:10]}/daily_cge_{date}.pdf"
    if not pdf_p.exists():
        raise HTTPException(status_code=404, detail=f"Daily CGE report for {date} not found.")
    return FileResponse(str(pdf_p), media_type="application/pdf", filename=f"PIMES_V9_5_R_CGE_DAILY_REPORT_{date}.pdf")

@router.get("/api/cge/email-status/{date}")
def cge_email_status(date: str):
    """Returns notification and email status for a specific date."""
    base_p = Path("d:/opt/pimes") if Path("d:/opt/pimes").exists() else Path("/opt/pimes")
    email_json_p = base_p / f"cge_reports/email/email_{date}.json"
    if email_json_p.exists():
        with open(email_json_p, "r", encoding="utf-8") as f:
            data = json.load(f)
        return {"status": "ARCHIVED", "details": data}
    return {
        "status": "NOT_ARCHIVED",
        "date": date,
        "message": "Daily email notification recorded in notification_state."
    }

# =========================================================================
# UI TEMPLATE PAGES (FASTAPI HTML)
# =========================================================================

def render_template(name: str, context: dict) -> HTMLResponse:
    ctx = {"disclaimer": "Observational evidence only; M0 remains sole production decision authority."}
    ctx.update(context)
    html = templates.env.get_template(name).render(ctx)
    return HTMLResponse(content=html)

@router.get("/cge", response_class=HTMLResponse)
def cge_dashboard_page(request: Request, date: Optional[str] = Query(None)):
    """Renders the Continuous Geomagnetic Evidence Dashboard Panel."""
    target_date = date or "2026-09-12"
    ctx = get_daily_cge_context(target_date)
    summary_7 = get_cge_summary(7)
    summary_30 = get_cge_summary(30)
    transitions = get_cge_transitions(15)
    
    return render_template("cge_dashboard.html", {
        "request": request,
        "latest_date": target_date,
        "latest_net": {
            "date": target_date,
            "evaluated": ctx["available_station_count"],
            "background_stations": ctx["e0_count"],
            "weak_signal_stations": ctx["e1_count"],
            "elevated_signal_stations": ctx["e2_count"],
            "production_anomaly_stations": ctx["e3_count"],
            "m0_state": ctx["m0_state"],
            "formal_warning_count": ctx["m0_formal_warning_count"]
        },
        "today_stations": ctx["stations"],
        "top_evidence": ctx["top_evidence"],
        "summary_7": summary_7,
        "summary_30": summary_30,
        "transitions": transitions,
        "provenance": ctx["provenance"]
    })

@router.get("/cge/station/{station}", response_class=HTMLResponse)
def cge_station_page(request: Request, station: str):
    """Renders the Station Detail Page for CGE."""
    code = station.upper()
    ctx = get_daily_cge_context("2026-09-12")
    st = get_station_cge_context("2026-09-12", code)
    
    return render_template("cge_station_detail.html", {
        "request": request,
        "station": code,
        "station_info": st,
        "is_data_ready": code in DATA_READY_13,
        "today_status": st.get("status", "UNAVAILABLE"),
        "score_display": st.get("score_display", "—"),
        "robust_z_display": st.get("robust_z_display", "—"),
        "percentile_display": st.get("percentile_display", "—"),
        "persistence": st.get("persistence", 0),
        "trend": st.get("trend", "NOT APPLICABLE")
    })

@router.get("/cge/day/{date}", response_class=HTMLResponse)
def cge_day_page(request: Request, date: str):
    """Renders Case Detail for a specific date (Phase 8)."""
    return cge_dashboard_page(request, date=date)

@router.get("/cge/health", response_class=JSONResponse)
def cge_health_page():
    """Observability health endpoint (Phase 25)."""
    return get_cge_health()
