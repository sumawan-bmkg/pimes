"""
PIMES TELEGRAM TRANSACTIONAL OUTBOX WORKER & DISPATCH ENGINE
Authority: Badan Meteorologi, Klimatologi, dan Geofisika (BMKG)
Database: PostgreSQL pocc (Schema: public)
Table: public.pimes_telegram_notification_state
Features:
- Transactional At-Least-Once Delivery
- Concurrent Queue Processing with SELECT ... FOR UPDATE SKIP LOCKED
- Exponential Backoff Retry (Max 5 attempts)
- Structured Formatting for Warnings, Watch Anomalies, Daily Summaries
- Attachment (PDF) Support via sendDocument
- Safe Dry-Run Mode and Missing Credential Graceful Degradation
"""

import os
import sys
import time
import json
import logging
import argparse
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Dict, Any, Optional, Tuple, List
import psycopg2
from psycopg2.extras import RealDictCursor
import requests
import re
DATA_READY_13_LIST = ['ALR', 'AMB', 'CLP', 'GTO', 'LPS', 'LUT', 'LWK', 'MLB', 'PLU', 'SKB', 'TNT', 'TRT', 'YOG']

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
logger = logging.getLogger("telegram_outbox_worker")

def load_dotenv():
    """Load environment variables from .env if present and set default PG parameters."""
    try:
        from dotenv import load_dotenv as _load_dotenv
        for p in [Path("/opt/pimes/.env"), Path(__file__).resolve().parent / ".env", Path.cwd() / ".env"]:
            if p.exists():
                _load_dotenv(p)
    except ImportError:
        pass

    env_paths = [
        Path("/opt/pimes/.env"),
        Path(__file__).resolve().parent / ".env",
        Path.cwd() / ".env"
    ]
    for env_path in env_paths:
        if env_path.exists():
            try:
                with open(env_path, "r", encoding="utf-8") as f:
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith("#") and "=" in line:
                            k, v = line.split("=", 1)
                            k = k.strip()
                            v = v.strip().strip('"').strip("'")
                            if k not in os.environ:
                                os.environ[k] = v
            except Exception:
                pass

    os.environ.setdefault("PGUSER", "bmkg")
    os.environ.setdefault("PGDATABASE", "pocc")

# Alias for backward compatibility
load_environment = load_dotenv
load_dotenv()

def get_db_connection():
    """Establish connection to PostgreSQL pocc."""
    load_dotenv()
    db_url = os.environ.get("DATABASE_URL")
    if db_url:
        return psycopg2.connect(db_url)

    conn_kwargs = {
        "user": os.environ.get("PGUSER", "bmkg"),
        "dbname": os.environ.get("PGDATABASE", "pocc")
    }
    pghost = os.environ.get("PGHOST")
    if pghost:
        conn_kwargs["host"] = pghost
    pgport = os.environ.get("PGPORT")
    if pgport:
        conn_kwargs["port"] = int(pgport)
    pgpass = os.environ.get("PGPASSWORD")
    if pgpass:
        conn_kwargs["password"] = pgpass

    return psycopg2.connect(**conn_kwargs)

def get_telegram_credentials() -> Tuple[str, str, bool]:
    """Retrieve Telegram credentials and dry-run flag."""
    load_environment()
    token = os.environ.get("PIMES_TELEGRAM_BOT_TOKEN") or os.environ.get("TELEGRAM_BOT_TOKEN", "")
    chat_id = os.environ.get("PIMES_TELEGRAM_DAILY_CHANNEL_ID") or os.environ.get("TELEGRAM_CHAT_ID", "")
    dry_run = os.environ.get("TELEGRAM_DRY_RUN", "false").lower() == "true" or os.environ.get("PIMES_DRY_RUN", "false").lower() == "true"
    return token, chat_id, dry_run

def escape_markdown(text: Any) -> str:
    """Escape Markdown special characters for Telegram."""
    if text is None:
        return "N/A"
    s = str(text)
    for ch in ['_', '*', '[', ']', '(', ')', '~', '`', '>', '#', '+', '-', '=', '|', '{', '}', '.', '!']:
        s = s.replace(ch, '\\' + ch)
    return s

