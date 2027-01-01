"""
Resend ALL recorded warnings from PostgreSQL pocc to Telegram channel.
100% PostgreSQL Single Source of Truth (SSOT).
Compliant with Zero Hardcoded Credentials (Gate DEPLOY-F16).
"""
import os
import sys
import json
import time
from pathlib import Path
from typing import Dict, Any, Optional
import psycopg2
from psycopg2.extras import RealDictCursor
import requests

def load_credentials():
    """Load Telegram and Database credentials strictly from environment or .env."""
    env_paths = [
        Path("/opt/pimes/.env"),
        Path(__file__).resolve().parent / ".env",
        Path.cwd() / ".env"
    ]
    for env_path in env_paths:
        if env_path.exists():
            with open(env_path, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith("#") and "=" in line:
                        k, v = line.split("=", 1)
                        k = k.strip()
                        v = v.strip().strip('"').strip("'")
                        if k not in os.environ:
                            os.environ[k] = v

    bot_token = os.environ.get("PIMES_TELEGRAM_BOT_TOKEN") or os.environ.get("TELEGRAM_BOT_TOKEN")
    chat_id = os.environ.get("PIMES_TELEGRAM_DAILY_CHANNEL_ID") or os.environ.get("TELEGRAM_CHAT_ID")
    return bot_token, chat_id

def get_pg_connection():
    """Establish connection to PostgreSQL pocc."""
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

def escape_markdown(text: Any) -> str:
    """Escape Telegram Markdown reserved characters."""
    if text is None:
        return "N/A"
    s = str(text)
    for ch in ['_', '*', '[', ']', '(', ')', '~', '`', '>', '#', '+', '-', '=', '|', '{', '}', '.', '!']:
        s = s.replace(ch, f'\\{ch}')
    return s

def build_warning_message(warn: Dict[str, Any]) -> str:
    """Format formal warning message from PostgreSQL warnings/v_telegram_warning_dispatch."""
    w_id = warn.get("warning_id", "N/A")
    event_id = warn.get("event_id", "N/A")
    level = warn.get("level", "WARNING")
    prob = warn.get("probability", 0.0)
    stations = warn.get("stations", [])
    if isinstance(stations, list):
        stn_str = ", ".join(stations)
    else:
        stn_str = str(stations).strip("{}")
    
    issued_at = warn.get("issued_at_wib") or warn.get("issued_at", "N/A")

    msg = (
        f"🚨 *PIMES FORMAL WARNING DISPATCH* 🚨\n"
        f"*Warning ID*: {escape_markdown(w_id)}\n"
        f"*Event ID*: {escape_markdown(event_id)}\n"
        f"*Level*: {escape_markdown(level)}\n"
        f"*Probability*: {escape_markdown(f'{prob:.1%}')}\n"
        f"*Stations*: {escape_markdown(stn_str)}\n"
        f"*Issued At (WIB)*: {escape_markdown(issued_at)}\n"
        f"\n📝 *Authority*: BMKG — Precursor Ionospheric & Magnetic Early Warning System"
    )
    return msg

def main():
    bot_token, chat_id = load_credentials()
    dry_run = os.environ.get("TELEGRAM_DRY_RUN", "false").lower() == "true" or "--dry-run" in sys.argv

    if not bot_token or not chat_id:
        print("[WARN] TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID not configured.")
        print("[INFO] Running in SAFE DRY-RUN mode.")
        dry_run = True

    try:
        conn = get_pg_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        
        # Check if v_telegram_warning_dispatch view exists, otherwise query warnings table
        cur.execute("""
            SELECT EXISTS (
                SELECT FROM information_schema.views 
                WHERE table_schema = 'public' AND table_name = 'v_telegram_warning_dispatch'
            );
        """)
        has_view = cur.fetchone()['exists']

        if has_view:
            cur.execute("SELECT * FROM public.v_telegram_warning_dispatch ORDER BY issued_at_wib DESC;")
        else:
            cur.execute("""
                SELECT warning_id, event_id, level, probability, stations, 
                       issued_at AT TIME ZONE 'Asia/Jakarta' AS issued_at_wib 
                FROM public.warnings 
                WHERE retracted_at IS NULL 
                ORDER BY issued_at DESC;
            """)
        
        warning_rows = cur.fetchall()
        print(f"[INFO] Found {len(warning_rows)} formal warnings in PostgreSQL pocc.")
        cur.close()
        conn.close()
    except Exception as e:
        print(f"[ERROR] Failed to query PostgreSQL pocc: {e}")
        sys.exit(1)

    if not warning_rows:
        print("[INFO] No warnings found to resend.")
        return

    sent = 0
    failed = 0
    api_url = f"https://api.telegram.org/bot{bot_token}/sendMessage" if bot_token else ""

    for idx, warn in enumerate(warning_rows):
        w_id = warn["warning_id"]
        msg = build_warning_message(warn)

        if dry_run:
            print(f"[{idx+1}/{len(warning_rows)}] [DRY-RUN] Would send Warning {w_id}:")
            print(f"--- Payload Preview ---\n{msg}\n-----------------------")
            sent += 1
            continue

        payload = {
            "chat_id": chat_id,
            "text": msg,
            "parse_mode": "Markdown",
            "disable_web_page_preview": True
        }

        try:
            resp = requests.post(api_url, json=payload, timeout=10)
            if resp.status_code == 200:
                print(f"[{idx+1}/{len(warning_rows)}] OK - Sent {w_id}")
                sent += 1
            else:
                print(f"[{idx+1}/{len(warning_rows)}] ERR {w_id}: HTTP {resp.status_code} - {resp.text[:200]}")
                failed += 1
        except Exception as exc:
            print(f"[{idx+1}/{len(warning_rows)}] ERR {w_id}: {exc}")
            failed += 1

        time.sleep(1)

    print(f"\n[SUMMARY] Resend completed. Sent/Previewed: {sent}, Failed: {failed}, Total: {len(warning_rows)}")

if __name__ == "__main__":
    main()
