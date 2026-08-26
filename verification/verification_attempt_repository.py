"""
verification/verification_attempt_repository.py -- PostgreSQL repository for pvv_verification_attempts.

PIMES V9.5 / PVV Phase 5
"""

from __future__ import annotations

import logging
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Iterator, List, Optional

from .matcher import VerificationAttempt, VerificationOutcome
from .config import DatabaseConfig

log = logging.getLogger(__name__)

_SQL_INSERT = """
INSERT INTO pvv_verification_attempts (
    attempt_id, run_id, evaluated_at, outcome, coverage_ratio,
    candidate_event_count, selected_event_id, selected_event_magnitude,
    reasoning
) VALUES (
    %(attempt_id)s, %(run_id)s, %(evaluated_at)s, %(outcome)s, %(coverage_ratio)s,
    %(candidate_event_count)s, %(selected_event_id)s, %(selected_event_magnitude)s,
    %(reasoning)s
)
ON CONFLICT (attempt_id) DO NOTHING
"""

_SQL_SELECT_LATEST = """
SELECT attempt_id, run_id, evaluated_at, outcome, coverage_ratio,
       candidate_event_count, selected_event_id, selected_event_magnitude, reasoning
FROM pvv_verification_attempts
WHERE run_id = %(run_id)s
ORDER BY evaluated_at DESC
LIMIT 1
"""

_SQL_SELECT_ALL_BY_RUN = """
SELECT attempt_id, run_id, evaluated_at, outcome, coverage_ratio,
       candidate_event_count, selected_event_id, selected_event_magnitude, reasoning
FROM pvv_verification_attempts
WHERE run_id = %(run_id)s
ORDER BY evaluated_at DESC
"""

_SQL_UPDATE_CONTRACT_STATUS = """
UPDATE pvv_prediction_contracts
   SET verification_status = %(status)s
 WHERE run_id = %(run_id)s
"""

try:
    import psycopg2
    import psycopg2.extras
    _HAS_PSYCOPG2 = True
except ImportError:
    psycopg2 = None  # type: ignore
    _HAS_PSYCOPG2 = False


def _row_to_attempt(row: dict) -> VerificationAttempt:
    def _utc(val) -> datetime:
        if isinstance(val, datetime):
            if val.tzinfo is None:
                return val.replace(tzinfo=timezone.utc)
            return val.astimezone(timezone.utc)
        dt = datetime.fromisoformat(str(val))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)

    return VerificationAttempt(
        attempt_id=str(row["attempt_id"]),
        run_id=str(row["run_id"]),
        evaluated_at=_utc(row["evaluated_at"]),
        outcome=VerificationOutcome(str(row["outcome"])),
        coverage_ratio=float(row["coverage_ratio"]),
        candidate_event_count=int(row["candidate_event_count"]),
        selected_event_id=str(row["selected_event_id"]) if row.get("selected_event_id") else None,
        selected_event_magnitude=(
            float(row["selected_event_magnitude"])
            if row.get("selected_event_magnitude") is not None
            else None
        ),
        reasoning=str(row.get("reasoning") or ""),
    )


class VerificationAttemptRepository:
    """PostgreSQL repository for pvv_verification_attempts."""

    def __init__(self, db_config: DatabaseConfig) -> None:
        self._db = db_config

    @contextmanager
    def _connect(self) -> Iterator:
        if not _HAS_PSYCOPG2:
            log.error("psycopg2 not installed")
            yield None
            return
        conn = None
        try:
            conn = psycopg2.connect(**self._db.as_psycopg2_kwargs())
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                yield cur
            conn.commit()
        except Exception:
            if conn:
                try:
                    conn.rollback()
                except Exception:
                    pass
            raise
        finally:
            if conn:
                try:
                    conn.close()
                except Exception:
                    pass

    def save(self, attempt: VerificationAttempt, update_contract_status: bool = True) -> bool:
        """
        Persist a VerificationAttempt idempotently.
        Optionally updates verification_status on pvv_prediction_contracts.
        Returns True on success.
        """
        try:
            with self._connect() as cur:
                if cur is None:
                    return False
                cur.execute(_SQL_INSERT, {
                    "attempt_id": attempt.attempt_id,
                    "run_id": attempt.run_id,
                    "evaluated_at": attempt.evaluated_at,
                    "outcome": attempt.outcome.value,
                    "coverage_ratio": attempt.coverage_ratio,
                    "candidate_event_count": attempt.candidate_event_count,
                    "selected_event_id": attempt.selected_event_id,
                    "selected_event_magnitude": attempt.selected_event_magnitude,
                    "reasoning": attempt.reasoning,
                })
                if update_contract_status:
                    cur.execute(_SQL_UPDATE_CONTRACT_STATUS, {
                        "status": attempt.outcome.value,
                        "run_id": attempt.run_id,
                    })
                log.info(
                    "pvv.attempt: %s run_id=%s outcome=%s saved",
                    attempt.attempt_id[:12], attempt.run_id, attempt.outcome.value,
                )
                return True
        except Exception as exc:
            log.error("pvv.attempt: save FAILED -- %s", exc)
            return False

    def load_latest(self, run_id: str) -> Optional[VerificationAttempt]:
        """Return the most recent attempt for a run_id, or None."""
        try:
            with self._connect() as cur:
                if cur is None:
                    return None
                cur.execute(_SQL_SELECT_LATEST, {"run_id": run_id})
                row = cur.fetchone()
                if row is None:
                    return None
                return _row_to_attempt(dict(row))
        except Exception as exc:
            log.error("pvv.attempt: load_latest FAILED for %s -- %s", run_id, exc)
            return None

    def list_by_run_id(self, run_id: str) -> List[VerificationAttempt]:
        """Return all attempts for a run_id, ordered by evaluated_at DESC."""
        try:
            with self._connect() as cur:
                if cur is None:
                    return []
                cur.execute(_SQL_SELECT_ALL_BY_RUN, {"run_id": run_id})
                return [_row_to_attempt(dict(r)) for r in cur.fetchall()]
        except Exception as exc:
            log.error("pvv.attempt: list_by_run_id FAILED -- %s", exc)
            return []