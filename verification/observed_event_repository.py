"""
verification/observed_event_repository.py -- PostgreSQL repository for pvv_observed_events.

PIMES V9.5 / PVV Phase 5

Idempotent persistence of ObservedEarthquakeEvent records.
ON CONFLICT (event_id) DO NOTHING -- same event may be seen from multiple polls.
"""

from __future__ import annotations

import logging
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Iterator, List, Optional

from .bmkg.normalizer import ObservedEarthquakeEvent
from .config import DatabaseConfig

log = logging.getLogger(__name__)

_SQL_INSERT = """
INSERT INTO pvv_observed_events (
    event_id, origin_time_utc, latitude, longitude, magnitude,
    depth_km, region_text, source_endpoint, acquisition_id, raw_payload_reference
) VALUES (
    %(event_id)s, %(origin_time_utc)s, %(latitude)s, %(longitude)s, %(magnitude)s,
    %(depth_km)s, %(region_text)s, %(source_endpoint)s, %(acquisition_id)s,
    %(raw_payload_reference)s
)
ON CONFLICT (event_id) DO NOTHING
"""

_SQL_SELECT_BY_ID = """
SELECT event_id, origin_time_utc, latitude, longitude, magnitude,
       depth_km, region_text, source_endpoint, acquisition_id, raw_payload_reference
FROM pvv_observed_events
WHERE event_id = %(event_id)s
"""

_SQL_SELECT_IN_WINDOW = """
SELECT event_id, origin_time_utc, latitude, longitude, magnitude,
       depth_km, region_text, source_endpoint, acquisition_id, raw_payload_reference
FROM pvv_observed_events
WHERE origin_time_utc >= %(window_start)s
  AND origin_time_utc < %(window_end)s
ORDER BY magnitude DESC, event_id ASC
"""

_SQL_TABLE_EXISTS = """
SELECT EXISTS (
    SELECT FROM information_schema.tables
    WHERE table_schema = 'public'
      AND table_name = 'pvv_observed_events'
)
"""

try:
    import psycopg2
    import psycopg2.extras
    _HAS_PSYCOPG2 = True
except ImportError:
    psycopg2 = None  # type: ignore
    _HAS_PSYCOPG2 = False


def _row_to_event(row: dict) -> ObservedEarthquakeEvent:
    def _utc(val) -> datetime:
        if isinstance(val, datetime):
            if val.tzinfo is None:
                return val.replace(tzinfo=timezone.utc)
            return val.astimezone(timezone.utc)
        dt = datetime.fromisoformat(str(val))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)

    return ObservedEarthquakeEvent(
        event_id=str(row["event_id"]),
        origin_time_utc=_utc(row["origin_time_utc"]),
        latitude=float(row["latitude"]),
        longitude=float(row["longitude"]),
        magnitude=float(row["magnitude"]),
        depth_km=float(row["depth_km"]) if row["depth_km"] is not None else None,
        region_text=str(row.get("region_text") or ""),
        source_endpoint=str(row["source_endpoint"]),
        acquisition_id=str(row["acquisition_id"]),
        raw_payload_reference=str(row.get("raw_payload_reference") or ""),
    )


class ObservedEventRepository:
    """PostgreSQL repository for pvv_observed_events."""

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

    def save(self, event: ObservedEarthquakeEvent) -> bool:
        """Persist an ObservedEarthquakeEvent idempotently. Returns True on success."""
        try:
            with self._connect() as cur:
                if cur is None:
                    return False
                cur.execute(_SQL_INSERT, {
                    "event_id": event.event_id,
                    "origin_time_utc": event.origin_time_utc,
                    "latitude": event.latitude,
                    "longitude": event.longitude,
                    "magnitude": event.magnitude,
                    "depth_km": event.depth_km,
                    "region_text": event.region_text,
                    "source_endpoint": event.source_endpoint,
                    "acquisition_id": event.acquisition_id,
                    "raw_payload_reference": event.raw_payload_reference,
                })
                log.info("pvv.obs: event %s saved", event.event_id[:12] + "...")
                return True
        except Exception as exc:
            log.error("pvv.obs: save FAILED for event %s -- %s", event.event_id[:12], exc)
            return False

    def load(self, event_id: str) -> Optional[ObservedEarthquakeEvent]:
        """Load an event by event_id. Returns None if not found."""
        try:
            with self._connect() as cur:
                if cur is None:
                    return None
                cur.execute(_SQL_SELECT_BY_ID, {"event_id": event_id})
                row = cur.fetchone()
                if row is None:
                    return None
                return _row_to_event(dict(row))
        except Exception as exc:
            log.error("pvv.obs: load FAILED for %s -- %s", event_id[:12], exc)
            return None

    def list_in_window(
        self,
        window_start: datetime,
        window_end: datetime,
    ) -> List[ObservedEarthquakeEvent]:
        """Return all events with origin_time_utc in [window_start, window_end)."""
        try:
            with self._connect() as cur:
                if cur is None:
                    return []
                cur.execute(_SQL_SELECT_IN_WINDOW, {
                    "window_start": window_start,
                    "window_end": window_end,
                })
                return [_row_to_event(dict(r)) for r in cur.fetchall()]
        except Exception as exc:
            log.error("pvv.obs: list_in_window FAILED -- %s", exc)
            return []

    def health_check(self) -> dict:
        """Check DB connectivity."""
        status = {
            "status": "UNAVAILABLE",
            "driver": "psycopg2" if _HAS_PSYCOPG2 else "MISSING",
            "dsn_safe": self._db.as_dsn_no_secret(),
        }
        if not _HAS_PSYCOPG2:
            return status
        try:
            with self._connect() as cur:
                if cur is None:
                    return status
                cur.execute(_SQL_TABLE_EXISTS)
                row = cur.fetchone()
                if row and list(row.values())[0]:
                    status["status"] = "OK"
                else:
                    status["status"] = "TABLE_MISSING"
        except Exception as exc:
            status["status"] = "ERROR"
            status["error"] = str(exc)[:200]
        return status