def enqueue_telegram_alert(
    dedup_key: str,
    notification_type: str,
    payload_text: str,
    attachment_path: Optional[str] = None,
    payload_summary: Optional[Dict[str, Any]] = None
) -> bool:
    """
    Atomically enqueue an alert into public.pimes_telegram_notification_state.
    Uses ON CONFLICT (dedup_key) DO NOTHING for deduplication.
    """
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        summary_json = json.dumps(payload_summary or {})
        cur.execute("""
            INSERT INTO public.pimes_telegram_notification_state (
                dedup_key, notification_type, status, payload_text,
                attachment_path, payload_summary, retry_count, updated_at
            ) VALUES (%s, %s, 'QUEUED', %s, %s, %s, 0, NOW())
            ON CONFLICT (dedup_key) DO NOTHING;
        """, (dedup_key, notification_type, payload_text, attachment_path, summary_json))
        inserted = cur.rowcount > 0
        conn.commit()
        cur.close()
        conn.close()
        if inserted:
            logger.info(f"Enqueued notification '{dedup_key}' (Type: {notification_type})")
        else:
            logger.info(f"Notification '{dedup_key}' already exists in ledger, skipped enqueue.")
        return inserted
    except Exception as e:
        logger.error(f"Failed to enqueue notification '{dedup_key}': {e}")
        return False

def format_warning_alert(row: Dict[str, Any]) -> str:
    """Format formal warning message from v_telegram_warning_dispatch row."""
    w_id = row.get("warning_id") or "N/A"
    event_id = row.get("event_id") or "N/A"
    level = row.get("level") or "WARNING"
    prob = row.get("probability")
    fused_prob = row.get("fused_probability")
    stations = row.get("stations") or []
    if isinstance(stations, list):
        stn_str = ", ".join(stations)
    else:
        stn_str = str(stations).strip("{}")
    
    issued_at = row.get("issued_at_wib") or row.get("issued_at") or "N/A"

    prob_str = f"{prob:.1%}" if isinstance(prob, (int, float)) else "N/A"
    fused_str = f"{fused_prob:.1%}" if isinstance(fused_prob, (int, float)) else prob_str

    msg = (
        f"🚨 *PIMES FORMAL WARNING DISPATCH* 🚨\n\n"
        f"• *Warning ID*: `{escape_markdown(w_id)}`\n"
        f"• *Event ID*: `{escape_markdown(event_id)}`\n"
        f"• *Severity Level*: *{escape_markdown(level)}*\n"
        f"• *Peak Probability*: `{prob_str}` (Fused: `{fused_str}`)\n"
        f"• *Contributing Stations*: `{escape_markdown(stn_str)}`\n"
        f"• *Timestamp (WIB)*: `{escape_markdown(issued_at)}`\n\n"
        f"⚠️ *Decision Protocol*: Evaluated against M0 Seismicity Quorum.\n"
        f"🏛 *Authority*: BMKG Pusat — Geofisika Potensial & Seismologi Teknik"
    )
    return msg

def _escape_mdv2_prose(text: str) -> str:
    """Escape karakter khusus Telegram MarkdownV2 di luar inline code (`...`) dan bold (*...*)."""
    parts = re.split(r"(`[^`]*`)", text)
    out = []
    for i, part in enumerate(parts):
        if i % 2 == 1:
            out.append(part)
        else:
            part = re.sub(r"(?<!\\)([()\[\]~>#+=|{}.!-])", r"\\\1", part)
            out.append(part)
    return "".join(out)


