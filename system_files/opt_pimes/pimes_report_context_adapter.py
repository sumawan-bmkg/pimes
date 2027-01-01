#!/usr/bin/env python3
"""
PIMES Daily Report Context Adapter (V9.5-R) — Telegram Reporting Layer V2 Bridge
=============================================================================
Seamless bridge to telegram_reporting_v2.py providing 100% backward compatibility
for existing orchestrators, schedulers, and web endpoints, while delivering the
Operational Daily Situational Brief specification.

Pure read-only DB transactions for scientific data.
Zero mutations to scientific tables.
Zero secret exposure.
"""

import os
import sys
from pathlib import Path
from typing import Optional, Dict, Any, List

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

load_dotenv()

# Ensure /opt/pimes is in path
for p in ["/opt/pimes", "d:/opt/pimes"]:
    if os.path.exists(p) and p not in sys.path:
        sys.path.insert(0, p)

import telegram_reporting_v2 as tr2

# Export V2 constants & helpers
JAKARTA_TZ = tr2.JAKARTA_TZ
CANONICAL_ACTIVE_STATIONS = tr2.DATA_READY_13_STATIONS
TOTAL_ACTIVE_STATIONS = tr2.TOTAL_DATA_READY_STATIONS
TAU_GLOBAL = tr2.TAU_GLOBAL_WATCH


def get_db_connection(read_only: bool = True):
    """Bridge to tr2.get_db_connection()."""
    return tr2.get_db_connection(read_only=read_only)


def get_daily_report_context(target_date_str: str) -> Dict[str, Any]:
    """
    Authoritative report context builder.
    Returns backward-compatible dictionary with complete v2_context embedded.
    """
    return tr2.get_daily_report_context(target_date_str)


def render_telegram_text(ctx: Dict[str, Any]) -> str:
    """Renders formatted Telegram message text."""
    return tr2.render_telegram_text(ctx)


def render_telegram_payload(ctx: Dict[str, Any]) -> Dict[str, Any]:
    """Renders Telegram Bot API message payload."""
    return tr2.render_telegram_payload(ctx)


def build_report_for_date(target_date_str: str, dry_run: bool = True) -> Dict[str, Any]:
    """Main entry point for orchestrators and API endpoints."""
    return tr2.build_report_for_date(target_date_str, dry_run=dry_run)


def get_daily_situational_brief(target_date_str: str, dry_run: bool = True) -> Dict[str, Any]:
    """Direct V2 entry point for Operational Daily Situational Brief."""
    return tr2.send_daily_situational_brief(target_date_str, dry_run=dry_run)


if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else "2026-09-13"
    print(f"Testing bridge for {target}...")
    rep = build_report_for_date(target, dry_run=True)
    print("Report ID:", rep["context"]["report_id"])
    print("State:", rep["context"]["state"])
    print("Rendered Chunks:", len(tr2.render_daily_situational_brief(rep["context"]["v2_context"])))
