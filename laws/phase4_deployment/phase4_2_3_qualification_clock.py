#!/usr/bin/env python3
"""
PHASE 4.2.3 — QUALIFICATION CLOCK MODULE

Canonical implementation. All qualification logic flows through here.
Single source of truth for deadline calculation and state evaluation.

DOES NOT:
  - Set T0_SCIENTIFIC
  - Enable public warning
  - Modify telemetry
  - Modify correction ledger
  - Auto-transition to scientific mode
"""
from datetime import datetime, timedelta, timezone


DURATION_HOURS = 72
VERSION = "phase4.2.3.v1"

# Canonical qualification deadline formula
def calculate_qualification_deadline(start_utc: datetime) -> datetime:
    """
    Canonical: deadline = start_utc + timedelta(hours=72).
    Accepts timezone-aware or naive (assumed UTC if naive).
    Returns timezone-aware UTC datetime.
    """
    if start_utc.tzinfo is None:
        start_utc = start_utc.replace(tzinfo=timezone.utc)
    return (start_utc + timedelta(hours=DURATION_HOURS)).astimezone(timezone.utc)


def evaluate_qualification_clock(
    now_utc: datetime,
    start_utc: datetime,
    deadline_utc: datetime,
) -> dict:
    """
    Pure function: evaluates qualification state.
    No DB access. No side effects. Fully deterministic.
    """
    if now_utc.tzinfo is None:
        now_utc = now_utc.replace(tzinfo=timezone.utc)
    if start_utc.tzinfo is None:
        start_utc = start_utc.replace(tzinfo=timezone.utc)
    if deadline_utc.tzinfo is None:
        deadline_utc = deadline_utc.replace(tzinfo=timezone.utc)

    elapsed = now_utc - start_utc
    remaining = deadline_utc - now_utc

    elapsed_seconds = int(elapsed.total_seconds())
    remaining_seconds = int(remaining.total_seconds())

    if now_utc < start_utc:
        state = "QUALIFICATION_INVALID"
    elif now_utc < deadline_utc:
        state = "QUALIFICATION_RUNNING"
    else:
        state = "QUALIFICATION_COMPLETE"

    return {
        "qualification_state": state,
        "prospective_start_utc": start_utc,
        "qualification_deadline_utc": deadline_utc,
        "elapsed_seconds": elapsed_seconds,
        "remaining_seconds": remaining_seconds,
        "evaluated_at_utc": now_utc,
    }


def fmt_ts(dt: datetime) -> str:
    """ISO 8601 UTC format."""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).isoformat()