def format_watch_alert(row: Dict[str, Any]) -> str:
    """Format regional WATCH advisory from v_telegram_watch_dispatch row."""
    anomaly_id = row.get("anomaly_id") or row.get("dedup_key") or "N/A"
    watch_level = row.get("watch_level") or "WATCH"
    p_peak = row.get("p_peak") or row.get("probability")
    p_fused = row.get("p_fused") or row.get("fused_probability")
    p_peak_str = f"{p_peak:.1%}" if isinstance(p_peak, (int, float)) else "N/A"
    p_fused_str = f"{p_fused:.1%}" if isinstance(p_fused, (int, float)) else p_peak_str
    quorum = row.get("quorum", 0)
    stations = row.get("contributing_station_codes") or row.get("stations") or []
    stn_str = ", ".join(stations) if isinstance(stations, list) else str(stations).strip("{}")
    m0_status = row.get("m0_status") or "PENDING"
    time_wib = str(row.get("event_time_wib") or row.get("created_at_wib") or "N/A")
    raw_msg = "\n".join([
        "⚠️ *PIMES REGIONAL WATCH ADVISORY* ⚠️",
        f"• *Anomaly ID*: `{escape_markdown(str(anomaly_id))}`",
        f"• *Watch Tier*: *{escape_markdown(str(watch_level))}*",
        f"• *Peak P\\_cal*: `{p_peak_str}` | *Fused*: `{p_fused_str}`",
        f"• *Station Quorum*: `{quorum} stations` ({escape_markdown(stn_str)})",
        f"• *M0 Verification*: `{escape_markdown(str(m0_status))}`",
        f"• *Detection Time (WIB)*: `{escape_markdown(time_wib)}`",
        "",
        "ℹ️ *Status*: Pre-Warning Regional Surveillance (Threshold >= 55%)."
    ])
    return _escape_mdv2_prose(raw_msg)


def format_warning_alert(row: Dict[str, Any]) -> str:
    """Format formal warning message from v_telegram_warning_dispatch row."""
    w_id = row.get("warning_id") or "N/A"
    event_id = row.get("event_id") or "N/A"
    level = row.get("level") or "WARNING"
    prob = row.get("probability")
    fused_prob = row.get("fused_probability")
    stations = row.get("stations") or []
    stn_str = ", ".join(stations) if isinstance(stations, list) else str(stations).strip("{}")
    issued_at = str(row.get("issued_at_wib") or row.get("issued_at") or "N/A")
    prob_str = f"{prob:.1%}" if isinstance(prob, (int, float)) else "N/A"
    fused_str = f"{fused_prob:.1%}" if isinstance(fused_prob, (int, float)) else prob_str
    raw_msg = "\n".join([
        "🚨 *PIMES FORMAL WARNING DISPATCH* 🚨",
        f"• *Warning ID*: `{escape_markdown(str(w_id))}`",
        f"• *Event ID*: `{escape_markdown(str(event_id))}`",
        f"• *Severity Level*: *{escape_markdown(str(level))}*",
        f"• *Peak Probability*: `{prob_str}` (Fused: `{fused_str}`)",
        f"• *Contributing Stations*: `{escape_markdown(stn_str)}`",
        f"• *Timestamp (WIB)*: `{escape_markdown(issued_at)}`",
        "",
        "⚠️ *Decision Protocol*: Evaluated against M0 Seismicity Quorum.",
        "🏛 *Authority*: BMKG Pusat — Geofisika Potensial & Seismologi Teknik"
    ])
    return _escape_mdv2_prose(raw_msg)



