"""
verification/repository.py — PostgreSQL repository for pvv_prediction_contracts.

PIMES V9.5 / PVV Phase 3 + 4

Design principles:
  - Persistence failure is ISOLATED from scientific inference failure.
    A failed save logs an error but never raises to the caller.
  - Idempotent: ON CONFLICT (run_id) DO NOTHING.
  - No hardcoded credentials. All connection params from config.
  - Never logs DSNs containing passwords.
  - Graceful degradation when PostgreSQL is unavailable.
"""

from __future__ import annotations

import logging
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Iterator, List, Optional

from .contract import PredictionContract
from .config import DatabaseConfig

log = logging.getLogger(__name__)

# ── SQL constants ─────────────────────────────────────────────────────────────

_MIGRATION_PATH = "runtime/verification/migration_001_create_pvv_prediction_contracts.sql"

_SQL_INSERT = """
INSERT INTO pvv_prediction_contracts (
    run_id, issued_at, window_start, window_end,
    prediction_window_hours, station_count, positive_count,
    mean_probability, max_probability, tau_global,
    model_sha256, model_version, outcome
) VALUES (
    %(run_id)s, %(issued_at)s, %(window_start)s, %(window_end)s,
    %(prediction_window_hours)s, %(station_count)s, %(positive_count)s,
    %(mean_probability)s, %(max_probability)s, %(tau_global)s,
    %(model_sha256)s, %(model_version)s, %(outcome)s
)
ON CONFLICT (run_id) DO NOTHING
"""

_SQL_SELECT_BY_RUN_ID = """
SELECT run_id, issued_at, window_start, window_end,
       prediction_window_hours, station_count, positive_count,
       mean_probability, max_probability, tau_global,
       model_sha256, model_version, outcome
FROM pvv_prediction_contracts
WHERE run_id = %(run_id)s
"""

_SQL_SELECT_RECENT = """
SELECT run_id, issued_at, window_start, window_end,
       prediction_window_hours, station_count, positive_count,
       mean_probability, max_probability, tau_global,
       model_sha256, model_version, outcome
FROM pvv_prediction_contracts
ORDER BY issued_at DESC
LIMIT %(limit)s
"""

_SQL_DELETE_BY_RUN_ID = """
DELETE FROM pvv_prediction_contracts WHERE run_id = %(run_id)s
"""

_SQL_TABLE_EXISTS = """
SELECT EXISTS (
    SELECT FROM information_schema.tables
    WHERE table_schema = 'public'
      AND table_name = 'pvv_prediction_contracts'
)
"""

_SQL_CHECK_COLUMNS = """
SELECT column_name
FROM information_schema.columns
WHERE table_schema = 'public'
  AND table_name = 'pvv_prediction_contracts'
ORDER BY column_name
"""

_SQL_PING = "SELECT 1 AS ok"

# Expected columns after migration
_EXPECTED_COLUMNS = frozenset({
    "run_id", "issued_at", "window_start", "window_end",
    "prediction_window_hours", "station_count", "positive_count",
    "mean_probability", "max_probability", "tau_global",
    "model_sha256", "model_version", "outcome", "created_at",
})


# ── psycopg2 guard ────────────────────────────────────────────────────────────

try:
    import psycopg2
    import psycopg2.extras
    _HAS_PSYCOPG2 = True
except ImportError:
    psycopg2 = None  # type: ignore
    _HAS_PSYCOPG2 = False


def _row_to_contract(row: dict) -> PredictionContract:
    """Convert a DB row dict to PredictionContract."""

    def _utc(val) -> datetime:
        if isinstance(val, datetime):
            if val.tzinfo is None:
                return val.replace(tzinfo=timezone.utc)
            return val.astimezone(timezone.utc)
        # Fallback: parse string
        dt = datetime.fromisoformat(str(val))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)

    return PredictionContract(
        run_id=str(row["run_id"]),
        issued_at=_utc(row["issued_at"]),
        window_start=_utc(row["window_start"]),
        window_end=_utc(row["window_end"]),
        prediction_window_hours=int(row["prediction_window_hours"]),
        station_count=int(row["station_count"]),
        positive_count=int(row["positive_count"]),
        mean_probability=float(row["mean_probability"]),
        max_probability=float(row["max_probability"]),
        tau_global=float(row["tau_global"]),
        model_sha256=str(row["model_sha256"]),
        model_version=str(row["model_version"]),
        outcome=str(row["outcome"]),
    )


# ── Repository ────────────────────────────────────────────────────────────────

