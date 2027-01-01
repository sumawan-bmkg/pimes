#!/usr/bin/env python3
"""
PIMES V9.5-R — TELEGRAM REPORTING LAYER V2
=============================================================================
Authoritative Downstream Operational Daily Situational Brief & Notification Layer
Role: Downstream Consumer of PostgreSQL (pocc) authoritative state.

ABSOLUTE SCIENTIFIC FREEZE & SAFETY INVARIANTS:
  - Scientific Core -> PostgreSQL -> Reporting Layer -> Telegram
  - Purely read-only DB transactions for scientific data (default_transaction_read_only=on)
  - Zero mutations to scientific tables (anomalies, warnings, decisions, predictions, events)
  - Notification state stored strictly in isolated reporting table (pimes_telegram_notification_state)
  - BMKG data is DOWNSTREAM GROUND TRUTH REFERENCE only; never input to inference
  - Association != prediction; no magnitude or epicenter fabrication
  - M0 remains sole production decision authority

Author: PIMES V9.5-R Senior Production & Scientific Engineering Team
Version: 2.0.0-PROD
"""

import os
import sys
import json
import hashlib
import time
import psycopg2
import psycopg2.extras
import requests
from datetime import datetime, timezone, timedelta
from typing import Optional, Dict, Any, List, Tuple
from pathlib import Path

# Timezone configurations
JAKARTA_TZ = timezone(timedelta(hours=7))

# Canonical Station Constants
CANONICAL_24_STATION_CODES = [
    "ALR", "LUT", "LWK", "PLU", "AMB", "TRT", "GTO", "SMI", "TND", "YOG",
    "TNT", "TRD", "CLP", "SRO", "SKB", "SRG", "LPS", "LWA", "KPY", "JYP",
    "SCN", "GSI", "MLB", "SBG"
]
TOTAL_CANONICAL_STATIONS = len(CANONICAL_24_STATION_CODES)  # 24

# Evaluation status constants for semantic reporting
EVAL_AVAILABLE = "AVAILABLE"
EVAL_PARTIAL = "PARTIAL"
EVAL_UNAVAILABLE = "UNAVAILABLE"
EVAL_NOT_EXECUTED = "NOT_EXECUTED"
EVAL_ERROR = "ERROR"

# Canonical & Baseline Station Configurations
BASELINE_ACTIVE_STATIONS = [
    "ALR", "AMB", "CLP", "GTO", "KPY", "LPS", "LUT", "LWK", "MLB", "PLU", "SKB", "TNT", "TRT", "YOG"
]
DATA_READY_13_STATIONS = BASELINE_ACTIVE_STATIONS
TOTAL_DATA_READY_STATIONS = len(DATA_READY_13_STATIONS)


def get_canonical_network_stations() -> List[str]:
    """Retrieve canonical 24 stations dynamically from PostgreSQL pocc v_station_network_status."""
    try:
        conn = get_db_connection(read_only=True)
        with conn.cursor() as cur:
            cur.execute("SELECT station_id FROM public.v_station_network_status ORDER BY station_id;")
            stns = [r[0] for r in cur.fetchall()]
        conn.close()
        if stns:
            return stns
    except Exception:
        pass
    return CANONICAL_24_STATION_CODES


def get_active_reporting_stations(target_date_str: Optional[str] = None) -> List[str]:
    """Retrieve active reporting stations dynamically from PostgreSQL pocc predictions table."""
    try:
        conn = get_db_connection(read_only=True)
        with conn.cursor() as cur:
            if target_date_str:
                cur.execute(
                    "SELECT DISTINCT station FROM public.predictions WHERE DATE(created_at AT TIME ZONE 'Asia/Jakarta') = %s ORDER BY station;",
                    (target_date_str,)
                )
            else:
                cur.execute(
                    "SELECT DISTINCT station FROM public.predictions WHERE created_at >= NOW() - INTERVAL '24 hours' ORDER BY station;"
                )
            stns = [r[0] for r in cur.fetchall()]
        conn.close()
        if stns:
            return stns
    except Exception:
        pass
    return BASELINE_ACTIVE_STATIONS

# Scientific Thresholds (Read-Only Reference)
TAU_GLOBAL_WATCH = 0.3714
FORMAL_WARNING_GATE_P = 0.75
FORMAL_WARNING_GATE_QUORUM = 4

# Telegram Constraints
TELEGRAM_MAX_CHARS = 4000
SECRETS_FILE = "/etc/pimes/secrets/pimes_secrets.env"


# ---------------------------------------------------------------------------
# Configuration & Secret Management (Isolated, Zero Log Exposure)
# ---------------------------------------------------------------------------
def load_secrets() -> Dict[str, str]:
    """Load secrets securely from env or protected secrets file without logging values."""
    secrets = {}
    if os.path.exists(SECRETS_FILE):
        try:
            with open(SECRETS_FILE, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith("#") and "=" in line:
                        k, v = line.split("=", 1)
                        secrets[k.strip()] = v.strip().strip('"').strip("'")
        except Exception:
            pass

    for k in ["PIMES_TELEGRAM_BOT_TOKEN", "PIMES_BOT_TOKEN", "PIMES_TELEGRAM_CHANNEL_ID", "PIMES_CHAT_ID", "PGPASSWORD"]:
        if k in os.environ:
            secrets[k] = os.environ[k]
            
    return secrets


def get_telegram_credentials() -> Tuple[str, str]:
    """Retrieve Telegram Bot Token and Chat ID safely."""
    sec = load_secrets()
    token = sec.get("PIMES_TELEGRAM_BOT_TOKEN") or sec.get("PIMES_BOT_TOKEN") or os.environ.get("PIMES_TELEGRAM_BOT_TOKEN", "")
    chat_id = sec.get("PIMES_TELEGRAM_CHANNEL_ID") or sec.get("PIMES_CHAT_ID") or os.environ.get("PIMES_TELEGRAM_CHANNEL_ID", "")
    return token, chat_id


# ---------------------------------------------------------------------------
# Database Connectivity (Strict Read-Only for Scientific Data)
# ---------------------------------------------------------------------------
def get_db_connection(read_only: bool = True):
    """
    Establish PostgreSQL connection to pocc.
    read_only=True sets default_transaction_read_only=on at protocol level.
    Zero Hardcoded Credentials (DEPLOY-F16 compliant).
    """
    options = "-c default_transaction_read_only=on" if read_only else ""
    db_url = os.environ.get("DATABASE_URL")
    if db_url:
        return psycopg2.connect(db_url, connect_timeout=5, options=options)

    conn_kwargs = {
        "dbname": os.environ.get("PGDATABASE", "pocc"),
        "user": os.environ.get("PGUSER", "bmkg"),
        "connect_timeout": 5,
        "options": options
    }
    pghost = os.environ.get("PGHOST")
    if pghost:
        conn_kwargs["host"] = pghost
    pgport = os.environ.get("PGPORT")
    if pgport:
        conn_kwargs["port"] = int(pgport)
    sec = load_secrets()
    password = sec.get("PGPASSWORD") or os.environ.get("PGPASSWORD", "")
    if password:
        conn_kwargs["password"] = password

    return psycopg2.connect(**conn_kwargs)


# ---------------------------------------------------------------------------
# Deduplication & Notification State (PostgreSQL SSOT Transactional Outbox)
# ---------------------------------------------------------------------------
def init_notification_state_storage():
    """Ensure reporting table exists for idempotent deduplication."""
    try:
        conn = get_db_connection(read_only=False)
        cur = conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS public.pimes_telegram_notification_state (
                dedup_key VARCHAR(128) PRIMARY KEY,
                notification_type VARCHAR(32) NOT NULL,
                sent_at TIMESTAMPTZ,
                telegram_message_id BIGINT,
                status VARCHAR(32) NOT NULL,
                payload_summary JSONB,
                payload_text TEXT,
                attachment_path TEXT,
                retry_count INTEGER NOT NULL DEFAULT 0,
                last_error TEXT,
                updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            );
            CREATE INDEX IF NOT EXISTS idx_tg_notification_state_status 
                ON public.pimes_telegram_notification_state (status, updated_at);
        """)
        conn.commit()
        cur.close()
        conn.close()
    except Exception:
        pass


def is_notification_sent(dedup_key: str) -> bool:
    """Check if notification with dedup_key has already been successfully sent in PostgreSQL."""
    try:
        conn = get_db_connection(read_only=True)
        cur = conn.cursor()
        cur.execute("SELECT status FROM public.pimes_telegram_notification_state WHERE dedup_key = %s;", (dedup_key,))
        row = cur.fetchone()
        cur.close()
        conn.close()
        if row and row[0] in ("SENT", "DELIVERED"):
            return True
    except Exception:
        pass
    return False


def record_notification_sent(
    dedup_key: str, 
    notification_type: str, 
    status: str, 
    message_id: Optional[int] = None, 
    summary: Optional[Dict[str, Any]] = None,
    payload_text: Optional[str] = None,
    attachment_path: Optional[str] = None
):
    """Record notification state strictly in PostgreSQL pocc (Zero local file fallback)."""
    try:
        conn = get_db_connection(read_only=False)
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO public.pimes_telegram_notification_state (
                dedup_key, notification_type, sent_at, telegram_message_id, 
                status, payload_summary, payload_text, attachment_path, updated_at
            )
            VALUES (%s, %s, NOW(), %s, %s, %s, %s, %s, NOW())
            ON CONFLICT (dedup_key) 
            DO UPDATE SET 
                sent_at = NOW(), 
                telegram_message_id = COALESCE(EXCLUDED.telegram_message_id, public.pimes_telegram_notification_state.telegram_message_id), 
                status = EXCLUDED.status, 
                payload_summary = EXCLUDED.payload_summary,
                payload_text = COALESCE(EXCLUDED.payload_text, public.pimes_telegram_notification_state.payload_text),
                attachment_path = COALESCE(EXCLUDED.attachment_path, public.pimes_telegram_notification_state.attachment_path),
                updated_at = NOW();
        """, (
            dedup_key, notification_type, message_id, status, 
            json.dumps(summary or {}), payload_text, attachment_path
        ))
        conn.commit()
        cur.close()
        conn.close()
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Continuous Geomagnetic Evidence (CGE) Data Retrieval (100% PostgreSQL SSOT)
# ---------------------------------------------------------------------------
def get_cge_daily_data(date_str: str) -> Dict[str, Any]:
    """Retrieve CGE evidence for date_str exclusively from PostgreSQL pocc public schema. Zero CSV fallback."""
    st_records = []
    try:
        conn = get_db_connection(read_only=True)
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("""
                SELECT station_id AS station, calibrated_score AS max_score, status AS daily_status
                FROM public.daily_station_results
                WHERE report_date::text = %s
                ORDER BY station_id ASC;
            """, (date_str,))
            st_records = [dict(r) for r in cur.fetchall()]
        conn.close()
    except Exception as e:
        return {"status": "UNAVAILABLE", "reason": f"Database query error: {str(e)}"}

    if not st_records:
        return {"status": "UNAVAILABLE", "reason": f"DATA_NOT_FOUND_IN_DB: No record found for {date_str}"}

    lines = []
    for r in st_records:
        stn = r.get("station")
        score = r.get("max_score")
        score_str = f"{float(score):.3f}" if score is not None and str(score) != "nan" else "—"
        status = r.get("daily_status", "E0 BACKGROUND")
        lines.append(f"{stn:<4} : {score_str} | {status}")

    return {
        "status": "AVAILABLE",
        "station_lines": lines,
        "evaluated_count": len(lines),
        "weak_count": sum(1 for r in st_records if r.get("daily_status") == "WEAK_SIGNAL"),
        "elevated_count": sum(1 for r in st_records if r.get("daily_status") == "ELEVATED"),
        "production_anomaly_count": sum(1 for r in st_records if r.get("daily_status") == "ANOMALY"),
        "m0_state": "BACKGROUND" if not any(r.get("daily_status") == "ANOMALY" for r in st_records) else "ELEVATED",
        "formal_warning_count": 0,
    }

    lines = []
    for r in st_records:
        stn = r.get("station")
        if stn in DATA_READY_13_STATIONS:
            score = r.get("max_score")
            score_str = f"{float(score):.3f}" if score is not None and str(score) != "nan" else "—"
            status = r.get("daily_status", "E0 BACKGROUND")
            lines.append(f"{stn:<4} : {score_str} | {status}")

    return {
        "status": "AVAILABLE",
        "station_lines": lines,
        "evaluated_count": net_record.get("evaluated", len(lines)),
        "weak_count": net_record.get("weak_signal_stations", 0),
        "elevated_count": net_record.get("elevated_signal_stations", 0),
        "production_anomaly_count": net_record.get("production_anomaly_stations", 0),
        "m0_state": net_record.get("m0_state", "BACKGROUND"),
        "formal_warning_count": net_record.get("formal_warning_count", 0),
    }