def _format_station_compact_lines(stations_list: list) -> list:
    """Kelompokkan stasiun aktif/terpantau (E0-E3) dan ringkas stasiun UNAV agar mudah dibaca."""
    if not stations_list:
        return ["• _Tidak ada baris detail stasiun pada laporan ini._"]

    active_rows = []
    unav_codes = []
    for st in stations_list:
        code = str(st.get("station_code") or st.get("station") or st.get("stn") or "UNK").upper()
        lvl = str(st.get("level") or st.get("state") or "UNAV").upper()
        if lvl in ("UNAV", "UNAVAILABLE", "OFFLINE", "NONE", ""):
            unav_codes.append(code)
        else:
            st_laf = st.get("st_laf")
            rob_z = st.get("rob_z")
            pct = st.get("pct")
            pers = st.get("pers")
            trnd = st.get("trnd")
            dq = st.get("dq") or "PASS"
            st_laf_s = f"{float(st_laf):.3f}" if isinstance(st_laf, (int, float)) else (str(st_laf) if st_laf is not None else "N/A")
            rob_s = f"{float(rob_z):+.1f}" if isinstance(rob_z, (int, float)) else (str(rob_z) if rob_z is not None else "N/A")
            pct_s = f"{float(pct):.1f}%" if isinstance(pct, (int, float)) else (str(pct) if pct is not None else "N/A")
            pers_s = str(pers) if pers is not None else "0c"
            trnd_s = str(trnd) if trnd is not None else "INSU"
            active_rows.append(
                f"• `{escape_markdown(code)}` \\[{escape_markdown(lvl)}\\]: "
                f"LAF=`{escape_markdown(st_laf_s)}` Z=`{escape_markdown(rob_s)}` "
                f"PCT=`{escape_markdown(pct_s)}` PERS=`{escape_markdown(pers_s)}` "
                f"TRND=`{escape_markdown(trnd_s)}` DQ=`{escape_markdown(str(dq))}`"
            )

    lines = []
    if active_rows:
        lines.append("*Stasiun Aktif / Terpantau \\(E0\\-E3\\)*:")
        lines.extend(active_rows)
    if unav_codes:
        joined_unav = ", ".join(unav_codes)
        lines.append(
            f"*Unavailable \\(UNAV, {len(unav_codes)}\\)*: `{escape_markdown(joined_unav)}`"
        )
    return lines


def format_daily_summary(summary_data: Dict[str, Any]) -> str:
    """Format daily CGE situational brief dengan pemisahan status pipeline, waktu, dan ringkasan stasiun."""
    report_date = str(summary_data.get("report_date") or summary_data.get("network_date") or "N/A")
    overall_status = str(summary_data.get("overall_status") or "UNKNOWN")
    m0_state = str(summary_data.get("m0_state") or summary_data.get("decision_authority") or "BACKGROUND")
    m0_warnings = summary_data.get("formal_warnings", summary_data.get("warning_count", 0))

    # 1. Pisahkan status integritas pipeline / pelaporan dari status observasi CGE
    raw_health = str(summary_data.get("system_health") or "OPERATIONAL_NOMINAL")
    if "REPORTING_ERROR" in overall_status.upper() or "ERROR" in raw_health.upper():
        pipeline_health = f"DEGRADED / {overall_status}"
    elif "DEGRADED" in raw_health.upper():
        pipeline_health = f"DEGRADED \\({raw_health}\\)"
    else:
        pipeline_health = f"NOMINAL \\({raw_health}\\)"

    # 4. Stempel waktu pembuatan & mode dispatch (LIVE vs DRY_RUN)
    _, _, is_dry_run = get_telegram_credentials()
    dispatch_mode = "DRY\\_RUN" if is_dry_run else "LIVE"
    generated_at = str(
        summary_data.get("generated_at")
        or datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    )

    counts = summary_data.get("counts") or {}
    e3_cnt = counts.get("E3", summary_data.get("e3_count", 0))
    e2_cnt = counts.get("E2", summary_data.get("e2_count", 0))
    e1_cnt = counts.get("E1", summary_data.get("e1_count", 0))
    e0_cnt = counts.get("E0", summary_data.get("e0_count", 0))
    unav_cnt = counts.get("UNAV", summary_data.get("unav_count", 0))

    stations_list = summary_data.get("stations") or summary_data.get("station_rows") or []
    station_lines = _format_station_compact_lines(stations_list)

    # 5. Perjelas jendela waktu UTC katalog BMKG
    bmkg = summary_data.get("bmkg_reference") or {}
    bmkg_total = bmkg.get("total_events", summary_data.get("bmkg_total_events", 0))
    max_mag = bmkg.get("max_magnitude", summary_data.get("bmkg_max_magnitude"))
    mag_str = f"M{float(max_mag):.1f}" if isinstance(max_mag, (int, float)) else "NONE"
    bmkg_window = f"{escape_markdown(report_date)} 00:00\\-23:59 UTC"

    lines = [
        "📡 *PIMES V9\\.5\\-R — DAILY CGE OBSERVATIONAL BRIEF*",
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━",
        f"• *Network Date*: `{escape_markdown(report_date)}` \\(UTC\\)",
        f"• *Generated*: `{escape_markdown(generated_at)}` | *Mode*: `{dispatch_mode}`",
        f"• *CGE Network Status*: *{escape_markdown(overall_status)}*",
        f"• *M0 Decision Authority*: *{escape_markdown(m0_state)}* \\(Formal Warnings: `{escape_markdown(str(m0_warnings))}`\\)",
        f"• *Pipeline / Reporting Health*: *{pipeline_health}*",
        "",
        "*Evidence Distribution*:",
        f"• E3 \\(Production Anomaly\\): `{escape_markdown(str(e3_cnt))}`",
        f"• E2 \\(Elevated Signal\\): `{escape_markdown(str(e2_cnt))}`",
        f"• E1 \\(Weak Signal\\): `{escape_markdown(str(e1_cnt))}`",
        f"• E0 \\(Background Nominal\\): `{escape_markdown(str(e0_cnt))}`",
        f"• UNAVAILABLE: `{escape_markdown(str(unav_cnt))}` \\(Uncommissioned / Offline\\)",
        "",
        "*Station Observational Summary*:",
    ]
    lines.extend(station_lines)
    lines.extend([
        "",
        "*3. Legenda Singkat Metrik*:",
        "_LAF = ST\\-LAF index; Z = ROB\\-Z; PCT = persentil; PERS = siklus beruntun; TRND = tren \\(INSU = data belum cukup\\); DQ = data quality\\._",
        "",
        f"*Downstream Reference \\(BMKG Ground Truth, {bmkg_window}\\)*:",
        f"• Recorded Events: `{escape_markdown(str(bmkg_total))}` \\(Max Mag: `{escape_markdown(mag_str)}`\\)",
        "• _BMKG catalog is downstream validation only; not an input to CGE inference\\._",
        "",
        "*Scientific Boundaries & Governance*:",
        "• Magnitude / Epicenter: *NOT APPLICABLE* \\(Frozen CGE Core Boundary\\)",
        "• Decision Authority: *M0 REMAINS SOLE PRODUCTION DECISION AUTHORITY*",
        "• _Historical watch/anomaly counters are observational evidence, not earthquake predictions\\._",
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━",
    ])
    return "\n".join(lines)