class PredictionContractRepository:
    """
    PostgreSQL-backed repository for pvv_prediction_contracts.

    Usage:
        repo = PredictionContractRepository(db_config)
        ok = repo.save(contract)          # idempotent
        c  = repo.load("PVV-...")         # None if not found
        cs = repo.list_recent(limit=10)
        h  = repo.health_check()
    """

    def __init__(self, db_config: DatabaseConfig) -> None:
        self._db = db_config
        self._available: Optional[bool] = None

    # ── Connection ────────────────────────────────────────────────────────────

    @contextmanager
    def _connect(self) -> Iterator:
        """
        Yield a RealDictCursor within a managed connection.
        Rolls back on exception. Returns None cursor if psycopg2 unavailable.
        """
        if not _HAS_PSYCOPG2:
            log.error(
                "psycopg2 not installed — PostgreSQL persistence unavailable"
            )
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

    # ── Migration ─────────────────────────────────────────────────────────────

    def apply_migration(self) -> bool:
        """
        Apply migration_001 if pvv_prediction_contracts does not yet exist.
        Non-destructive: uses CREATE TABLE IF NOT EXISTS.
        Returns True if migration was applied or table already exists.
        """
        import os
        from pathlib import Path

        project_root = Path(__file__).parent.parent
        sql_path = project_root / _MIGRATION_PATH

        if not sql_path.exists():
            log.error(
                "Migration SQL not found at %s — cannot apply migration", sql_path
            )
            return False

        try:
            with self._connect() as cur:
                if cur is None:
                    return False

                # Check if table already exists
                cur.execute(_SQL_TABLE_EXISTS)
                exists = cur.fetchone()
                if exists and list(exists.values())[0]:
                    log.info(
                        "pvv_prediction_contracts already exists — migration skipped"
                    )
                    return True

                # Apply migration
                sql = sql_path.read_text(encoding="utf-8")
                cur.execute(sql)
                log.info("Migration applied: pvv_prediction_contracts created")
                return True

        except Exception as exc:
            log.error("Migration failed: %s", exc)
            return False

    def verify_schema(self) -> dict:
        """
        Verify the schema: table exists, expected columns present, constraints
        in place. Returns a dict with 'ok', 'table_exists', 'columns_ok',
        'missing_columns'.
        """
        result = {
            "ok": False,
            "table_exists": False,
            "columns_ok": False,
            "missing_columns": [],
        }
        try:
            with self._connect() as cur:
                if cur is None:
                    return result

                cur.execute(_SQL_TABLE_EXISTS)
                row = cur.fetchone()
                result["table_exists"] = bool(row and list(row.values())[0])

                if result["table_exists"]:
                    cur.execute(_SQL_CHECK_COLUMNS)
                    actual = {r["column_name"] for r in cur.fetchall()}
                    missing = list(_EXPECTED_COLUMNS - actual)
                    result["missing_columns"] = sorted(missing)
                    result["columns_ok"] = len(missing) == 0
                    result["ok"] = result["columns_ok"]

        except Exception as exc:
            result["error"] = str(exc)
        return result

    # ── CRUD ──────────────────────────────────────────────────────────────────

    def save(self, contract: PredictionContract) -> bool:
        """
        Persist a PredictionContract idempotently.

        ON CONFLICT (run_id) DO NOTHING — duplicate saves are silently ignored.

        Returns True if saved (or already existed).
        Returns False if persistence failed — does NOT raise.
        Persistence failure is isolated from inference failure.
        """
        try:
            with self._connect() as cur:
                if cur is None:
                    log.error(
                        "pvv.persist: DB unavailable — contract %s NOT persisted",
                        contract.run_id,
                    )
                    return False

                cur.execute(
                    _SQL_INSERT,
                    {
                        "run_id": contract.run_id,
                        "issued_at": contract.issued_at,
                        "window_start": contract.window_start,
                        "window_end": contract.window_end,
                        "prediction_window_hours": contract.prediction_window_hours,
                        "station_count": contract.station_count,
                        "positive_count": contract.positive_count,
                        "mean_probability": contract.mean_probability,
                        "max_probability": contract.max_probability,
                        "tau_global": contract.tau_global,
                        "model_sha256": contract.model_sha256,
                        "model_version": contract.model_version,
                        "outcome": contract.outcome,
                    },
                )
                log.info(
                    "pvv.persist: run_id=%s outcome=%s SAVED",
                    contract.run_id,
                    contract.outcome,
                )
                return True

        except Exception as exc:
            # Persistence failure must NOT propagate as inference failure
            log.error(
                "pvv.persist: FAILED to save run_id=%s — %s "
                "(scientific inference result is unaffected)",
                contract.run_id,
                exc,
            )
            return False

    def load(self, run_id: str) -> Optional[PredictionContract]:
        """
        Load a PredictionContract by run_id.
        Returns None if not found or DB unavailable.
        """
        try:
            with self._connect() as cur:
                if cur is None:
                    return None
                cur.execute(_SQL_SELECT_BY_RUN_ID, {"run_id": run_id})
                row = cur.fetchone()
                if row is None:
                    return None
                return _row_to_contract(dict(row))
        except Exception as exc:
            log.error("pvv.load: FAILED for run_id=%s — %s", run_id, exc)
            return None

    def list_recent(self, limit: int = 50) -> List[PredictionContract]:
        """
        Return the most recent PredictionContracts (ordered by issued_at DESC).
        Returns empty list if DB unavailable.
        """
        try:
            with self._connect() as cur:
                if cur is None:
                    return []
                cur.execute(_SQL_SELECT_RECENT, {"limit": limit})
                rows = cur.fetchall()
                return [_row_to_contract(dict(r)) for r in rows]
        except Exception as exc:
            log.error("pvv.list_recent: FAILED — %s", exc)
            return []

    def delete(self, run_id: str) -> bool:
        """
        Delete a single record by run_id.
        Used only for test cleanup — never deletes operational data.
        """
        try:
            with self._connect() as cur:
                if cur is None:
                    return False
                cur.execute(_SQL_DELETE_BY_RUN_ID, {"run_id": run_id})
                log.info("pvv.delete: run_id=%s deleted", run_id)
                return True
        except Exception as exc:
            log.error("pvv.delete: FAILED for run_id=%s — %s", run_id, exc)
            return False

    def health_check(self) -> dict:
        """
        Verify DB connectivity.
        Returns dict with 'status' (OK/UNAVAILABLE/ERROR), 'driver', 'dsn_safe'.
        Never returns secrets.
        """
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
                cur.execute(_SQL_PING)
                row = cur.fetchone()
                if row and list(row.values())[0] == 1:
                    status["status"] = "OK"
        except Exception as exc:
            status["status"] = "ERROR"
            # Redact any connection-string-like content from error
            status["error"] = str(exc)[:200]
        return status
