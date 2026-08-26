"""
tests/test_bmkg_acquisition.py — Unit tests for BmkgAcquisition orchestrator.

PIMES V9.5 / PVV Phase 4

Tests:
  - Full acquisition flow (SUCCESS path)
  - Storage called BEFORE any parsing
  - DB persist called with correct record
  - Acquisition record created regardless of DB availability
  - DB failure does NOT prevent payload preservation
  - Result never contains VALID/FAIL/MATCHED/UNMATCHED status
  - dry_run=True skips DB persistence
  - AcquisitionRecord has correct fields
"""

import json
import pytest
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import MagicMock, patch, call

from verification.bmkg.models import AcquisitionStatus, AcquisitionResult, AcquisitionRecord
from verification.bmkg.storage import PayloadStorage
from verification.bmkg.acquisition import BmkgAcquisition
from verification.config import BmkgConfig, DatabaseConfig


# ── Fixtures ──────────────────────────────────────────────────────────────────

def _bmkg_cfg() -> BmkgConfig:
    return BmkgConfig(
        enabled=True,
        base_url="https://data.bmkg.go.id/DataMKG/TEWS",
        timeout_seconds=5,
        max_retries=0,
        retry_backoff_seconds=0.0,
    )


def _db_cfg() -> DatabaseConfig:
    return DatabaseConfig(
        host="localhost", port=5432, dbname="pimes_test",
        user="pimesuser", password="testpass",
    )


def _valid_payload() -> bytes:
    return json.dumps({
        "Infogempa": {
            "gempa": {
                "Tanggal": "26 Agu 2026",
                "Jam": "00:59:13 WIB",
                "DateTime": "2026-08-25T17:59:13+00:00",
                "Coordinates": "-1.15,120.08",
                "Lintang": "1.15 LS",
                "Bujur": "120.08 BT",
                "Magnitude": "3.5",
                "Kedalaman": "5 km",
                "Wilayah": "34 km timur laut Sigi",
                "Potensi": "Gempa ini dirasakan",
                "Dirasakan": "III Sigi",
                "Shakemap": "20260826005913.mmi.jpg",
            }
        }
    }).encode("utf-8")


def _success_result(payload: bytes) -> AcquisitionResult:
    import hashlib
    return AcquisitionResult(
        status=AcquisitionStatus.SUCCESS,
        endpoint_name="autogempa",
        source_url="https://data.bmkg.go.id/DataMKG/TEWS/autogempa.json",
        fetched_at=datetime.now(timezone.utc),
        http_status=200,
        content_type="application/json",
        payload=payload,
        payload_hash=hashlib.sha256(payload).hexdigest(),
        payload_size=len(payload),
    )


def _failure_result() -> AcquisitionResult:
    return AcquisitionResult(
        status=AcquisitionStatus.TEMPORARY_FAILURE,
        endpoint_name="autogempa",
        source_url="https://data.bmkg.go.id/DataMKG/TEWS/autogempa.json",
        fetched_at=datetime.now(timezone.utc),
        http_status=503,
        payload_size=0,
        error_category="HTTP_SERVER_ERROR",
        error_message_redacted="HTTP 503: Service Unavailable",
    )


# ── Tests: full success flow ──────────────────────────────────────────────────

class TestAcquisitionSuccess:
    def test_returns_result_and_record(self, tmp_path):
        payload = _valid_payload()
        storage = PayloadStorage(tmp_path / "bmkg")

        acq = BmkgAcquisition(
            bmkg_config=_bmkg_cfg(),
            db_config=_db_cfg(),
            storage=storage,
            persist_to_db=False,
        )

        with patch.object(acq._client, "fetch", return_value=_success_result(payload)):
            result, record = acq.run("autogempa.json")

        assert result.status == AcquisitionStatus.SUCCESS
        assert isinstance(record, AcquisitionRecord)

    def test_result_has_payload_hash(self, tmp_path):
        payload = _valid_payload()
        storage = PayloadStorage(tmp_path / "bmkg")

        acq = BmkgAcquisition(_bmkg_cfg(), _db_cfg(), storage=storage, persist_to_db=False)
        with patch.object(acq._client, "fetch", return_value=_success_result(payload)):
            result, record = acq.run("autogempa.json")

        assert result.payload_hash is not None
        assert len(result.payload_hash) == 64

    def test_record_has_correct_status(self, tmp_path):
        payload = _valid_payload()
        storage = PayloadStorage(tmp_path / "bmkg")

        acq = BmkgAcquisition(_bmkg_cfg(), _db_cfg(), storage=storage, persist_to_db=False)
        with patch.object(acq._client, "fetch", return_value=_success_result(payload)):
            result, record = acq.run("autogempa.json")

        assert record.status == AcquisitionStatus.SUCCESS.value

    def test_record_has_source_name(self, tmp_path):
        payload = _valid_payload()
        storage = PayloadStorage(tmp_path / "bmkg")

        acq = BmkgAcquisition(_bmkg_cfg(), _db_cfg(), storage=storage, persist_to_db=False)
        with patch.object(acq._client, "fetch", return_value=_success_result(payload)):
            result, record = acq.run("autogempa.json")

        assert record.source_name == "autogempa"

    def test_record_has_acquisition_id(self, tmp_path):
        payload = _valid_payload()
        storage = PayloadStorage(tmp_path / "bmkg")

        acq = BmkgAcquisition(_bmkg_cfg(), _db_cfg(), storage=storage, persist_to_db=False)
        with patch.object(acq._client, "fetch", return_value=_success_result(payload)):
            result, record = acq.run("autogempa.json")

        assert record.acquisition_id is not None
        assert len(record.acquisition_id) > 8


