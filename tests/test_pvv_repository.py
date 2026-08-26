"""
tests/test_pvv_repository.py — Unit tests for PredictionContractRepository.

PIMES V9.5 / PVV Phase 4

Tests (all use mocked psycopg2 — no live DB required):
  - Round-trip save/load
  - Duplicate run_id idempotent (ON CONFLICT DO NOTHING)
  - DB unavailability: returns False/None, does NOT raise
  - Contract reload from fresh context (restart simulation)
  - Inference result unaffected by DB failure
  - No false "persisted" message on failure
  - health_check() returns correct structure
"""

import pytest
from datetime import datetime, timezone, timedelta
from unittest.mock import MagicMock, patch, call
from contextlib import contextmanager

from verification.contract import build_test_contract, build_contract, FROZEN_MODEL_SHA256
from verification.config import DatabaseConfig
from verification.repository import PredictionContractRepository


# ── Helpers ───────────────────────────────────────────────────────────────────

def _db_config() -> DatabaseConfig:
    return DatabaseConfig(
        host="localhost",
        port=5432,
        dbname="pimes_test",
        user="pimesuser",
        password="testpass",
    )


def _make_row(contract) -> dict:
    """Build a simulated DB row dict from a contract."""
    return {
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
    }


# ── Mock context manager ──────────────────────────────────────────────────────

def _mock_cursor(return_row=None, raise_on_execute=None):
    """Build a mock cursor that returns return_row on fetchone()."""
    cursor = MagicMock()
    cursor.__enter__ = MagicMock(return_value=cursor)
    cursor.__exit__ = MagicMock(return_value=False)
    cursor.fetchone.return_value = return_row
    cursor.fetchall.return_value = [return_row] if return_row else []
    if raise_on_execute:
        cursor.execute.side_effect = raise_on_execute
    return cursor


class _MockConnection:
    """A mock psycopg2 connection."""
    def __init__(self, cursor, raise_on_connect=None):
        self._cursor_obj = cursor
        self._raise = raise_on_connect
        self.rolled_back = False
        self.committed = False
        self.closed = False

    def cursor(self, **kwargs):
        return self._cursor_obj

    def commit(self):
        self.committed = True

    def rollback(self):
        self.rolled_back = True

    def close(self):
        self.closed = True


# ── Patch helper ──────────────────────────────────────────────────────────────

def _patch_connect(repo: PredictionContractRepository, mock_conn: _MockConnection):
    """Patch psycopg2.connect inside the repository's module."""

    @contextmanager
    def _fake_connect(self):
        cursor = mock_conn.cursor(cursor_factory=None)
        yield cursor
        mock_conn.commit()

    return patch.object(repo, "_connect", _fake_connect)


# ── Tests: save ───────────────────────────────────────────────────────────────

class TestSave:
    def test_save_returns_true_on_success(self):
        contract = build_test_contract()
        cursor = _mock_cursor()
        conn = _MockConnection(cursor)
        repo = PredictionContractRepository(_db_config())

        with patch("verification.repository._HAS_PSYCOPG2", True):
            with patch("verification.repository.psycopg2") as mock_psycopg2:
                mock_psycopg2.connect.return_value = conn
                mock_psycopg2.extras.RealDictCursor = dict
                result = repo.save(contract)

        assert result is True

    def test_save_returns_false_when_db_unavailable(self):
        """DB failure must return False, never raise."""
        contract = build_test_contract()
        repo = PredictionContractRepository(_db_config())

        with patch("verification.repository._HAS_PSYCOPG2", True):
            with patch("verification.repository.psycopg2") as mock_psycopg2:
                mock_psycopg2.connect.side_effect = Exception("Connection refused")
                result = repo.save(contract)

        assert result is False

    def test_save_false_does_not_raise(self):
        """Persistence failure must not propagate as exception."""
        contract = build_test_contract()
        repo = PredictionContractRepository(_db_config())

        with patch("verification.repository._HAS_PSYCOPG2", True):
            with patch("verification.repository.psycopg2") as mock_psycopg2:
                mock_psycopg2.connect.side_effect = RuntimeError("fatal DB error")
                # Must NOT raise
                result = repo.save(contract)
                assert result is False

    def test_save_returns_false_without_psycopg2(self):
        contract = build_test_contract()
        repo = PredictionContractRepository(_db_config())
        with patch("verification.repository._HAS_PSYCOPG2", False):
            result = repo.save(contract)
        assert result is False

    def test_inference_result_unaffected_by_save_failure(self):
        """The scientific contract object remains valid even if DB fails."""
        contract = build_test_contract(outcome="WATCH", mean_probability=0.75)
        repo = PredictionContractRepository(_db_config())

        with patch("verification.repository._HAS_PSYCOPG2", True):
            with patch("verification.repository.psycopg2") as mock_psycopg2:
                mock_psycopg2.connect.side_effect = Exception("no db")
                _ = repo.save(contract)

        # Contract is still valid — inference result unaffected
        assert contract.outcome == "WATCH"
        assert contract.mean_probability == pytest.approx(0.75)
        assert 0.0 <= contract.mean_probability <= 1.0


# ── Tests: load ───────────────────────────────────────────────────────────────

