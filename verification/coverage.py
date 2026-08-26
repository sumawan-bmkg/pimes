"""
verification/coverage.py -- Coverage guard for PVV prediction windows.

PIMES V9.5 / PVV Phase 5

Determines whether BMKG observation data was sufficiently available
during a prediction window to allow scientific verification.

If coverage is insufficient (too many acquisition failures), the
verification outcome MUST be DATA_UNAVAILABLE, not NOT_VALIDATED.

This is critical: absence of observed events must be distinguished from
absence of observation data.
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import List

log = logging.getLogger(__name__)

# Minimum fraction of expected polls that must succeed for sufficient coverage.
# Example: 24h window with 15min interval = 96 expected polls.
# At 0.5 threshold: need >= 48 successful polls.
MIN_COVERAGE_RATIO: float = 0.5


def compute_coverage_ratio(
    window_start: datetime,
    window_end: datetime,
    acquisition_interval_minutes: int,
    successful_polls: int,
) -> float:
    """
    Compute the coverage ratio for a prediction window.

    coverage_ratio = successful_polls / expected_polls

    expected_polls = window_duration_minutes / acquisition_interval_minutes

    Returns value in [0, 1]. Returns 0.0 if window is invalid.
    """
    if window_end <= window_start:
        log.warning("coverage: window_end <= window_start -- coverage = 0.0")
        return 0.0
    if acquisition_interval_minutes < 1:
        log.warning("coverage: acquisition_interval_minutes < 1 -- coverage = 0.0")
        return 0.0

    window_minutes = (window_end - window_start).total_seconds() / 60.0
    expected = window_minutes / acquisition_interval_minutes

    if expected <= 0:
        return 0.0

    ratio = min(1.0, successful_polls / expected)
    log.info(
        "coverage: window=%s->%s, expected=%.1f polls, successful=%d, ratio=%.3f",
        window_start.isoformat()[:16],
        window_end.isoformat()[:16],
        expected,
        successful_polls,
        ratio,
    )
    return ratio


def count_successful_polls(
    acquisitions: list,
    window_start: datetime,
    window_end: datetime,
) -> int:
    """
    Count acquisition records with status SUCCESS or EMPTY that fall
    within [window_start, window_end).

    EMPTY counts as successful coverage: BMKG responded but had no events,
    which is scientifically valid (no earthquake in progress).

    acquisitions: list of AcquisitionRecord (or any object with
                  .fetched_at datetime and .status str attributes).
    """
    COVERAGE_SUCCESSES = frozenset({"SUCCESS", "EMPTY"})
    count = 0
    for acq in acquisitions:
        fetched_at = acq.fetched_at
        if fetched_at is None:
            continue
        if fetched_at.tzinfo is None:
            from datetime import timezone
            fetched_at = fetched_at.replace(tzinfo=timezone.utc)
        if window_start <= fetched_at < window_end:
            if str(acq.status) in COVERAGE_SUCCESSES:
                count += 1
    return count


def is_sufficient_coverage(
    coverage_ratio: float,
    threshold: float = MIN_COVERAGE_RATIO,
) -> bool:
    """Return True if coverage_ratio >= threshold."""
    return coverage_ratio >= threshold