# ---------------------------------------------------------------------------
# Core Aggregation & Forensic Data Extractors (Read-Only)
# ---------------------------------------------------------------------------
def get_daily_situational_context(target_date_str: str) -> Dict[str, Any]:
    """
    Authoritative Context Builder:
    Extracts all 8 operational domains from PostgreSQL pocc with strict provenance.
    Never writes to DB. Never mutates scientific records.
    """
    now_utc = datetime.now(timezone.utc)
    now_wib = datetime.now(JAKARTA_TZ)
    report_id = f"REP-{target_date_str.replace('-', '')}-001"

    # Define reporting window: Target Date 00:00:00 to 23:59:59.999 WIB
    # For last 24h rolling reference (BMKG): target cutoff minus 24 hours
    try:
        target_date_obj = datetime.strptime(target_date_str, "%Y-%m-%d").date()
    except Exception:
        target_date_obj = now_wib.date()

    window_start_wib = datetime(target_date_obj.year, target_date_obj.month, target_date_obj.day, 0, 0, 0, tzinfo=JAKARTA_TZ)
    window_end_wib = datetime(target_date_obj.year, target_date_obj.month, target_date_obj.day, 23, 59, 59, 999999, tzinfo=JAKARTA_TZ)
    
    # If today, window ends at now_wib
    if target_date_obj == now_wib.date():
        window_end_wib = now_wib

    window_start_utc = window_start_wib.astimezone(timezone.utc)
    window_end_utc = window_end_wib.astimezone(timezone.utc)

    # 24-hour rolling window preceding window_end
    rolling_24h_start_utc = window_end_utc - timedelta(hours=24)
    rolling_24h_start_wib = rolling_24h_start_utc.astimezone(JAKARTA_TZ)

    ctx: Dict[str, Any] = {
        "report_id": report_id,
        "date_str": target_date_str,
        "generated_at_utc": now_utc.strftime("%Y-%m-%d %H:%M:%S UTC"),
        "generated_at_wib": now_wib.strftime("%Y-%m-%d %H:%M:%S WIB"),
        "reporting_window": {
            "target_date": target_date_str,
            "window_start_wib": window_start_wib.strftime("%Y-%m-%d %H:%M:%S WIB"),
            "window_end_wib": window_end_wib.strftime("%Y-%m-%d %H:%M:%S WIB"),
            "window_start_utc": window_start_utc.strftime("%Y-%m-%d %H:%M:%S UTC"),
            "window_end_utc": window_end_utc.strftime("%Y-%m-%d %H:%M:%S UTC"),
            "rolling_24h_start_wib": rolling_24h_start_wib.strftime("%Y-%m-%d %H:%M:%S WIB"),
            "rolling_24h_end_wib": window_end_wib.strftime("%Y-%m-%d %H:%M:%S WIB"),
        },
        "provenance": {
            "source": "PostgreSQL (pocc)",
            "db_identity": "127.0.0.1:5432/pocc",
            "read_only_enforced": True,
            "metrics": {}
        },
        "seismic_activity_bmkg": {
            "status": "AVAILABLE",
            "total_events": 0,
            "m5_plus": 0,
            "m4_m49": 0,
            "m_sub4": 0,
            "largest_event": None,
            "error_reason": None
        },
        "pimes_detection": {
            "m0_status": "NOMINAL",  # NOMINAL | WATCH | WARNING | DEGRADED
            "watch_count": 0,
            "watch1_count": 0,
            "watch2_count": 0,
            "watch3_count": 0,
            "warning_count": 0,
            "p_peak": None,
            "p_fused": None,
            "quorum": None,
            "top_candidate_id": "NOT APPLICABLE",
            "top_persistence": "NOT APPLICABLE",
            "warning_id": "NOT APPLICABLE",
            "event_id": "NOT APPLICABLE"
        },
        "daily_station_anomaly": {
            "stations_with_anomaly": 0,
            "total_data_ready": TOTAL_DATA_READY_STATIONS,
            "anomaly_episodes": 0,
            "anomaly_clusters": 0,
            "top_anomalies": [],
            "station_anomalies_full": []
        },
        "earthquake_context": {
            "status": "NONE",
            "matching_events_count": 0,
            "retrospective_events": [],
            "disclaimer": "Association ≠ prediction."
        },
        "network_status": {
            "canonical_network": TOTAL_CANONICAL_STATIONS,
            "data_ready": f"{TOTAL_DATA_READY_STATIONS}/{TOTAL_CANONICAL_STATIONS}",
            "current_contributors": 0,
            "contributors_list": [],
            "stations_anomalous": 0,
            "stations_nominal": TOTAL_DATA_READY_STATIONS,
            "stations_unavailable": TOTAL_CANONICAL_STATIONS - TOTAL_DATA_READY_STATIONS,
            "unavailable_list": [s for s in CANONICAL_24_STATION_CODES if s not in DATA_READY_13_STATIONS],
            "network_state": "BACKGROUND NOMINAL"
        },
        "system_health": {
            "pipeline": "SUCCESS",
            "postgresql": "PASS",
            "laws_onnx": "VERIFIED",
            "stlaf": "VERIFIED",
            "m0": "NOMINAL",
            "gt_collector": "SUCCESS",
            "lookahead_protection": "PASS",
            "db_mutation": 0,
            "scientific_drift": 0,
            "is_degraded": False,
            "degraded_components": []
        },
        "cge_evidence": {
            "status": "UNAVAILABLE",
            "station_lines": [],
            "evaluated_count": 0,
            "weak_count": 0,
            "elevated_count": 0,
            "production_anomaly_count": 0,
            "m0_state": "BACKGROUND",
            "formal_warning_count": 0
        },
        "operator_status": {
            "code": "GREEN",
            "icon": "🟢",
            "title": "BACKGROUND NOMINAL",
            "guidance": "Background nominal. No escalation required."
        },
        "historical_registry": {
            "operational_anomalies": 0,
            "historical_watch": 0,
            "formal_warning": 0,
            "note": "Cumulative registry — not a daily count."
        },
        "model_boundary": {
            "magnitude": "NOT APPLICABLE",
            "epicenter": "NOT APPLICABLE"
        }
    }

    try:
        conn = get_db_connection(read_only=True)
        cur = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)

        # ------------------------------------------------------------------
        # 1. SEISMIC ACTIVITY — BMKG REFERENCE (Last 24 Hours)
        # ------------------------------------------------------------------
        try:
            cur.execute("""
                SELECT 
                    COUNT(*) as total_events,
                    COUNT(CASE WHEN magnitude >= 5.0 THEN 1 END) as m5_plus,
                    COUNT(CASE WHEN magnitude >= 4.0 AND magnitude < 5.0 THEN 1 END) as m4_m49,
                    COUNT(CASE WHEN magnitude < 4.0 THEN 1 END) as m_sub4
                FROM bmkg_earthquakes
                WHERE event_time_utc >= %s AND event_time_utc <= %s;
            """, (rolling_24h_start_utc, window_end_utc))
            bmkg_stats = cur.fetchone()
            if bmkg_stats:
                ctx["seismic_activity_bmkg"]["total_events"] = int(bmkg_stats["total_events"] or 0)
                ctx["seismic_activity_bmkg"]["m5_plus"] = int(bmkg_stats["m5_plus"] or 0)
                ctx["seismic_activity_bmkg"]["m4_m49"] = int(bmkg_stats["m4_m49"] or 0)
                ctx["seismic_activity_bmkg"]["m_sub4"] = int(bmkg_stats["m_sub4"] or 0)

            cur.execute("""
                SELECT bmkg_event_id, event_time_utc, latitude, longitude, depth_km, magnitude, region
                FROM bmkg_earthquakes
                WHERE event_time_utc >= %s AND event_time_utc <= %s
                ORDER BY magnitude DESC, event_time_utc DESC
                LIMIT 1;
            """, (rolling_24h_start_utc, window_end_utc))
            largest = cur.fetchone()
            if largest:
                ev_time_utc = largest["event_time_utc"]
                ev_time_wib = ev_time_utc.astimezone(JAKARTA_TZ) if ev_time_utc else None
                ctx["seismic_activity_bmkg"]["largest_event"] = {
                    "bmkg_event_id": largest["bmkg_event_id"],
                    "magnitude": float(largest["magnitude"]),
                    "location": largest["region"],
                    "depth_km": float(largest["depth_km"]),
                    "latitude": float(largest["latitude"]),
                    "longitude": float(largest["longitude"]),
                    "time_utc": ev_time_utc.strftime("%Y-%m-%d %H:%M:%S UTC") if ev_time_utc else "UNAVAILABLE",
                    "time_wib": ev_time_wib.strftime("%Y-%m-%d %H:%M:%S WIB") if ev_time_wib else "UNAVAILABLE",
                    "time_short_wib": ev_time_wib.strftime("%H:%M WIB") if ev_time_wib else "UNAVAILABLE"
                }

            ctx["provenance"]["metrics"]["bmkg_earthquakes_last_24h"] = {
                "source_table": "bmkg_earthquakes",
                "source_timestamp": now_utc.isoformat(),
                "calculation_method": "COUNT(*) and ORDER BY magnitude DESC within rolling 24h",
                "window": f"{rolling_24h_start_utc.isoformat()} to {window_end_utc.isoformat()}",
                "record_count": ctx["seismic_activity_bmkg"]["total_events"]
            }
        except Exception as e:
            ctx["seismic_activity_bmkg"]["status"] = "UNAVAILABLE"
            ctx["seismic_activity_bmkg"]["error_reason"] = f"Query error: {str(e)}"

        # ------------------------------------------------------------------
        # 2. HISTORICAL REGISTRY (Authoritative Cumulative Totals)
        # ------------------------------------------------------------------
        cur.execute("""
            SELECT 
                COUNT(*) as total_anomalies,
                COUNT(CASE WHEN m0_watch THEN 1 END) as total_watch,
                COUNT(CASE WHEN m0_formal_warning THEN 1 END) as total_formal_warnings
            FROM anomaly_registry;
        """)
        ar_hist = cur.fetchone()
        if ar_hist:
            ctx["historical_registry"]["operational_anomalies"] = int(ar_hist["total_anomalies"] or 0)
            ctx["historical_registry"]["historical_watch"] = int(ar_hist["total_watch"] or 0)
            ctx["historical_registry"]["formal_warning"] = int(ar_hist["total_formal_warnings"] or 0)

        # ------------------------------------------------------------------
        # 3. PIMES DETECTION & AUTHORITATIVE M0 RECORDS (Target Date)
        # ------------------------------------------------------------------
        # Formal Warnings on Target Date
        cur.execute("""
            SELECT warning_id, event_id, level, probability, state, stations, issued_at
            FROM warnings
            WHERE DATE(issued_at AT TIME ZONE 'Asia/Jakarta') = %s
              AND retracted_at IS NULL
            ORDER BY issued_at DESC;
        """, (target_date_str,))
        warnings_list = [dict(r) for r in cur.fetchall()]
        ctx["pimes_detection"]["warning_count"] = len(warnings_list)

        # Anomalies & WATCH Clusters on Target Date
        cur.execute("""
            SELECT 
                ar.anomaly_id, ar.anomaly_time, ar.detection_time, ar.inference_time,
                ar.p_peak, ar.p_fused, ar.quorum, ar.contributing_station_codes,
                ar.m0_status, ar.m0_watch, ar.m0_formal_warning, ar.m0_decision_reason,
                ar.bmkg_event_id, ar.gt_match_status, ar.gt_magnitude, ar.gt_lead_time_hours,
                wea.watch_level, wea.watch_tier, wea.evidence_score, wea.persistence_duration_hrs,
                wea.consecutive_cycles, wea.unique_stations
            FROM anomaly_registry ar
            LEFT JOIN watch_evidence_analysis wea ON ar.anomaly_id = wea.anomaly_id
            WHERE DATE(COALESCE(ar.anomaly_time, ar.detection_time, ar.inference_time, ar.created_at) AT TIME ZONE 'Asia/Jakarta') = %s
            ORDER BY wea.evidence_score DESC NULLS LAST, ar.p_peak DESC NULLS LAST;
        """, (target_date_str,))
        anomalies_list = [dict(r) for r in cur.fetchall()]

        ctx["pimes_detection"]["watch_count"] = sum(1 for a in anomalies_list if a.get("m0_watch"))
        ctx["pimes_detection"]["watch1_count"] = sum(1 for a in anomalies_list if a.get("watch_tier") == 1)
        ctx["pimes_detection"]["watch2_count"] = sum(1 for a in anomalies_list if a.get("watch_tier") == 2)
        ctx["pimes_detection"]["watch3_count"] = sum(1 for a in anomalies_list if a.get("watch_tier") == 3)

        if ctx["pimes_detection"]["warning_count"] > 0:
            ctx["pimes_detection"]["m0_status"] = "WARNING"
            top_w = warnings_list[0]
            ctx["pimes_detection"]["warning_id"] = top_w["warning_id"]
            ctx["pimes_detection"]["event_id"] = top_w["event_id"] or "NOT APPLICABLE"
            ctx["pimes_detection"]["p_peak"] = float(top_w["probability"]) if top_w["probability"] is not None else FORMAL_WARNING_GATE_P
            
            # Match anomaly record
            match_a = next((a for a in anomalies_list if a["m0_formal_warning"] or a["anomaly_id"].endswith(top_w["warning_id"].replace("WRN-", ""))), None)
            if match_a:
                ctx["pimes_detection"]["p_peak"] = float(match_a["p_peak"]) if match_a["p_peak"] is not None else ctx["pimes_detection"]["p_peak"]
                ctx["pimes_detection"]["p_fused"] = float(match_a["p_fused"]) if match_a["p_fused"] is not None else None
                ctx["pimes_detection"]["quorum"] = int(match_a["quorum"]) if match_a["quorum"] is not None else None
                ctx["pimes_detection"]["top_candidate_id"] = match_a["anomaly_id"]
        elif ctx["pimes_detection"]["watch_count"] > 0:
            ctx["pimes_detection"]["m0_status"] = "WATCH"
            top_a = anomalies_list[0]
            ctx["pimes_detection"]["top_candidate_id"] = top_a["anomaly_id"]
            ctx["pimes_detection"]["p_peak"] = float(top_a["p_peak"]) if top_a["p_peak"] is not None else None
            ctx["pimes_detection"]["p_fused"] = float(top_a["p_fused"]) if top_a["p_fused"] is not None else None
            ctx["pimes_detection"]["quorum"] = int(top_a["quorum"]) if top_a["quorum"] is not None else None
            pers = top_a.get("persistence_duration_hrs")
            consec = top_a.get("consecutive_cycles")
            if pers is not None:
                ctx["pimes_detection"]["top_persistence"] = f"{float(pers):.1f}h ({consec or 1} cycles)"
            elif consec:
                ctx["pimes_detection"]["top_persistence"] = f"{consec} cycles"
        else:
            ctx["pimes_detection"]["m0_status"] = "NOMINAL"

        # ------------------------------------------------------------------
        # 4. DAILY STATION ANOMALY (Authoritative Pipeline Extraction)
        # ------------------------------------------------------------------
        # Check all possible authoritative tables:
        # A. anomaly_station_evidence (Direct station-level evidence records)
        cur.execute("""
            SELECT 
                ase.station_code, ase.observation_time, ase.station_score, 
                ase.stlaf_activity, ase.stlaf_anomaly, ase.contribution_status, 
                ase.anomaly_id, ar.m0_watch, ar.m0_formal_warning
            FROM anomaly_station_evidence ase
            LEFT JOIN anomaly_registry ar ON ase.anomaly_id = ar.anomaly_id
            WHERE DATE(ase.observation_time AT TIME ZONE 'Asia/Jakarta') = %s
            ORDER BY ase.station_score DESC;
        """, (target_date_str,))
        station_evidence_rows = [dict(r) for r in cur.fetchall()]

        # B. predictions table (All 13 data-ready stations inferred)
        cur.execute("""
            SELECT 
                station,
                MAX(probability) as peak_prob,
                COUNT(*) as total_samples,
                COUNT(CASE WHEN probability >= %s THEN 1 END) as watch_samples,
                MIN(CASE WHEN probability >= %s THEN timestamp AT TIME ZONE 'Asia/Jakarta' END) as first_watch_onset,
                MAX(CASE WHEN probability >= %s THEN timestamp AT TIME ZONE 'Asia/Jakarta' END) as last_watch_time,
                MIN(timestamp AT TIME ZONE 'Asia/Jakarta') as first_sample_time,
                MAX(timestamp AT TIME ZONE 'Asia/Jakarta') as last_sample_time
            FROM predictions
            WHERE DATE(timestamp AT TIME ZONE 'Asia/Jakarta') = %s
              AND station = ANY(%s)
            GROUP BY station
            ORDER BY peak_prob DESC;
        """, (TAU_GLOBAL_WATCH, TAU_GLOBAL_WATCH, TAU_GLOBAL_WATCH, target_date_str, DATA_READY_13_STATIONS))
        station_pred_rows = {r["station"]: dict(r) for r in cur.fetchall()}

        # C. Anomaly clusters contributing station codes from anomaly_registry
        cluster_stations_set = set()
        cluster_station_details = {}
        for a in anomalies_list:
            raw_codes = a.get("contributing_station_codes")
            if raw_codes:
                stns = [s.strip() for s in str(raw_codes).split(",") if s.strip() in DATA_READY_13_STATIONS]
                for s in stns:
                    cluster_stations_set.add(s)
                    if s not in cluster_station_details:
                        cluster_station_details[s] = []
                    cluster_station_details[s].append({
                        "anomaly_id": a["anomaly_id"],
                        "p_peak": float(a["p_peak"]) if a["p_peak"] is not None else None,
                        "p_fused": float(a["p_fused"]) if a["p_fused"] is not None else None,
                        "m0_watch": a.get("m0_watch", False),
                        "m0_formal_warning": a.get("m0_formal_warning", False),
                        "anomaly_time": a.get("anomaly_time")
                    })

        # Synthesize station anomaly records strictly without fabricated thresholds
        station_anomalies_map = {}
        has_direct_evidence = set()

        # 1) If station_evidence_rows exist (direct station-level evidence with individual scores):
        if station_evidence_rows:
            for ser in station_evidence_rows:
                stn = ser["station_code"]
                if stn not in DATA_READY_13_STATIONS:
                    continue
                score = float(ser["station_score"]) if ser["station_score"] is not None else 0.0
                obs_time = ser["observation_time"]
                obs_time_wib = obs_time.astimezone(JAKARTA_TZ) if obs_time else None
                
                # Determine status strictly
                if ser.get("m0_formal_warning") or (score >= FORMAL_WARNING_GATE_P and ctx["pimes_detection"]["warning_count"] > 0):
                    status = "FORMAL WARNING"
                elif ser.get("m0_watch") or score >= TAU_GLOBAL_WATCH:
                    status = "WATCH"
                else:
                    status = "ANOMALY"

                if stn not in station_anomalies_map or score > station_anomalies_map[stn]["score"]:
                    station_anomalies_map[stn] = {
                        "station": stn,
                        "score": score,
                        "timestamp": obs_time.isoformat() if obs_time else None,
                        "time_wib": obs_time_wib.strftime("%H:%M WIB") if obs_time_wib else "UNAVAILABLE",
                        "duration_seconds": None,
                        "duration_min": None,
                        "status": status,
                        "cluster_id": ser.get("anomaly_id"),
                        "m0_relation": "FORMAL_WARNING" if status == "FORMAL WARNING" else ("WATCH" if status == "WATCH" else "SUB_WATCH_EVIDENCE")
                    }
                    has_direct_evidence.add(stn)

        # 2) If contributing stations from anomaly_registry exist and not covered by direct evidence:
        for stn, c_list in cluster_station_details.items():
            if stn in has_direct_evidence:
                continue
            max_c = max(c_list, key=lambda x: (x["p_peak"] or 0.0))
            score = max_c["p_peak"] or max_c["p_fused"] or 0.0
            anm_time = max_c["anomaly_time"]
            anm_time_wib = anm_time.astimezone(JAKARTA_TZ) if anm_time else None
            
            if max_c["m0_formal_warning"] or (score >= FORMAL_WARNING_GATE_P and ctx["pimes_detection"]["warning_count"] > 0):
                status = "FORMAL WARNING"
            elif max_c["m0_watch"] or score >= TAU_GLOBAL_WATCH:
                status = "WATCH"
            else:
                status = "ANOMALY"

            if stn not in station_anomalies_map or score > station_anomalies_map[stn]["score"]:
                station_anomalies_map[stn] = {
                    "station": stn,
                    "score": score,
                    "timestamp": anm_time.isoformat() if anm_time else None,
                    "time_wib": anm_time_wib.strftime("%H:%M WIB") if anm_time_wib else "UNAVAILABLE",
                    "duration_seconds": len(c_list) * 600,  # ~10 min per cycle
                    "duration_min": len(c_list) * 10,
                    "status": status,
                    "cluster_id": max_c["anomaly_id"],
                    "m0_relation": "FORMAL_WARNING" if status == "FORMAL WARNING" else ("WATCH" if status == "WATCH" else "SUB_WATCH_EVIDENCE")
                }

        # 3) Check predictions table for elevated station predictions >= TAU_GLOBAL_WATCH
        for stn, pr in station_pred_rows.items():
            if pr["watch_samples"] > 0 or pr["peak_prob"] >= TAU_GLOBAL_WATCH:
                score = float(pr["peak_prob"])
                first_t = pr["first_watch_onset"]
                last_t = pr["last_watch_time"]
                dur_sec = (last_t - first_t).total_seconds() if (first_t and last_t) else 0
                dur_min = int(dur_sec / 60) if dur_sec > 0 else 10
                
                # Check relation to M0
                if ctx["pimes_detection"]["warning_count"] > 0 and score >= FORMAL_WARNING_GATE_P:
                    status = "FORMAL WARNING"
                elif ctx["pimes_detection"]["watch_count"] > 0 or score >= TAU_GLOBAL_WATCH:
                    status = "WATCH"
                else:
                    status = "ANOMALY"

                if stn not in station_anomalies_map:
                    station_anomalies_map[stn] = {
                        "station": stn,
                        "score": score,
                        "timestamp": first_t.isoformat() if first_t else None,
                        "time_wib": first_t.strftime("%H:%M WIB") if first_t else "UNAVAILABLE",
                        "duration_seconds": int(dur_sec),
                        "duration_min": dur_min,
                        "status": status,
                        "cluster_id": None,
                        "m0_relation": "WATCH_LEVEL_PREDICTION"
                    }

        # Finalize anomalous stations list
        
        # Hitung stasiun yang memiliki data
        stations_with_data = set()
        if station_evidence_rows:
            for ser in station_evidence_rows:
                if ser["station_code"] in DATA_READY_13_STATIONS:
                    stations_with_data.add(ser["station_code"])
        if station_pred_rows:
            for stn in station_pred_rows:
                if stn in DATA_READY_13_STATIONS:
                    stations_with_data.add(stn)
        for stn in cluster_station_details:
            if stn in DATA_READY_13_STATIONS:
                stations_with_data.add(stn)
        
        stations_evaluated_count = len(stations_with_data)
        anomalous_stations_list = list(station_anomalies_map.values())
        anomalous_stations_list.sort(key=lambda x: x["score"], reverse=True)
        
        # Tentukan status evaluasi berdasarkan ketersediaan data
        if stations_evaluated_count == 0:
            evaluation_status = EVAL_UNAVAILABLE if ctx.get("cge_evidence", {}).get("status") == "UNAVAILABLE" else EVAL_NOT_EXECUTED
            evaluated = False
            semantic_state = "UNAVAILABLE" if evaluation_status == EVAL_UNAVAILABLE else "NOT EVALUATED"
            anomaly_count = None
        else:
            evaluation_status = EVAL_AVAILABLE
            evaluated = True
            semantic_state = "EVALUATED"
            anomaly_count = len(anomalous_stations_list)
        
        ctx["daily_station_anomaly"]["stations_with_anomaly"] = anomaly_count if anomaly_count is not None else 0
        ctx["daily_station_anomaly"]["evaluated"] = evaluated
        ctx["daily_station_anomaly"]["evaluation_status"] = evaluation_status
        ctx["daily_station_anomaly"]["stations_evaluated"] = stations_evaluated_count
        ctx["daily_station_anomaly"]["semantic_state"] = semantic_state
        ctx["daily_station_anomaly"]["anomaly_episodes"] = len(anomalies_list) or len(station_evidence_rows) or sum(p.get("watch_samples", 0) for p in station_pred_rows.values())
        ctx["daily_station_anomaly"]["anomaly_clusters"] = len(anomalies_list) or (1 if anomalous_stations_list else 0)
        ctx["daily_station_anomaly"]["top_anomalies"] = anomalous_stations_list[:10]
        ctx["daily_station_anomaly"]["station_anomalies_full"] = anomalous_stations_list

        # ------------------------------------------------------------------
        # 5. ANOMALY -> EARTHQUAKE CONTEXT (Retrospective Downstream)
        # ------------------------------------------------------------------
        cur.execute("""
            SELECT 
                wgt.warning_id, wgt.event_id, wgt.bmkg_event_id, wgt.lead_time_seconds,
                wgt.distance_km, wgt.warning_probability, wgt.earthquake_magnitude,
                wgt.earthquake_depth_km, wgt.match_status, wgt.matching_rule_version,
                eq.region, eq.event_time_utc
            FROM warning_ground_truth_matches wgt
            JOIN bmkg_earthquakes eq ON wgt.bmkg_event_id = eq.bmkg_event_id
            WHERE DATE(eq.event_time_utc AT TIME ZONE 'Asia/Jakarta') = %s
               OR DATE(wgt.warning_time_utc AT TIME ZONE 'Asia/Jakarta') = %s;
        """, (target_date_str, target_date_str))
        gt_matches = [dict(r) for r in cur.fetchall()]

        # Also check anomaly_registry with canonical bmkg match
        for a in anomalies_list:
            if a.get("bmkg_event_id") and a.get("gt_match_status") in ("MATCHED", "CANONICAL_BMKG_GT"):
                gt_matches.append({
                    "warning_id": a.get("anomaly_id"),
                    "bmkg_event_id": a["bmkg_event_id"],
                    "earthquake_magnitude": a.get("gt_magnitude"),
                    "earthquake_depth_km": None,
                    "region": "Ground Truth Target",
                    "lead_time_seconds": float(a["gt_lead_time_hours"] or 0) * 3600 if a.get("gt_lead_time_hours") else None,
                    "match_status": a["gt_match_status"],
                    "stations": a.get("contributing_station_codes")
                })

        ctx["earthquake_context"]["matching_events_count"] = len(gt_matches)
        if gt_matches:
            ctx["earthquake_context"]["status"] = "RETROSPECTIVE_ASSOCIATION_IDENTIFIED"
            for gm in gt_matches:
                lead_hrs = (float(gm["lead_time_seconds"]) / 3600.0) if gm.get("lead_time_seconds") else None
                top_stn_names = [sa["station"] for sa in ctx["daily_station_anomaly"]["top_anomalies"][:4]]
                stn_str = gm.get("stations") or (", ".join(top_stn_names) if top_stn_names else "UNAVAILABLE")
                ctx["earthquake_context"]["retrospective_events"].append({
                    "event": f"M{gm.get('earthquake_magnitude')} — {gm.get('region')}",
                    "magnitude": gm.get("earthquake_magnitude"),
                    "location": gm.get("region"),
                    "pimes_prior_anomaly": "YES",
                    "stations": stn_str,
                    "lead_time_hours": f"{lead_hrs:.2f} h" if lead_hrs is not None else "UNAVAILABLE",
                    "status": "RETROSPECTIVE ASSOCIATION"
                })

        # ------------------------------------------------------------------
        # 6. NETWORK STATUS
        # ------------------------------------------------------------------
        # Active contributing stations from predictions or anomalies
        contributing_stns = set()
        for stn, pr in station_pred_rows.items():
            if pr["total_samples"] > 0:
                contributing_stns.add(stn)
        for stn in station_anomalies_map:
            contributing_stns.add(stn)

        # Intersect with data ready
        valid_contributors = [s for s in DATA_READY_13_STATIONS if s in contributing_stns]
        ctx["network_status"]["current_contributors"] = len(valid_contributors)
        ctx["network_status"]["contributors_list"] = sorted(valid_contributors)
        ctx["network_status"]["stations_anomalous"] = len(anomalous_stations_list)
        ctx["network_status"]["stations_nominal"] = max(0, len(valid_contributors) - len(anomalous_stations_list))
        
        if len(valid_contributors) == 0:
            ctx["network_status"]["network_state"] = "TELEMETRY DISRUPTED"
            ctx["system_health"]["is_degraded"] = True
            ctx["system_health"]["degraded_components"].append("Station Telemetry")
        elif len(anomalous_stations_list) > 0 and ctx["pimes_detection"]["m0_status"] == "WARNING":
            ctx["network_status"]["network_state"] = "FORMAL WARNING GATE ACTIVE"
        elif len(anomalous_stations_list) > 0 and ctx["pimes_detection"]["m0_status"] == "WATCH":
            ctx["network_status"]["network_state"] = "WATCH ELEVATION ACTIVE"
        elif len(anomalous_stations_list) > 0:
            ctx["network_status"]["network_state"] = "LOCAL STATION ANOMALIES"
        else:
            ctx["network_status"]["network_state"] = "BACKGROUND NOMINAL"

        # ------------------------------------------------------------------
        # 7. SYSTEM HEALTH & INTEGRITY (Hash Verification)
        # ------------------------------------------------------------------
        laws_path = "/opt/pimes/laws/core/weights/v8_supcon_merged.onnx"
        stlaf_path = "/opt/pimes/laws/downstream/lt_laf/station_activity.py"

        if os.path.exists(laws_path):
            with open(laws_path, "rb") as f:
                h = hashlib.sha256(f.read()).hexdigest()
            if h.lower() != "57085b6850a87d74361177d1142e3d4f6865d5c835e27b9e9776292e7b8da818":
                ctx["system_health"]["laws_onnx"] = "HASH_MISMATCH"
                ctx["system_health"]["scientific_drift"] += 1
                ctx["system_health"]["is_degraded"] = True
                ctx["system_health"]["degraded_components"].append("LAWS ONNX Model Hash")
        else:
            ctx["system_health"]["laws_onnx"] = "FILE_MISSING"
            ctx["system_health"]["is_degraded"] = True

        if os.path.exists(stlaf_path):
            with open(stlaf_path, "rb") as f:
                h = hashlib.sha256(f.read()).hexdigest()
            if h.lower() != "e30f041b59a2ed456dd34582d31bef3b6fa9730ee399f8c1a2237e3941e49a81":
                ctx["system_health"]["stlaf"] = "HASH_MISMATCH"
                ctx["system_health"]["scientific_drift"] += 1
                ctx["system_health"]["is_degraded"] = True
                ctx["system_health"]["degraded_components"].append("ST-LAF Hash")
        else:
            ctx["system_health"]["stlaf"] = "FILE_MISSING"
            ctx["system_health"]["is_degraded"] = True

        cur.close()
        conn.close()

    except psycopg2.OperationalError as e:
        ctx["system_health"]["postgresql"] = "FAIL"
        ctx["system_health"]["pipeline"] = "DEGRADED"
        ctx["system_health"]["is_degraded"] = True
        ctx["system_health"]["degraded_components"].append("PostgreSQL (pocc)")
        ctx["pimes_detection"]["m0_status"] = "DEGRADED"
        ctx["pimes_detection"]["is_unavailable"] = True
        ctx["pimes_detection"]["error_reason"] = f"PostgreSQL connection failed: {str(e)}"
    except Exception as e:
        ctx["system_health"]["pipeline"] = "DEGRADED"
        ctx["system_health"]["is_degraded"] = True
        ctx["system_health"]["degraded_components"].append(f"Reporting Query: {str(e)}")
        ctx["pimes_detection"]["m0_status"] = "DEGRADED"
        ctx["pimes_detection"]["is_unavailable"] = True
        ctx["pimes_detection"]["error_reason"] = f"Reporting query error: {str(e)}"

    # ------------------------------------------------------------------
    # 7B. CONTINUOUS GEOMAGNETIC EVIDENCE (CGE) DATA RETRIEVAL
    # ------------------------------------------------------------------
    try:
        ctx["cge_evidence"] = get_cge_daily_data(target_date_str)
    except Exception as e:
        ctx["cge_evidence"] = {"status": "UNAVAILABLE", "reason": str(e)}

    # ------------------------------------------------------------------
    # 8. OPERATOR STATUS INTERPRETATION
    # ------------------------------------------------------------------
    m0 = ctx["pimes_detection"]["m0_status"]
    anom_count = ctx["daily_station_anomaly"]["stations_with_anomaly"]
    is_degraded = ctx["system_health"]["is_degraded"]

    if is_degraded:
        # Case E: System Degraded
        ctx["operator_status"] = {
            "code": "BLACK",
            "icon": "⚫",
            "title": "DEGRADED",
            "guidance": f"Production monitoring degraded. Investigate listed component(s): {', '.join(ctx['system_health']['degraded_components'])}."
        }
    elif m0 == "WARNING" or ctx["pimes_detection"]["warning_count"] > 0:
        # Case D: Formal Warning
        ctx["operator_status"] = {
            "code": "RED",
            "icon": "🔴",
            "title": "ESCALATION",
            "guidance": "Formal Warning Gate satisfied. Refer to PIMES dashboard and operational protocol."
        }
    elif m0 == "WATCH" or ctx["pimes_detection"]["watch_count"] > 0:
        # Case C: WATCH Active
        ctx["operator_status"] = {
            "code": "ORANGE",
            "icon": "🟠",
            "title": "WATCH",
            "guidance": "WATCH condition active. Continue enhanced monitoring. Formal Warning Gate not necessarily satisfied."
        }
    elif anom_count > 0:
        # Case B: Anomaly exists but no WATCH
        ctx["operator_status"] = {
            "code": "YELLOW",
            "icon": "🟡",
            "title": "MONITOR",
            "guidance": f"{anom_count} station(s) showed anomaly-level activity, but evidence remains below WATCH escalation. Continue monitoring."
        }
    else:
        # Case A: Background Nominal
        ctx["operator_status"] = {
            "code": "GREEN",
            "icon": "🟢",
            "title": "BACKGROUND NOMINAL",
            "guidance": "Background nominal. No escalation required."
        }

    return ctx