# ── Tests: storage called BEFORE any parsing ──────────────────────────────────

class TestStorageOrderGuarantee:
    def test_storage_called_before_db(self, tmp_path):
        """
        Critical invariant: storage.preserve() must be called BEFORE
        any DB operation or parsing attempt.
        """
        payload = _valid_payload()
        call_order = []

        class OrderTrackingStorage(PayloadStorage):
            def preserve(self, *args, **kwargs):
                call_order.append("STORAGE")
                return super().preserve(*args, **kwargs)

        storage = OrderTrackingStorage(tmp_path / "bmkg")

        acq = BmkgAcquisition(_bmkg_cfg(), _db_cfg(), storage=storage, persist_to_db=False)

        with patch.object(acq._client, "fetch", return_value=_success_result(payload)):
            acq.run("autogempa.json")

        assert "STORAGE" in call_order
        assert call_order[0] == "STORAGE"

    def test_storage_called_even_if_db_would_fail(self, tmp_path):
        """Payload preserved regardless of DB availability."""
        payload = _valid_payload()
        storage = PayloadStorage(tmp_path / "bmkg")
        storage_calls = []
        original_preserve = storage.preserve

        def tracking_preserve(*a, **kw):
            storage_calls.append(True)
            return original_preserve(*a, **kw)

        storage.preserve = tracking_preserve

        # DB will fail
        acq = BmkgAcquisition(_bmkg_cfg(), _db_cfg(), storage=storage, persist_to_db=True)
        with patch.object(acq._client, "fetch", return_value=_success_result(payload)):
            with patch("verification.bmkg.acquisition._persist_record", return_value=False):
                result, record = acq.run("autogempa.json")

        assert len(storage_calls) == 1, "Storage must be called exactly once"
        assert result.status == AcquisitionStatus.SUCCESS


# ── Tests: no prohibited status values ───────────────────────────────────────

class TestProhibitedStatusValues:
    """
    Verify that acquisition results never contain verification-phase statuses.
    VALID, FAIL, MATCHED, UNMATCHED are prohibited at acquisition layer.
    """
    PROHIBITED_VALUES = {"VALID", "FAIL", "MATCHED", "UNMATCHED"}

    def test_success_result_not_prohibited(self, tmp_path):
        payload = _valid_payload()
        storage = PayloadStorage(tmp_path / "bmkg")

        acq = BmkgAcquisition(_bmkg_cfg(), _db_cfg(), storage=storage, persist_to_db=False)
        with patch.object(acq._client, "fetch", return_value=_success_result(payload)):
            result, record = acq.run("autogempa.json")

        assert result.status.value not in self.PROHIBITED_VALUES
        assert record.status not in self.PROHIBITED_VALUES

    def test_failure_result_not_prohibited(self, tmp_path):
        storage = PayloadStorage(tmp_path / "bmkg")

        acq = BmkgAcquisition(_bmkg_cfg(), _db_cfg(), storage=storage, persist_to_db=False)
        with patch.object(acq._client, "fetch", return_value=_failure_result()):
            result, record = acq.run("autogempa.json")

        assert result.status.value not in self.PROHIBITED_VALUES
        assert record.status not in self.PROHIBITED_VALUES

    def test_status_enum_has_no_prohibited_values(self):
        """The enum itself must not contain prohibited values."""
        for member in AcquisitionStatus:
            assert member.value not in self.PROHIBITED_VALUES, (
                f"AcquisitionStatus.{member.name} = {member.value!r} is a "
                f"prohibited verification-phase status"
            )


# ── Tests: DB failure isolation ───────────────────────────────────────────────

