"""
verification/matcher.py -- Prediction window matcher for PVV.

PIMES V9.5 / PVV Phase 5

Matches a PredictionContract against observed BMKG earthquake events
to produce a verification outcome.

Boundary semantics (INCLUSIVE start, EXCLUSIVE end):
    window_start <= event.origin_time_utc < window_end

Selection rule (multiple candidates):
    1. Select event with highest magnitude (most scientifically significant).
    2. Tiebreak: lexicographically smallest event_id (deterministic).

PIMES prediction semantics:
    WATCH     -> expected a significant seismic event
    NO_WATCH  -> expected no significant event
    SAFE_ABSTAIN -> insufficient station data for inference

Verification logic:
    WATCH + compatible event found   -> VALIDATED
    NO_WATCH + no event found        -> VALIDATED
    WATCH + no event found           -> NOT_VALIDATED
    NO_WATCH + compatible event found -> NOT_VALIDATED
    SAFE_ABSTAIN + any result        -> INDETERMINATE
    coverage insufficient            -> DATA_UNAVAILABLE (overrides above)
    window still open                -> PENDING (not yet evaluated)
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import List, Optional
import uuid

log = logging.getLogger(__name__)


class VerificationOutcome(Enum):
    """Final verification outcome for a PredictionContract."""
    PENDING = "PENDING"               # Window still open; not yet evaluated
    VALIDATED = "VALIDATED"           # Prediction confirmed by observation
    NOT_VALIDATED = "NOT_VALIDATED"   # Prediction contradicted by observation
    DATA_UNAVAILABLE = "DATA_UNAVAILABLE"  # Insufficient BMKG coverage
    INDETERMINATE = "INDETERMINATE"   # Cannot determine (e.g. SAFE_ABSTAIN)


@dataclass
class VerificationAttempt:
    """
    Immutable record of one verification evaluation.

    Records: when evaluated, which BMKG acquisitions were available,
    which events were candidates, which was selected, why the outcome
    was assigned.

    This is the audit trail that answers:
      - When was this prediction evaluated?
      - What data was available?
      - Which event was selected?
      - Why was this outcome assigned?
    """
    attempt_id: str
    run_id: str                          # FK: pvv_prediction_contracts.run_id
    evaluated_at: datetime               # UTC
    outcome: VerificationOutcome
    coverage_ratio: float                # [0, 1]
    candidate_event_count: int           # events inside window
    selected_event_id: Optional[str]     # FK: pvv_observed_events.event_id
    selected_event_magnitude: Optional[float]
    reasoning: str                       # Human-readable explanation

    def to_dict(self) -> dict:
        return {
            "attempt_id": self.attempt_id,
            "run_id": self.run_id,
            "evaluated_at": self.evaluated_at.isoformat(),
            "outcome": self.outcome.value,
            "coverage_ratio": self.coverage_ratio,
            "candidate_event_count": self.candidate_event_count,
            "selected_event_id": self.selected_event_id,
            "selected_event_magnitude": self.selected_event_magnitude,
            "reasoning": self.reasoning,
        }

    @property
    def is_final(self) -> bool:
        """True if this outcome is a final (non-pending) state."""
        return self.outcome != VerificationOutcome.PENDING


def filter_candidates_in_window(
    events: list,
    window_start: datetime,
    window_end: datetime,
) -> list:
    """
    Filter ObservedEarthquakeEvent list to those within [window_start, window_end).

    Boundary: window_start <= event.origin_time_utc < window_end
    (inclusive start, exclusive end)
    """
    candidates = []
    for event in events:
        origin = event.origin_time_utc
        if origin.tzinfo is None:
            origin = origin.replace(tzinfo=timezone.utc)
        if window_start <= origin < window_end:
            candidates.append(event)
    return candidates


def select_best_candidate(candidates: list):
    """
    Select the best candidate from a non-empty list.

    Selection rule:
    1. Highest magnitude (most scientifically significant event)
    2. Tiebreak: lexicographically smallest event_id (deterministic)

    Returns one ObservedEarthquakeEvent.
    """
    return min(
        candidates,
        key=lambda e: (-e.magnitude, e.event_id),
    )


def match_contract(
    run_id: str,
    outcome_inference: str,
    window_start: datetime,
    window_end: datetime,
    candidate_events: list,
    coverage_ratio: float,
    min_coverage_ratio: float = 0.5,
) -> VerificationAttempt:
    """
    Evaluate a PredictionContract against observed events.

    Parameters:
        run_id              : PredictionContract.run_id
        outcome_inference   : PredictionContract.outcome (WATCH/NO_WATCH/SAFE_ABSTAIN)
        window_start        : PredictionContract.window_start
        window_end          : PredictionContract.window_end
        candidate_events    : list of ObservedEarthquakeEvent in ANY time range
                              (this function filters to the window internally)
        coverage_ratio      : computed by coverage.compute_coverage_ratio()
        min_coverage_ratio  : threshold below which DATA_UNAVAILABLE is produced

    Returns VerificationAttempt with outcome and full reasoning.
    """
    attempt_id = uuid.uuid4().hex
    evaluated_at = datetime.now(timezone.utc)
    now = evaluated_at

    # 1. Is the window still open?
    if window_end > now:
        log.info(
            "matcher: run_id=%s window still open (ends %s) -> PENDING",
            run_id,
            window_end.isoformat()[:16],
        )
        return VerificationAttempt(
            attempt_id=attempt_id,
            run_id=run_id,
            evaluated_at=evaluated_at,
            outcome=VerificationOutcome.PENDING,
            coverage_ratio=coverage_ratio,
            candidate_event_count=0,
            selected_event_id=None,
            selected_event_magnitude=None,
            reasoning=(
                f"Window ends {window_end.isoformat()[:16]} UTC -- "
                f"not yet closed; evaluation deferred."
            ),
        )

    # 2. SAFE_ABSTAIN -> INDETERMINATE regardless of observations
    if outcome_inference == "SAFE_ABSTAIN":
        log.info("matcher: run_id=%s outcome=SAFE_ABSTAIN -> INDETERMINATE", run_id)
        return VerificationAttempt(
            attempt_id=attempt_id,
            run_id=run_id,
            evaluated_at=evaluated_at,
            outcome=VerificationOutcome.INDETERMINATE,
            coverage_ratio=coverage_ratio,
            candidate_event_count=0,
            selected_event_id=None,
            selected_event_magnitude=None,
            reasoning=(
                "Inference outcome was SAFE_ABSTAIN (insufficient station data). "
                "No definitive prediction was made; verification is INDETERMINATE."
            ),
        )

    # 3. Coverage guard
    if not (coverage_ratio >= min_coverage_ratio):
        log.warning(
            "matcher: run_id=%s coverage=%.3f < threshold=%.3f -> DATA_UNAVAILABLE",
            run_id, coverage_ratio, min_coverage_ratio,
        )
        return VerificationAttempt(
            attempt_id=attempt_id,
            run_id=run_id,
            evaluated_at=evaluated_at,
            outcome=VerificationOutcome.DATA_UNAVAILABLE,
            coverage_ratio=coverage_ratio,
            candidate_event_count=0,
            selected_event_id=None,
            selected_event_magnitude=None,
            reasoning=(
                f"BMKG coverage ratio {coverage_ratio:.3f} is below "
                f"threshold {min_coverage_ratio:.3f}. "
                "Insufficient observation data -- cannot verify."
            ),
        )

    # 4. Filter candidates to window
    candidates = filter_candidates_in_window(candidate_events, window_start, window_end)
    candidate_count = len(candidates)

    log.info(
        "matcher: run_id=%s inference=%s candidates=%d coverage=%.3f",
        run_id, outcome_inference, candidate_count, coverage_ratio,
    )

    # 5. Apply matching logic
    selected = None
    if candidates:
        selected = select_best_candidate(candidates)

    # WATCH: expected an event
    if outcome_inference == "WATCH":
        if selected is not None:
            outcome = VerificationOutcome.VALIDATED
            reasoning = (
                f"WATCH prediction VALIDATED: compatible event M{selected.magnitude:.1f} "
                f"observed at {selected.origin_time_utc.isoformat()[:16]} UTC "
                f"(event_id={selected.event_id[:12]}...) "
                f"from {candidate_count} candidate(s). "
                f"Coverage: {coverage_ratio:.3f}."
            )
        else:
            outcome = VerificationOutcome.NOT_VALIDATED
            reasoning = (
                f"WATCH prediction NOT VALIDATED: no compatible event "
                f"observed in window [{window_start.isoformat()[:16]}, "
                f"{window_end.isoformat()[:16]}) UTC. "
                f"Coverage: {coverage_ratio:.3f}."
            )

    # NO_WATCH: expected no event
    elif outcome_inference == "NO_WATCH":
        if selected is None:
            outcome = VerificationOutcome.VALIDATED
            reasoning = (
                f"NO_WATCH prediction VALIDATED: no compatible event "
                f"observed in window. "
                f"Coverage: {coverage_ratio:.3f}."
            )
        else:
            outcome = VerificationOutcome.NOT_VALIDATED
            reasoning = (
                f"NO_WATCH prediction NOT VALIDATED: event M{selected.magnitude:.1f} "
                f"observed at {selected.origin_time_utc.isoformat()[:16]} UTC "
                f"(event_id={selected.event_id[:12]}...) "
                f"contradicts prediction. "
                f"Coverage: {coverage_ratio:.3f}."
            )
    else:
        # Unknown inference outcome -- treat as INDETERMINATE
        outcome = VerificationOutcome.INDETERMINATE
        reasoning = f"Unknown inference outcome: {outcome_inference!r}"
        log.error("matcher: unknown inference outcome %r for run_id=%s", outcome_inference, run_id)
        selected = None

    log.info(
        "matcher: run_id=%s -> %s (candidates=%d, selected=%s)",
        run_id,
        outcome.value,
        candidate_count,
        selected.event_id[:12] + "..." if selected else "None",
    )

    return VerificationAttempt(
        attempt_id=attempt_id,
        run_id=run_id,
        evaluated_at=evaluated_at,
        outcome=outcome,
        coverage_ratio=coverage_ratio,
        candidate_event_count=candidate_count,
        selected_event_id=selected.event_id if selected else None,
        selected_event_magnitude=selected.magnitude if selected else None,
        reasoning=reasoning,
    )