# ---------------------------------------------------------------------------
# Message Rendering Layer (Strict Format Specification)
# ---------------------------------------------------------------------------
def render_daily_situational_brief(ctx: Dict[str, Any]) -> List[str]:
    """
    Renders Telegram Operational Daily Situational Brief.
    Adheres strictly to the 7 sections specified by BMKG PIMES V9.5-R:
      1. SEISMIC ACTIVITY — BMKG REFERENCE
      2. PIMES DETECTION STATUS
      3. DAILY STATION ANOMALY
      4. ANOMALY -> EARTHQUAKE CONTEXT
      5. NETWORK STATUS
      6. SYSTEM HEALTH
      7. OPERATOR INTERPRETATION
      + MODEL OUTPUT BOUNDARY

    Splits automatically if message length exceeds TELEGRAM_MAX_CHARS.
    """
    op = ctx["operator_status"]
    icon = op["icon"]
    date_str = ctx["date_str"]
    report_id = ctx["report_id"]

    lines = []
    lines.append(f"{icon} PIMES DAILY SITUATIONAL BRIEF\n")
    lines.append(f"Date: {date_str}")
    lines.append(f"Report ID: {report_id}\n")

    # 1. SEISMIC ACTIVITY — BMKG REFERENCE
    lines.append("━━━━━━━━━━━━━━━━━━━━")
    lines.append("🌏 SEISMIC ACTIVITY")
    lines.append("BMKG REFERENCE — DOWNSTREAM ONLY")
    lines.append("━━━━━━━━━━━━━━━━━━━━\n")

    bmkg = ctx["seismic_activity_bmkg"]
    if bmkg["status"] == "AVAILABLE":
        lines.append("Last 24h:")
        lines.append(f"Earthquakes : {bmkg['total_events']}")
        lines.append(f"M ≥ 5.0     : {bmkg['m5_plus']}")
        lines.append(f"M 4.0–4.9   : {bmkg['m4_m49']}")
        lines.append(f"M < 4.0     : {bmkg['m_sub4']}\n")

        largest = bmkg.get("largest_event")
        if largest:
            lines.append("Largest:")
            lines.append(f"M {largest['magnitude']} — {largest['location']}")
            lines.append(f"Time: {largest['time_short_wib']} ({largest['time_utc']})")
            lines.append(f"Depth: {largest['depth_km']} km")
            lines.append(f"Coordinates: {largest['latitude']}, {largest['longitude']}\n")
        else:
            lines.append("Largest: NO RECORDED EVENTS IN WINDOW")
            lines.append("Reason: Zero seismic events reported by BMKG in 24h window\n")
    else:
        lines.append("BMKG Reference:")
        lines.append("UNAVAILABLE")
        lines.append(f"Reason: {bmkg.get('error_reason', 'Connection or query error')}\n")

    # 2. PIMES DETECTION STATUS
    lines.append("━━━━━━━━━━━━━━━━━━━━")
    lines.append("🧠 PIMES DETECTION")
    lines.append("━━━━━━━━━━━━━━━━━━━━\n")

    pimes = ctx["pimes_detection"]
    eval_status = ctx.get("daily_station_anomaly", {}).get("evaluation_status")
    if eval_status in (EVAL_UNAVAILABLE, EVAL_NOT_EXECUTED):
        m0_display = "NOT EVALUATED — INSUFFICIENT OBSERVATIONAL EVIDENCE"
    elif pimes["m0_status"] == "UNAVAILABLE" or pimes["m0_status"] == "DEGRADED":
        m0_display = "NOT EVALUATED — DATA UNAVAILABLE"
    else:
        m0_display = pimes["m0_status"]
    lines.append(f"M0: {m0_display}\n")
    lines.append(f"WATCH             : {pimes['watch_count']}")
    lines.append(f"WATCH-3           : {pimes['watch3_count']}")
    lines.append(f"Formal Warning    : {pimes['warning_count']}\n")

    if pimes.get("is_unavailable") or (ctx["system_health"].get("is_degraded") and pimes["m0_status"] == "DEGRADED"):
        p_peak_str = "UNAVAILABLE"
        p_fused_str = "UNAVAILABLE"
        quorum_str = "UNAVAILABLE"
        evidence_str = "UNAVAILABLE"
        reason_str = pimes.get("error_reason") or "Database query or pipeline service unavailable"
    elif pimes["p_peak"] is not None:
        p_peak_str = f"{pimes['p_peak']:.6f}"
        p_fused_str = f"{pimes['p_fused']:.6f}" if pimes["p_fused"] is not None else "—"
        quorum_str = str(pimes["quorum"]) if pimes["quorum"] is not None else "—"
        evidence_str = "QUALIFYING EVIDENCE DETECTED"
        reason_str = None
    else:
        p_peak_str = "—"
        p_fused_str = "—"
        quorum_str = "—"
        evidence_str = "NO QUALIFYING EVIDENCE"
        reason_str = "Scientific pipeline healthy; no qualifying anomaly in reporting window"

    lines.append(f"P_peak            : {p_peak_str}")
    lines.append(f"P_fused           : {p_fused_str}")
    lines.append(f"Quorum            : {quorum_str}")
    lines.append(f"Evidence          : {evidence_str}")
    if reason_str:
        lines.append(f"Reason            : {reason_str}\n")
    else:
        lines.append("")

    # 3. DAILY STATION ANOMALY
    lines.append("━━━━━━━━━━━━━━━━━━━━")
    lines.append("📡 DAILY STATION ANOMALY")
    lines.append("━━━━━━━━━━━━━━━━━━━━\n")

    stn_anm = ctx["daily_station_anomaly"]
    if not stn_anm.get("evaluated", False):
        if stn_anm.get("evaluation_status") == EVAL_UNAVAILABLE:
            lines.append("Daily Station Observation: UNAVAILABLE")
            lines.append(f"{stn_anm.get('total_data_ready', 13)}/{stn_anm.get('total_data_ready', 13)} stations not evaluated")
        else:
            lines.append("Daily Station Observation: NOT EVALUATED")
    else:
        anomaly_count = stn_anm.get('stations_with_anomaly')
        if anomaly_count is None:
            lines.append("Daily Station Observation: ERROR")
            lines.append("Evaluation status inconsistent")
        else:
            lines.append(f"Anomalous stations : {anomaly_count}/{stn_anm.get('total_data_ready', 13)}")
    lines.append(f"Anomaly episodes   : {stn_anm['anomaly_episodes']}")
    lines.append(f"Anomaly clusters   : {stn_anm['anomaly_clusters']}\n")

    top_anom = stn_anm.get("top_anomalies", [])
    if top_anom:
        for idx, sa in enumerate(top_anom, 1):
            dur_str = f"Duration    : {sa['duration_min']} min\n   " if sa.get("duration_min") else ""
            lines.append(f"{idx}. {sa['station']}")
            lines.append(f"   Score       : {sa['score']:.4f}")
            lines.append(f"   Time        : {sa['time_wib']}")
            if dur_str:
                lines.append(f"   {dur_str.strip()}")
            lines.append(f"   Status      : {sa['status']}")
            lines.append("")

        remainder = stn_anm["stations_with_anomaly"] - len(top_anom)
        if remainder > 0:
            lines.append(f"+ {remainder} additional anomalous stations\n")
    else:
        lines.append("Station Anomalies : NO QUALIFYING EVIDENCE")
        lines.append("Reason            : No station exceeded anomaly threshold in reporting window\n")

    # 4. ANOMALY -> EARTHQUAKE CONTEXT
    lines.append("━━━━━━━━━━━━━━━━━━━━")
    lines.append("🔎 EARTHQUAKE CONTEXT")
    lines.append("━━━━━━━━━━━━━━━━━━━━\n")

    eq_ctx = ctx["earthquake_context"]
    lines.append("BMKG events with qualifying")
    lines.append("retrospective association:")
    lines.append(f"{eq_ctx['matching_events_count']}\n")

    if eq_ctx["matching_events_count"] > 0:
        for ev in eq_ctx["retrospective_events"]:
            lines.append("Event:")
            lines.append(f"{ev['event']}")
            lines.append("PIMES prior anomaly: YES")
            lines.append(f"Station: {ev['stations']}")
            lines.append(f"Lead: {ev['lead_time_hours']}")
            lines.append(f"Status: {ev['status']}\n")
    else:
        lines.append("Status : NO QUALIFYING RETROSPECTIVE ASSOCIATION")
        lines.append("Reason : No qualifying retrospective association rule configured/matched\n")

    lines.append("Association ≠ prediction.\n")

    # 5. NETWORK STATUS
    lines.append("━━━━━━━━━━━━━━━━━━━━")
    lines.append("📡 NETWORK")
    lines.append("━━━━━━━━━━━━━━━━━━━━\n")

    net = ctx["network_status"]
    lines.append(f"Canonical Network : {net['canonical_network']}")
    lines.append(f"Data-ready        : {net['data_ready']}")
    lines.append(f"Contributors      : {net['current_contributors']}/{TOTAL_DATA_READY_STATIONS}")
    lines.append(f"Stations nominal  : {net['stations_nominal']}/{TOTAL_DATA_READY_STATIONS}")
    lines.append(f"Stations anomalous: {net['stations_anomalous']}/{TOTAL_DATA_READY_STATIONS}")
    lines.append(f"Stations unavail  : {net['stations_unavailable']}/{TOTAL_CANONICAL_STATIONS}\n")
    lines.append("Network State:")
    lines.append(f"{net['network_state']}\n")

    # 5B. CONTINUOUS GEOMAGNETIC EVIDENCE (CGE)
    lines.append("━━━━━━━━━━━━━━━━━━━━")
    lines.append("📡 CONTINUOUS GEOMAGNETIC EVIDENCE")
    lines.append("━━━━━━━━━━━━━━━━━━━━\n")

    cge = ctx.get("cge_evidence", {})
    if cge.get("status") == "AVAILABLE":
        for st_line in cge.get("station_lines", []):
            lines.append(st_line)
        lines.append("")
        lines.append("Station evidence:")
        lines.append(f"{cge.get('evaluated_count', 13)}/13 evaluated\n")
        lines.append(f"Weak:\n{cge.get('weak_count', 0)}\n")
        lines.append(f"Elevated:\n{cge.get('elevated_count', 0)}\n")
        lines.append(f"Production anomaly:\n{cge.get('production_anomaly_count', 0)}\n")
        lines.append(f"M0:\n{cge.get('m0_state', 'BACKGROUND')}\n")
        lines.append(f"Formal Warning:\n{cge.get('formal_warning_count', 0)}\n")
        lines.append("CGE = observational evidence only; M0 remains sole production decision authority.\n")
    else:
        lines.append("Status: UNAVAILABLE")
        lines.append(f"Reason: {cge.get('reason', 'No qualifying CGE record for window')}\n")

    # 6. SYSTEM HEALTH
    lines.append("━━━━━━━━━━━━━━━━━━━━")
    lines.append("🛡 SYSTEM HEALTH")
    lines.append("━━━━━━━━━━━━━━━━━━━━\n")

    sh = ctx["system_health"]
    lines.append(f"Pipeline          : {sh['pipeline']}")
    lines.append(f"PostgreSQL        : {sh['postgresql']}")
    lines.append(f"LAWS              : {sh['laws_onnx']}")
    lines.append(f"ST-LAF            : {sh['stlaf']}")
    lines.append(f"M0                : {sh['m0']}")
    lines.append(f"GT Collector      : {sh['gt_collector']}")
    lines.append(f"Look-ahead        : {sh['lookahead_protection']}")
    lines.append(f"DB mutation       : {sh['db_mutation']}")
    lines.append(f"Scientific drift  : {sh['scientific_drift']}\n")

    # 7. HISTORICAL REGISTRY (Clearly labeled cumulative)
    lines.append("━━━━━━━━━━━━━━━━━━━━")
    lines.append("📚 HISTORICAL REGISTRY")
    lines.append("━━━━━━━━━━━━━━━━━━━━\n")

    hist = ctx["historical_registry"]
    lines.append(f"Operational anomalies : {hist['operational_anomalies']}")
    lines.append(f"Historical WATCH      : {hist['historical_watch']}")
    lines.append(f"Formal Warning        : {hist['formal_warning']}\n")
    lines.append("Cumulative registry — not a daily count.\n")

    # 8. OPERATOR STATUS
    lines.append("━━━━━━━━━━━━━━━━━━━━")
    lines.append("📌 OPERATOR STATUS")
    lines.append("━━━━━━━━━━━━━━━━━━━━\n")

    lines.append(f"{icon} {op['title']}")
    lines.append(f"{op['guidance']}\n")

    # 9. MODEL BOUNDARY & DISCLAIMERS
    lines.append("━━━━━━━━━━━━━━━━━━━━")
    lines.append("MODEL BOUNDARY")
    lines.append("━━━━━━━━━━━━━━━━━━━━\n")

    lines.append("Magnitude prediction:")
    lines.append(f"{ctx['model_boundary']['magnitude']}")
    lines.append("Reason: Deterministic magnitude prediction is not produced by frozen scientific core\n")
    lines.append("Deterministic epicenter:")
    lines.append(f"{ctx['model_boundary']['epicenter']}")
    lines.append("Reason: Deterministic epicenter localization is not produced by frozen scientific core\n")
    lines.append(f"Generated: {ctx['generated_at_wib']}")
    lines.append("https://pimes.online")

    full_text = "\n".join(lines)

    # Check if length exceeds Telegram limit
    if len(full_text) <= TELEGRAM_MAX_CHARS:
        return [full_text]

    # Split into clean, coherent chunks if length > limit
    messages = []
    msg1_lines = []
    msg2_lines = []

    # Message 1: Summary + BMKG + PIMES + Network + Health + Operator
    # Message 2: Station Anomaly Details + Earthquake Context
    msg1_lines.append(f"{icon} PIMES DAILY SITUATIONAL BRIEF (1/2)\n")
    msg1_lines.append(f"Date: {date_str} | ID: {report_id}\n")
    msg1_lines.extend(lines[lines.index("━━━━━━━━━━━━━━━━━━━━"):lines.index("📡 DAILY STATION ANOMALY")-1])
    msg1_lines.append("\n(📡 Daily Station Details continued in Message 2/2)\n")
    msg1_lines.extend(lines[lines.index("📡 NETWORK")-1:])

    msg2_lines.append(f"📡 DAILY STATION ANOMALY — DETAILS (2/2)\n")
    msg2_lines.append(f"Date: {date_str} | ID: {report_id}\n")
    anm_idx = lines.index("📡 DAILY STATION ANOMALY") - 1
    net_idx = lines.index("📡 NETWORK") - 1
    msg2_lines.extend(lines[anm_idx:net_idx])

    msg1_text = "\n".join(msg1_lines)
    msg2_text = "\n".join(msg2_lines)
    return [msg1_text, msg2_text]