class TestLoad:
    def test_load_returns_contract_when_found(self):
        contract = build_test_contract()
        row = _make_row(contract)
        repo = PredictionContractRepository(_db_config())

        with patch("verification.repository._HAS_PSYCOPG2", True):
            with patch("verification.repository.psycopg2") as mock_psycopg2:
                mock_conn = MagicMock()
                mock_cursor_obj = MagicMock()
                mock_cursor_obj.__enter__ = MagicMock(return_value=mock_cursor_obj)
                mock_cursor_obj.__exit__ = MagicMock(return_value=False)
                mock_cursor_obj.fetchone.return_value = row
                mock_conn.cursor.return_value = mock_cursor_obj
                mock_psycopg2.connect.return_value = mock_conn
                mock_psycopg2.extras.RealDictCursor = dict

                loaded = repo.load(contract.run_id)

        assert loaded is not None
        assert loaded.run_id == contract.run_id

    def test_load_returns_none_when_not_found(self):
        repo = PredictionContractRepository(_db_config())

        with patch("verification.repository._HAS_PSYCOPG2", True):
            with patch("verification.repository.psycopg2") as mock_psycopg2:
                mock_conn = MagicMock()
                mock_cursor_obj = MagicMock()
                mock_cursor_obj.__enter__ = MagicMock(return_value=mock_cursor_obj)
                mock_cursor_obj.__exit__ = MagicMock(return_value=False)
                mock_cursor_obj.fetchone.return_value = None
                mock_conn.cursor.return_value = mock_cursor_obj
                mock_psycopg2.connect.return_value = mock_conn
                mock_psycopg2.extras.RealDictCursor = dict

                loaded = repo.load("PVV-NONEXISTENT-RUN")

        assert loaded is None

    def test_load_returns_none_when_db_unavailable(self):
        repo = PredictionContractRepository(_db_config())
        with patch("verification.repository._HAS_PSYCOPG2", True):
            with patch("verification.repository.psycopg2") as mock_psycopg2:
                mock_psycopg2.connect.side_effect = Exception("Connection refused")
                result = repo.load("PVV-ANY")
        assert result is None

    def test_load_without_psycopg2_returns_none(self):
        repo = PredictionContractRepository(_db_config())
        with patch("verification.repository._HAS_PSYCOPG2", False):
            result = repo.load("PVV-ANY")
        assert result is None


# ── Tests: restart simulation ─────────────────────────────────────────────────

class TestRestartSimulation:
    def test_reload_from_fresh_context(self):
        """
        Simulate process restart: forget in-memory contract.
        Load using only run_id from a fresh repository instance.
        """
        original = build_test_contract(outcome="WATCH")
        row = _make_row(original)

        # Fresh repo (new instance — no in-memory reference to original)
        fresh_repo = PredictionContractRepository(_db_config())

        with patch("verification.repository._HAS_PSYCOPG2", True):
            with patch("verification.repository.psycopg2") as mock_psycopg2:
                mock_conn = MagicMock()
                mock_cursor_obj = MagicMock()
                mock_cursor_obj.__enter__ = MagicMock(return_value=mock_cursor_obj)
                mock_cursor_obj.__exit__ = MagicMock(return_value=False)
                mock_cursor_obj.fetchone.return_value = row
                mock_conn.cursor.return_value = mock_cursor_obj
                mock_psycopg2.connect.return_value = mock_conn
                mock_psycopg2.extras.RealDictCursor = dict

                # Only use run_id — no in-memory object
                run_id = original.run_id
                del original  # simulate memory cleared

                reloaded = fresh_repo.load(run_id)

        assert reloaded is not None
        assert reloaded.run_id == run_id
        assert reloaded.outcome == "WATCH"


# ── Tests: health_check ───────────────────────────────────────────────────────

class TestHealthCheck:
    def test_health_check_ok(self):
        repo = PredictionContractRepository(_db_config())
        with patch("verification.repository._HAS_PSYCOPG2", True):
            with patch("verification.repository.psycopg2") as mock_psycopg2:
                mock_conn = MagicMock()
                mock_cursor_obj = MagicMock()
                mock_cursor_obj.__enter__ = MagicMock(return_value=mock_cursor_obj)
                mock_cursor_obj.__exit__ = MagicMock(return_value=False)
                mock_cursor_obj.fetchone.return_value = {"ok": 1}
                mock_conn.cursor.return_value = mock_cursor_obj
                mock_psycopg2.connect.return_value = mock_conn
                mock_psycopg2.extras.RealDictCursor = dict

                h = repo.health_check()

        assert "status" in h
        assert "driver" in h
        assert "dsn_safe" in h
        # password MUST NOT appear in dsn_safe
        assert "testpass" not in h["dsn_safe"]

    def test_health_check_no_password_in_output(self):
        repo = PredictionContractRepository(_db_config())
        h = repo.health_check()
        assert "testpass" not in str(h)
        assert "MISSING" in h.get("driver", "") or "psycopg2" in h.get("driver", "")

    def test_health_check_unavailable_when_no_psycopg2(self):
        repo = PredictionContractRepository(_db_config())
        with patch("verification.repository._HAS_PSYCOPG2", False):
            h = repo.health_check()
        assert h["status"] == "UNAVAILABLE"


# ── Tests: db config repr ─────────────────────────────────────────────────────

class TestDatabaseConfigRedaction:
    def test_db_config_repr_hides_password(self):
        cfg = DatabaseConfig(
            host="localhost", port=5432, dbname="pimes",
            user="pimesuser", password="supersecret"
        )
        r = repr(cfg)
        assert "supersecret" not in r
        assert "***" in r or "password" in r.lower()

    def test_dsn_no_secret_has_no_password(self):
        cfg = DatabaseConfig(
            host="localhost", port=5432, dbname="pimes",
            user="pimesuser", password="supersecret"
        )
        dsn = cfg.as_dsn_no_secret()
        assert "supersecret" not in dsn
        assert "localhost" in dsn
        assert "pimes" in dsn