def send_telegram_direct(
    token: str,
    chat_id: str,
    text: str,
    attachment_path: Optional[str] = None
) -> Tuple[bool, Optional[int], Optional[str]]:
    """Dispatch text and optional attachment to Telegram Bot API."""
    base_url = f"https://api.telegram.org/bot{token}"
    
    # 1. Send text message
    text_url = f"{base_url}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "MarkdownV2",
        "disable_web_page_preview": True
    }
    try:
        resp = requests.post(text_url, json=payload, timeout=15)
        if not resp.ok:
            return False, None, f"HTTP {resp.status_code}: {resp.text[:250]}"
        data = resp.json()
        message_id = data.get("result", {}).get("message_id")
    except Exception as e:
        return False, None, f"Network exception: {str(e)}"

    # 2. Send attachment if provided and file exists
    if attachment_path and os.path.exists(attachment_path):
        doc_url = f"{base_url}/sendDocument"
        try:
            with open(attachment_path, "rb") as f:
                files = {"document": f}
                doc_data = {"chat_id": chat_id, "caption": "Attached: PIMES Daily Verification Evidence"}
                doc_resp = requests.post(doc_url, data=doc_data, files=files, timeout=30)
                if not doc_resp.ok:
                    logger.warning(f"Attachment delivery failed ({doc_resp.status_code}): {doc_resp.text[:200]}")
        except Exception as e:
            logger.warning(f"Exception during attachment upload: {e}")

    return True, message_id, None