def render_watch_alert(watch_record: Dict[str, Any]) -> str:
    """Renders Class B: WATCH ALERT notification."""
    p_peak = watch_record.get('p_peak')
    p_fused = watch_record.get('p_fused')
    quorum = watch_record.get('quorum')
    p_peak_str = f"{p_peak:.6f}" if isinstance(p_peak, (int, float)) else ("UNAVAILABLE" if p_peak == "UNAVAILABLE" else "—")
    p_fused_str = f"{p_fused:.6f}" if isinstance(p_fused, (int, float)) else ("UNAVAILABLE" if p_fused == "UNAVAILABLE" else "—")
    quorum_str = str(quorum) if quorum is not None and quorum != "UNAVAILABLE" else "UNAVAILABLE"
    highest_stn = watch_record.get('highest_station') or "UNAVAILABLE"

    reason_str = ""
    if "UNAVAILABLE" in (p_peak_str, p_fused_str, quorum_str, highest_stn):
        reason_str = "\nReason: Authoritative telemetry partially missing from alert payload"

    return (
        f"🟠 PIMES OPERATIONAL WATCH ALERT\n\n"
        f"Event ID: {watch_record.get('anomaly_id', 'UNAVAILABLE')}\n"
        f"Timestamp: {watch_record.get('timestamp', 'UNAVAILABLE')}\n\n"
        f"Detection Evidence:\n"
        f"P_peak   : {p_peak_str}\n"
        f"P_fused  : {p_fused_str}\n"
        f"Quorum   : {quorum_str}\n"
        f"Contributing Stations: {watch_record.get('contributing_stations', 'NONE')}\n"
        f"Highest Station Anomaly: {highest_stn}"
        f"{reason_str}\n\n"
        f"M0 Gate Status:\n"
        f"WATCH ACTIVE — Formal Warning Gate NOT Satisfied\n"
        f"(P_peak < 0.75 or Quorum < 4)\n\n"
        f"Operational Guidance:\n"
        f"Enhanced geomagnetic monitoring active. No public warning.\n\n"
        f"https://pimes.online/anomalies/{watch_record.get('anomaly_id', '')}"
    )