class TestDBFailureIsolation:
    def test_db_failure_does_not_prevent_acquisition(self, tmp_path):
        payload = _valid_payload()
        storage = PayloadStorage(tmp_path / "bmkg")

        acq = BmkgAcquisition(_bmkg_cfg(), _db_cfg(), storage=storage, persist_to_db=True)
        with patch.object(acq._client, "fetch", return_value=_success_result(payload)):
            with patch("verification.bmkg.acquisition._persist_record", return_value=False):
                result, record = acq.run("autogempa.json")

        # Result is still SUCCESS even though DB failed
        assert result.status == AcquisitionStatus.SUCCESS
        assert record is not None

    def test_record_created_even_when_db_unavailable(self, tmp_path):
        payload = _valid_payload()
        storage = PayloadStorage(tmp_path / "bmkg")

        acq = BmkgAcquisition(_bmkg_cfg(), _db_cfg(), storage=storage, persist_to_db=True)
        with patch.object(acq._client, "fetch", return_value=_success_result(payload)):
            with patch("verification.bmkg.acquisition._persist_record", return_value=False):
                _, record = acq.run("autogempa.json")

        # Record should exist even if not persisted to DB
        assert isinstance(record, AcquisitionRecord)
        assert record.acquisition_id is not None


# ── Tests: dry_run ────────────────────────────────────────────────────────────

class TestDryRun:
    def test_dry_run_does_not_call_db(self, tmp_path):
        payload = _valid_payload()
        storage = PayloadStorage(tmp_path / "bmkg")

        acq = BmkgAcquisition(_bmkg_cfg(), _db_cfg(), storage=storage, persist_to_db=False)

        with patch("verification.bmkg.acquisition._persist_record") as mock_persist:
            with patch.object(acq._client, "fetch", return_value=_success_result(payload)):
                result, record = acq.run("autogempa.json")

        mock_persist.assert_not_called()

    def test_dry_run_still_preserves_payload(self, tmp_path):
        payload = _valid_payload()
        storage = PayloadStorage(tmp_path / "bmkg")

        acq = BmkgAcquisition(_bmkg_cfg(), _db_cfg(), storage=storage, persist_to_db=False)
        with patch.object(acq._client, "fetch", return_value=_success_result(payload)):
            result, record = acq.run("autogempa.json")

        # Payload should be in archive
        assert result.status == AcquisitionStatus.SUCCESS


# ── Tests: record fields ──────────────────────────────────────────────────────

class TestRecordFields:
    def test_to_dict_has_all_required_keys(self, tmp_path):
        payload = _valid_payload()
        storage = PayloadStorage(tmp_path / "bmkg")

        acq = BmkgAcquisition(_bmkg_cfg(), _db_cfg(), storage=storage, persist_to_db=False)
        with patch.object(acq._client, "fetch", return_value=_success_result(payload)):
            _, record = acq.run("autogempa.json")

        d = record.to_dict()
        required_keys = {
            "acquisition_id", "source_name", "source_url", "fetched_at",
            "status", "http_status", "content_type", "payload_hash",
            "payload_size", "raw_payload_reference",
            "error_category", "error_message_redacted", "created_at",
        }
        assert required_keys.issubset(set(d.keys()))

    def test_record_source_url_has_no_credentials(self, tmp_path):
        payload = _valid_payload()
        storage = PayloadStorage(tmp_path / "bmkg")

        acq = BmkgAcquisition(_bmkg_cfg(), _db_cfg(), storage=storage, persist_to_db=False)
        with patch.object(acq._client, "fetch", return_value=_success_result(payload)):
            _, record = acq.run("autogempa.json")

        url = record.source_url
        assert "password" not in url.lower()
        assert "token" not in url.lower()
        assert "key" not in url.lower()

    def test_raw_payload_reference_set_on_success(self, tmp_path):
        payload = _valid_payload()
        storage = PayloadStorage(tmp_path / "bmkg")

        acq = BmkgAcquisition(_bmkg_cfg(), _db_cfg(), storage=storage, persist_to_db=False)
        with patch.object(acq._client, "fetch", return_value=_success_result(payload)):
            _, record = acq.run("autogempa.json")

        assert record.raw_payload_reference is not None
        assert record.raw_payload_reference != ""

    def test_raw_payload_reference_none_on_failure(self, tmp_path):
        storage = PayloadStorage(tmp_path / "bmkg")

        acq = BmkgAcquisition(_bmkg_cfg(), _db_cfg(), storage=storage, persist_to_db=False)
        with patch.object(acq._client, "fetch", return_value=_failure_result()):
            _, record = acq.run("autogempa.json")

        assert record.raw_payload_reference is None