def process_outbox_queue(batch_size: int = 10, dry_run_override: Optional[bool] = None) -> int:
    """
    Fetch QUEUED items using SELECT ... FOR UPDATE SKIP LOCKED and dispatch them.
    Implements exponential backoff retry.
    """
    token, chat_id, dry_run = get_telegram_credentials()
    if dry_run_override is not None:
        dry_run = dry_run_override

    if not token or not chat_id:
        logger.warning("TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID missing. Operating in safe DRY-RUN mode.")
        dry_run = True

    try:
        conn = get_db_connection()
        conn.autocommit = False
        cur = conn.cursor(cursor_factory=RealDictCursor)

        # Select items ready for dispatch: status 'QUEUED' or ('RETRY' with exponential backoff)
        cur.execute("""
            SELECT dedup_key, notification_type, payload_text, attachment_path, retry_count, updated_at
            FROM public.pimes_telegram_notification_state
            WHERE status = 'QUEUED' 
               OR (status = 'RETRY' AND retry_count < 5 AND updated_at < NOW() - (INTERVAL '1 second' * POWER(2, retry_count) * 10))
            ORDER BY created_at ASC
            LIMIT %s
            FOR UPDATE SKIP LOCKED;
        """, (batch_size,))

        rows = cur.fetchall()
        if not rows:
            cur.close()
            conn.close()
            return 0

        processed = 0
        for item in rows:
            dedup_key = item["dedup_key"]
            payload_text = item["payload_text"]
            attachment_path = item["attachment_path"]
            retries = item["retry_count"]

            logger.info(f"Processing outbox item '{dedup_key}' (Attempt {retries + 1})...")

            if dry_run:
                logger.info(f"[DRY-RUN] Dispatched '{dedup_key}'. Payload length: {len(payload_text)} chars.")
                cur.execute("""
                    UPDATE public.pimes_telegram_notification_state
                    SET status = 'DELIVERED',
                        sent_at = NOW(),
                        updated_at = NOW(),
                        telegram_message_id = 999999
                    WHERE dedup_key = %s;
                """, (dedup_key,))
                processed += 1
                continue

            success, msg_id, err_msg = send_telegram_direct(token, chat_id, payload_text, attachment_path)

            if success:
                logger.info(f"Delivered '{dedup_key}' (Telegram Msg ID: {msg_id})")
                cur.execute("""
                    UPDATE public.pimes_telegram_notification_state
                    SET status = 'DELIVERED',
                        sent_at = NOW(),
                        updated_at = NOW(),
                        telegram_message_id = %s,
                        last_error = NULL
                    WHERE dedup_key = %s;
                """, (msg_id, dedup_key))
                processed += 1
            else:
                new_retry = retries + 1
                new_status = 'RETRY' if new_retry < 5 else 'FAILED'
                logger.error(f"Delivery failed for '{dedup_key}': {err_msg} (Status: {new_status}, Retries: {new_retry})")
                cur.execute("""
                    UPDATE public.pimes_telegram_notification_state
                    SET status = %s,
                        retry_count = %s,
                        last_error = %s,
                        updated_at = NOW()
                    WHERE dedup_key = %s;
                """, (new_status, new_retry, err_msg, dedup_key))

        conn.commit()
        cur.close()
        conn.close()
        return processed

    except Exception as e:
        logger.error(f"Error during outbox queue processing: {e}")
        return 0

def enqueue_pending_warnings() -> int:
    """Scan v_telegram_warning_dispatch for pending warnings (within last 24h) and enqueue them."""
    try:
        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute("""
            SELECT * FROM public.v_telegram_warning_dispatch
            WHERE dispatch_status = 'PENDING'
              AND issued_at_wib >= (NOW() AT TIME ZONE 'Asia/Jakarta') - INTERVAL '24 hours';
        """)
        rows = cur.fetchall()
        enqueued = 0
        for r in rows:
            dedup_key = r["dedup_key"]
            text = format_warning_alert(r)
            if enqueue_telegram_alert(dedup_key, "WARNING", text, payload_summary={"event_id": r.get("event_id")}):
                enqueued += 1
        cur.close()
        conn.close()
        return enqueued
    except Exception as e:
        logger.error(f"Error scanning pending warnings: {e}")
        return 0