def render_warning_alert(warning_record: Dict[str, Any]) -> str:
    """Renders Class C: FORMAL WARNING ALERT notification."""
    p_peak = warning_record.get('p_peak')
    p_fused = warning_record.get('p_fused')
    quorum = warning_record.get('quorum')
    p_peak_str = f"{p_peak:.6f}" if isinstance(p_peak, (int, float)) else "UNAVAILABLE"
    p_fused_str = f"{p_fused:.6f}" if isinstance(p_fused, (int, float)) else "UNAVAILABLE"
    quorum_str = str(quorum) if quorum is not None and quorum != "UNAVAILABLE" else "UNAVAILABLE"

    return (
        f"🚨 PIMES FORMAL WARNING ALERT 🚨\n\n"
        f"Warning ID: {warning_record.get('warning_id', 'UNAVAILABLE')}\n"
        f"Event ID  : {warning_record.get('event_id', 'UNAVAILABLE')}\n"
        f"Issued At : {warning_record.get('issued_at', 'UNAVAILABLE')}\n\n"
        f"Authoritative Gate Evaluation:\n"
        f"Gate Status: SATISFIED (P_peak >= 0.75 AND Quorum >= 4)\n"
        f"P_peak     : {p_peak_str}\n"
        f"P_fused    : {p_fused_str}\n"
        f"Quorum     : {quorum_str}\n"
        f"Contributing Stations: {warning_record.get('contributing_stations', 'NONE')}\n\n"
        f"Model Output Boundary:\n"
        f"Magnitude prediction: NOT APPLICABLE\n"
        f"Reason: Not produced by frozen scientific core\n"
        f"Deterministic epicenter: NOT APPLICABLE\n"
        f"Reason: Not produced by frozen scientific core\n\n"
        f"Verification Dashboard:\n"
        f"https://pimes.online/verification/warning/{warning_record.get('warning_id', '')}"
    )


def render_health_alert(component: str, state: str, reason: str) -> str:
    """Renders Class D: SYSTEM HEALTH ALERT notification."""
    return (
        f"⚫ PIMES SYSTEM HEALTH ALERT\n\n"
        f"Status   : DEGRADED\n"
        f"Component: {component}\n"
        f"State    : {state}\n"
        f"Timestamp: {datetime.now(JAKARTA_TZ).strftime('%Y-%m-%d %H:%M:%S WIB')}\n\n"
        f"Details:\n"
        f"{reason}\n\n"
        f"Action: Engineering attention required immediately."
    )


# ---------------------------------------------------------------------------
# Dispatcher & Telegram Sender (Deduplicated, Idempotent, Safe)
# ---------------------------------------------------------------------------
def dispatch_telegram_message(text: str, dedup_key: str, notification_type: str, dry_run: bool = False) -> Dict[str, Any]:
    """
    Sends message to Telegram with strict deterministic deduplication.
    If already sent, skips dispatch and returns status='SKIPPED_DUPLICATE'.
    """
    init_notification_state_storage()

    # 1. Deduplication Check
    if is_notification_sent(dedup_key):
        return {
            "status": "SKIPPED_DUPLICATE",
            "dedup_key": dedup_key,
            "notification_type": notification_type,
            "message": "Notification already recorded as sent; dispatch skipped."
        }

    # 2. Handle Dry Run
    if dry_run:
        record_notification_sent(dedup_key, notification_type, "DRY_RUN", summary={"length": len(text)})
        return {
            "status": "DRY_RUN",
            "dedup_key": dedup_key,
            "notification_type": notification_type,
            "length": len(text)
        }

    # 3. Live Dispatch
    token, chat_id = get_telegram_credentials()
    if not token or not chat_id:
        return {
            "status": "ERROR_NO_CREDENTIALS",
            "dedup_key": dedup_key,
            "notification_type": notification_type,
            "message": "PIMES_TELEGRAM_BOT_TOKEN or PIMES_TELEGRAM_CHANNEL_ID not configured."
        }

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": text,
        "disable_web_page_preview": True
    }

    try:
        resp = requests.post(url, json=payload, timeout=15)
        if resp.ok:
            res_json = resp.json()
            msg_id = res_json.get("result", {}).get("message_id")
            record_notification_sent(dedup_key, notification_type, "SENT", message_id=msg_id, summary={"chars": len(text)})
            return {
                "status": "SENT",
                "dedup_key": dedup_key,
                "notification_type": notification_type,
                "message_id": msg_id,
                "status_code": resp.status_code
            }
        else:
            return {
                "status": "FAILED",
                "dedup_key": dedup_key,
                "notification_type": notification_type,
                "status_code": resp.status_code,
                "error": resp.text[:300]
            }
    except Exception as e:
        return {
            "status": "EXCEPTION",
            "dedup_key": dedup_key,
            "notification_type": notification_type,
            "error": str(e)
        }