def enqueue_daily_summary(target_date_str: Optional[str] = None) -> bool:
    """Fetch daily situational brief from v_telegram_daily_summary and enqueue."""
    try:
        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        if target_date_str:
            cur.execute("""
                SELECT * FROM public.v_telegram_daily_summary
                WHERE report_date = %s;
            """, (target_date_str,))
        else:
            cur.execute("SELECT * FROM public.v_telegram_daily_summary LIMIT 1;")
        row = cur.fetchone()
        cur.close()
        conn.close()

        if not row:
            logger.warning(f"No daily summary found in v_telegram_daily_summary for date {target_date_str}.")
            return False

        r_date = str(row["report_date"])
        dedup_key = f"DAILY_{r_date}"
        text = format_daily_summary(row)
        pdf_path = f"/opt/pimes/verification/PIMES_DAILY_VERIFICATION_{r_date}.pdf"
        attachment = pdf_path if os.path.exists(pdf_path) else None

        return enqueue_telegram_alert(
            dedup_key=dedup_key,
            notification_type="DAILY",
            payload_text=text,
            attachment_path=attachment,
            payload_summary={"report_date": r_date}
        )
    except Exception as e:
        logger.error(f"Error enqueuing daily summary: {e}")
        return False

def main():
    parser = argparse.ArgumentParser(description="PIMES Telegram Transactional Outbox Worker")
    parser.add_argument("--daemon", action="store_true", help="Run continuously in background polling mode")
    parser.add_argument("--interval", type=int, default=10, help="Poll interval in seconds (default: 10)")
    parser.add_argument("--once", action="store_true", help="Process queue once and exit")
    parser.add_argument("--dry-run", action="store_true", help="Force dry run mode (no actual Telegram API requests)")
    parser.add_argument("--enqueue-daily", type=str, nargs="?", const="", help="Enqueue daily situational brief (optional: YYYY-MM-DD)")
    parser.add_argument("--enqueue-warnings", action="store_true", help="Scan and enqueue any un-dispatched formal warnings")

    args = parser.parse_args()

    if args.enqueue_warnings:
        cnt = enqueue_pending_warnings()
        logger.info(f"Enqueued {cnt} pending warning(s).")

    if args.enqueue_daily is not None:
        target = args.enqueue_daily if args.enqueue_daily else None
        res = enqueue_daily_summary(target)
        logger.info(f"Enqueue daily summary result: {res}")

    if args.once:
        processed = process_outbox_queue(batch_size=20, dry_run_override=args.dry_run)
        logger.info(f"Processed {processed} message(s).")
        return

    if args.daemon:
        logger.info(f"Starting PIMES Telegram Outbox Daemon (Poll interval: {args.interval}s)...")
        last_daily_date = None
        while True:
            try:
                # 1. Check pending warnings within last 24h
                enqueue_pending_warnings()

                # 2. Automated Daily Summary Check (06:00+ WIB trigger)
                now_wib = datetime.now(timezone(timedelta(hours=7)))
                target_date = (now_wib - timedelta(days=1)).strftime("%Y-%m-%d")
                if now_wib.hour >= 6 and last_daily_date != target_date:
                    logger.info(f"06:00+ WIB check: Enqueuing daily summary for {target_date}...")
                    enq_res = enqueue_daily_summary(target_date)
                    if enq_res:
                        logger.info(f"Successfully enqueued daily summary for {target_date}")
                    last_daily_date = target_date

                # 3. Process outbox queue
                enqueue_pending_warnings()
                process_outbox_queue(batch_size=10, dry_run_override=args.dry_run)
            except Exception as e:
                logger.error(f"Daemon cycle exception: {e}")
            time.sleep(args.interval)

    if not args.enqueue_warnings and args.enqueue_daily is None and not args.once and not args.daemon:
        parser.print_help()

if __name__ == "__main__":
    main()