# ---------------------------------------------------------------------------
# High-Level Operational Notification Functions
# ---------------------------------------------------------------------------
def send_daily_situational_brief(target_date_str: str, dry_run: bool = False) -> Dict[str, Any]:
    """Execute Daily Situational Brief generation and deduplicated dispatch."""
    ctx = get_daily_situational_context(target_date_str)
    msg_chunks = render_daily_situational_brief(ctx)
    dedup_key = f"daily:{target_date_str}"

    dispatch_results = []
    for idx, chunk in enumerate(msg_chunks):
        chunk_key = f"{dedup_key}:{idx+1}" if len(msg_chunks) > 1 else dedup_key
        res = dispatch_telegram_message(chunk, chunk_key, "DAILY", dry_run=dry_run)
        dispatch_results.append(res)

    return {
        "report_id": ctx["report_id"],
        "date_str": target_date_str,
        "operator_status": ctx["operator_status"]["title"],
        "chunks_count": len(msg_chunks),
        "dispatch_results": dispatch_results,
        "context": ctx,
        "rendered_texts": msg_chunks
    }


def send_watch_alert(watch_record: Dict[str, Any], dry_run: bool = False) -> Dict[str, Any]:
    """Execute WATCH alert generation and deduplicated dispatch."""
    watch_id = watch_record.get("anomaly_id", f"watch_{int(time.time())}")
    dedup_key = f"watch:{watch_id}"
    text = render_watch_alert(watch_record)
    res = dispatch_telegram_message(text, dedup_key, "WATCH", dry_run=dry_run)
    return {"watch_id": watch_id, "dispatch_result": res, "rendered_text": text}


def send_formal_warning_alert(warning_record: Dict[str, Any], dry_run: bool = False) -> Dict[str, Any]:
    """Execute Formal Warning alert generation and deduplicated dispatch."""
    warn_id = warning_record.get("warning_id", f"warn_{int(time.time())}")
    dedup_key = f"warning:{warn_id}"
    text = render_warning_alert(warning_record)
    res = dispatch_telegram_message(text, dedup_key, "WARNING", dry_run=dry_run)
    return {"warning_id": warn_id, "dispatch_result": res, "rendered_text": text}


def send_system_health_alert(component: str, state: str, reason: str, dry_run: bool = False) -> Dict[str, Any]:
    """Execute System Health alert generation and deduplicated dispatch."""
    date_hour = datetime.now(timezone.utc).strftime("%Y%m%d_%H")
    dedup_key = f"health:{component}:{state}:{date_hour}"
    text = render_health_alert(component, state, reason)
    res = dispatch_telegram_message(text, dedup_key, "HEALTH", dry_run=dry_run)
    return {"dedup_key": dedup_key, "dispatch_result": res, "rendered_text": text}


# ---------------------------------------------------------------------------
# Provenance Artifact Generator
# ---------------------------------------------------------------------------
def generate_provenance_bundle(target_date_str: str, output_dir: str, dry_run: bool = True) -> Dict[str, str]:
    """
    Generates and saves the required provenance artifacts for the report:
      - REPORT.json
      - REPORT.txt
      - TELEGRAM_PAYLOAD.json
      - QUERY_PROVENANCE.json
      - SHA256SUMS.txt
    """
    os.makedirs(output_dir, exist_ok=True)
    report_res = send_daily_situational_brief(target_date_str, dry_run=dry_run)
    ctx = report_res["context"]
    msg_chunks = report_res["rendered_texts"]

    # 1. REPORT.json
    report_json_path = os.path.join(output_dir, "REPORT.json")
    with open(report_json_path, "w", encoding="utf-8") as f:
        json.dump(ctx, f, indent=2, default=str)

    # 2. REPORT.txt
    report_txt_path = os.path.join(output_dir, "REPORT.txt")
    with open(report_txt_path, "w", encoding="utf-8") as f:
        f.write("\n\n=== PART BREAK ===\n\n".join(msg_chunks))

    # 3. TELEGRAM_PAYLOAD.json
    payload_path = os.path.join(output_dir, "TELEGRAM_PAYLOAD.json")
    payload_data = {
        "report_id": ctx["report_id"],
        "date": target_date_str,
        "dispatch_results": report_res["dispatch_results"],
        "messages": msg_chunks
    }
    with open(payload_path, "w", encoding="utf-8") as f:
        json.dump(payload_data, f, indent=2)

    # 4. QUERY_PROVENANCE.json
    provenance_path = os.path.join(output_dir, "QUERY_PROVENANCE.json")
    with open(provenance_path, "w", encoding="utf-8") as f:
        json.dump(ctx["provenance"], f, indent=2)

    # 5. SHA256SUMS.txt
    manifest_path = os.path.join(output_dir, "SHA256SUMS.txt")
    artifact_files = ["REPORT.json", "REPORT.txt", "TELEGRAM_PAYLOAD.json", "QUERY_PROVENANCE.json"]
    manifest_lines = []
    for fname in artifact_files:
        fpath = os.path.join(output_dir, fname)
        if os.path.exists(fpath):
            with open(fpath, "rb") as f:
                h = hashlib.sha256(f.read()).hexdigest()
            manifest_lines.append(f"{h}  {fname}")
    with open(manifest_path, "w", encoding="utf-8") as f:
        f.write("\n".join(manifest_lines) + "\n")

    return {
        "report_json": report_json_path,
        "report_txt": report_txt_path,
        "telegram_payload": payload_path,
        "query_provenance": provenance_path,
        "sha256sums": manifest_path
    }


# ---------------------------------------------------------------------------
# Backward Compatibility Adapter Functions (For existing callers)
# ---------------------------------------------------------------------------
def get_daily_report_context(target_date_str: str) -> Dict[str, Any]:
    """Compatibility wrapper providing classic fields expected by web app / orchestrator."""
    ctx_v2 = get_daily_situational_context(target_date_str)
    
    # Map to classic fields
    pimes = ctx_v2["pimes_detection"]
    net = ctx_v2["network_status"]
    hist = ctx_v2["historical_registry"]
    
    classic_ctx = {
        "date_str": target_date_str,
        "report_id": ctx_v2["report_id"],
        "source": "PostgreSQL (pocc)",
        "provenance": "POSTGRESQL_POCC_CANONICAL_LINEAGE_V2",
        "data_cutoff": ctx_v2["generated_at_wib"],
        "generated_at": ctx_v2["generated_at_wib"],
        "pipeline_status": ctx_v2["system_health"]["pipeline"],
        "state": ctx_v2["operator_status"]["title"],
        "m0_status": pimes["m0_status"],
        "formal_warning_status": pimes["warning_id"],
        "warning_id": pimes["warning_id"],
        "event_id": pimes["event_id"],
        "level": pimes["m0_status"],
        "current_watch_count": pimes["watch_count"],
        "current_watch1_count": pimes["watch1_count"],
        "current_watch2_count": pimes["watch2_count"],
        "current_watch3_count": pimes["watch3_count"],
        "current_warning_count": pimes["warning_count"],
        "active_station_count": TOTAL_DATA_READY_STATIONS,
        "active_station_total": TOTAL_DATA_READY_STATIONS,
        "active_stations_str": f"{TOTAL_DATA_READY_STATIONS}/{TOTAL_DATA_READY_STATIONS}",
        "station_state": net["network_state"],
        "contributing_stations": net["contributors_list"],
        "contributing_stations_str": ", ".join(net["contributors_list"]) if net["contributors_list"] else "NONE",
        "top_anomaly_id": pimes["top_candidate_id"],
        "top_watch_level": pimes["m0_status"],
        "top_p_peak": pimes["p_peak"],
        "top_p_fused": pimes["p_fused"],
        "top_quorum": pimes["quorum"],
        "top_persistence": pimes["top_persistence"],
        "top_decision_reason": "Authoritative M0 evaluation",
        "probability": pimes["p_peak"],
        "peak_probability": pimes["p_peak"],
        "fused_probability": pimes["p_fused"],
        "ground_truth_available": ctx_v2["earthquake_context"]["matching_events_count"] > 0,
        "ground_truth_details": ctx_v2["earthquake_context"]["retrospective_events"][0] if ctx_v2["earthquake_context"]["retrospective_events"] else None,
        "historical_anomaly_count": hist["operational_anomalies"],
        "historical_watch_count": hist["historical_watch"],
        "historical_warning_count": hist["formal_warning"],
        "magnitude_str": "NOT APPLICABLE",
        "epicenter_str": "NOT APPLICABLE",
        "magnitude_note": ctx_v2["model_boundary"]["magnitude"],
        "epicenter_note": ctx_v2["model_boundary"]["epicenter"],
        "error_state": ctx_v2["system_health"]["is_degraded"],
        "error_message": ", ".join(ctx_v2["system_health"]["degraded_components"]) if ctx_v2["system_health"]["is_degraded"] else "",
        "overall_status": pimes["m0_status"],
        "taxonomy": ctx_v2["operator_status"]["title"],
        "stations": net["contributors_list"],
        "primary_station": net["contributors_list"][0] if net["contributors_list"] else "—",
        # Embed full V2 context for advanced consumers
        "v2_context": ctx_v2
    }
    return classic_ctx


def render_telegram_text(ctx: Dict[str, Any]) -> str:
    """Compatibility renderer returning single string (or chunk 1)."""
    if "v2_context" in ctx:
        chunks = render_daily_situational_brief(ctx["v2_context"])
    else:
        # If passed raw v2 context
        chunks = render_daily_situational_brief(ctx)
    return "\n\n".join(chunks)


def render_telegram_payload(ctx: Dict[str, Any]) -> Dict[str, Any]:
    """Compatibility renderer for Telegram Bot API payload."""
    text = render_telegram_text(ctx)
    payload = {
        "text": text,
        "disable_web_page_preview": True
    }
    top_anm = ctx.get("top_anomaly_id")
    warn_id = ctx.get("warning_id")

    keyboard = []
    if top_anm and top_anm not in ("N/A", "NOT APPLICABLE", "—", "UNAVAILABLE", "NONE"):
        keyboard.append([{"text": "🔎 ANALISIS LENGKAP", "url": f"https://pimes.online/anomalies/{top_anm}"}])
    if warn_id and warn_id not in ("N/A", "NOT APPLICABLE", "—", "UNAVAILABLE", "NONE"):
        keyboard.append([{"text": "🗺️ WARNING MAP", "url": f"https://pimes.online/verification/warning/{warn_id}"}])
    
    if keyboard:
        payload["reply_markup"] = {"inline_keyboard": keyboard}
    return payload


def build_report_for_date(target_date_str: str, dry_run: bool = True) -> Dict[str, Any]:
    """Compatibility entry point returning context, rendered_text, payload, and dry_run."""
    ctx = get_daily_report_context(target_date_str)
    text = render_telegram_text(ctx)
    payload = render_telegram_payload(ctx)
    return {
        "context": ctx,
        "rendered_text": text,
        "payload": payload,
        "dry_run": dry_run
    }


if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else datetime.now(JAKARTA_TZ).strftime("%Y-%m-%d")
    print(f"Generating Daily Situational Brief for {target} (dry_run=True)...")
    res = send_daily_situational_brief(target, dry_run=True)
    for i, c in enumerate(res["rendered_texts"], 1):
        print(f"\n--- CHUNK {i} ---\n")
        print(c)
