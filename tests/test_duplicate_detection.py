"""
tests/test_duplicate_detection.py — Duplicate payload handling tests.

PIMES V9.5 / PVV Phase 4

Tests:
  - Same payload fetched twice → 2 audit records, 1 payload file
  - Both polling attempts are auditable
  - payload_hash is identical for identical payloads
  - Different hash → separate files
  - Dedup state correctly reported
  - Dedup across multiple calls in same day directory
"""

import hashlib
import json
import pytest
from datetime import datetime, timezone, timedelta
from pathlib import Path
from unittest.mock import patch

from verification.bmkg.models import AcquisitionStatus, AcquisitionResult
from verification.bmkg.storage import PayloadStorage, compute_sha256
from verification.bmkg.acquisition import BmkgAcquisition
from verification.config import BmkgConfig, DatabaseConfig


# ── Fixtures ──────────────────────────────────────────────────────────────────

def _cfg() -> BmkgConfig:
    return BmkgConfig(
        enabled=True,
        base_url="https://data.bmkg.go.id/DataMKG/TEWS",
        timeout_seconds=5,
        max_retries=0,
        retry_backoff_seconds=0.0,
    )


def _db() -> DatabaseConfig:
    return DatabaseConfig(host="localhost", port=5432, dbname="test",
                          user="u", password="p")


def _payload_v1() -> bytes:
    """Simulate BMKG autogempa payload — same event fetched twice."""
    return json.dumps({
        "Infogempa": {
            "gempa": {
                "Tanggal": "26 Agu 2026",
                "Jam": "00:59:13 WIB",
                "DateTime": "2026-08-25T17:59:13+00:00",
                "Coordinates": "-1.15,120.08",
                "Magnitude": "3.5",
                "Kedalaman": "5 km",
                "Wilayah": "34 km timur laut Sigi",
                "Potensi": "Gempa ini dirasakan",
                "Dirasakan": "III Sigi",
                "Shakemap": "20260826005913.mmi.jpg",
            }
        }
    }).encode("utf-8")


def _payload_v2() -> bytes:
    """Different BMKG payload — new event."""
    return json.dumps({
        "Infogempa": {
            "gempa": {
                "Tanggal": "26 Agu 2026",
                "Jam": "16:15:02 WIB",
                "DateTime": "2026-08-26T09:15:02+00:00",
                "Coordinates": "3.44,124.53",
                "Magnitude": "5.1",
                "Kedalaman": "295 km",
                "Wilayah": "108 km BaratDaya TAHUNA",
                "Potensi": "Tidak berpotensi tsunami",
                "Shakemap": "20260826161502.mmi.jpg",
            }
        }
    }).encode("utf-8")


def _make_result(payload: bytes, endpoint: str = "autogempa") -> AcquisitionResult:
    return AcquisitionResult(
        status=AcquisitionStatus.SUCCESS,
        endpoint_name=endpoint,
        source_url=f"https://data.bmkg.go.id/DataMKG/TEWS/{endpoint}.json",
        fetched_at=datetime.now(timezone.utc),
        http_status=200,
        content_type="application/json",
        payload=payload,
        payload_hash=compute_sha256(payload),
        payload_size=len(payload),
    )


# ── Tests: same payload twice → 2 audit records, 1 file ─────────────────────

class TestDuplicatePayloadHandling:
    def test_same_payload_produces_one_file(self, tmp_path):
        """
        When the same payload is fetched twice (no new earthquake occurred),
        only ONE file should be stored. The second call gets a reference to
        the existing file.
        """
        payload = _payload_v1()
        storage = PayloadStorage(tmp_path / "bmkg")
        now = datetime.now(timezone.utc)

        hash1, ref1, deduped1 = storage.preserve(payload, now, "autogempa", "poll001")
        hash2, ref2, deduped2 = storage.preserve(payload, now, "autogempa", "poll002")

        assert not deduped1
        assert deduped2

        # Same hash
        assert hash1 == hash2

        # Same file reference — 1 file total
        assert ref1 == ref2

        # Only 1 file in directory
        day_dir = tmp_path / "bmkg" / now.strftime("%Y/%m/%d")
        raw_files = list(day_dir.glob("*.raw"))
        assert len(raw_files) == 1, f"Expected 1 file, found {len(raw_files)}"

    def test_both_polls_have_unique_acquisition_ids(self, tmp_path):
        """
        Each polling attempt must produce a unique acquisition_id,
        even when the payload is deduplicated.
        """
        payload = _payload_v1()
        storage = PayloadStorage(tmp_path / "bmkg")
        now = datetime.now(timezone.utc)

        acq = BmkgAcquisition(_cfg(), _db(), storage=storage, persist_to_db=False)

        with patch.object(acq._client, "fetch", return_value=_make_result(payload)):
            _, record1 = acq.run("autogempa.json")

        with patch.object(acq._client, "fetch", return_value=_make_result(payload)):
            _, record2 = acq.run("autogempa.json")

        assert record1.acquisition_id != record2.acquisition_id, (
            "Each polling attempt must have a unique acquisition_id"
        )

    def test_both_records_have_same_hash(self, tmp_path):
        """
        Both audit records must reference the same payload hash.
        """
        payload = _payload_v1()
        storage = PayloadStorage(tmp_path / "bmkg")
        acq = BmkgAcquisition(_cfg(), _db(), storage=storage, persist_to_db=False)

        with patch.object(acq._client, "fetch", return_value=_make_result(payload)):
            _, record1 = acq.run("autogempa.json")

        with patch.object(acq._client, "fetch", return_value=_make_result(payload)):
            _, record2 = acq.run("autogempa.json")

        assert record1.payload_hash == record2.payload_hash == compute_sha256(payload)

    def test_both_records_retrievable_via_same_reference(self, tmp_path):
        """
        Both audit records point to the same payload file.
        The payload can be retrieved by either record's reference.
        """
        payload = _payload_v1()
        storage = PayloadStorage(tmp_path / "bmkg")
        acq = BmkgAcquisition(_cfg(), _db(), storage=storage, persist_to_db=False)

        with patch.object(acq._client, "fetch", return_value=_make_result(payload)):
            _, record1 = acq.run("autogempa.json")

        with patch.object(acq._client, "fetch", return_value=_make_result(payload)):
            _, record2 = acq.run("autogempa.json")

        # Both records reference same file — loading via either ref returns same payload
        loaded1 = storage.load(record1.raw_payload_reference)
        loaded2 = storage.load(record2.raw_payload_reference)

        assert loaded1 == payload
        assert loaded2 == payload
        assert loaded1 == loaded2

    def test_polling_history_never_erased(self, tmp_path):
        """
        Even when payload is deduplicated, the polling event itself
        must be recorded. The audit record creation is the caller's
        responsibility — this test verifies the storage layer's
        contract: it always returns a result, never silently discards.
        """
        payload = _payload_v1()
        storage = PayloadStorage(tmp_path / "bmkg")
        now = datetime.now(timezone.utc)

        results = []
        for poll_id in ["poll001", "poll002", "poll003"]:
            h, ref, deduped = storage.preserve(payload, now, "autogempa", poll_id)
            results.append({"hash": h, "ref": ref, "deduped": deduped})

        # All should return a hash (not empty)
        for r in results:
            assert len(r["hash"]) == 64, "Hash must be returned for all polls"

        # 2nd and 3rd should be deduplicated
        assert not results[0]["deduped"]
        assert results[1]["deduped"]
        assert results[2]["deduped"]


# ── Tests: different payloads not deduplicated ────────────────────────────────

class TestDifferentPayloads:
    def test_different_payloads_produce_separate_files(self, tmp_path):
        payload_a = _payload_v1()
        payload_b = _payload_v2()
        storage = PayloadStorage(tmp_path / "bmkg")
        now = datetime.now(timezone.utc)

        hash_a, ref_a, deduped_a = storage.preserve(payload_a, now, "autogempa", "poll001")
        hash_b, ref_b, deduped_b = storage.preserve(payload_b, now, "autogempa", "poll002")

        assert hash_a != hash_b
        assert ref_a != ref_b
        assert not deduped_a
        assert not deduped_b

        # 2 files in directory
        day_dir = tmp_path / "bmkg" / now.strftime("%Y/%m/%d")
        raw_files = list(day_dir.glob("*.raw"))
        assert len(raw_files) == 2

    def test_different_payloads_correct_content(self, tmp_path):
        payload_a = _payload_v1()
        payload_b = _payload_v2()
        storage = PayloadStorage(tmp_path / "bmkg")
        now = datetime.now(timezone.utc)

        _, ref_a, _ = storage.preserve(payload_a, now, "autogempa", "poll001")
        _, ref_b, _ = storage.preserve(payload_b, now, "autogempa", "poll002")

        loaded_a = storage.load(ref_a)
        loaded_b = storage.load(ref_b)

        assert loaded_a == payload_a
        assert loaded_b == payload_b
        assert loaded_a != loaded_b


# ── Tests: cross-endpoint deduplication ──────────────────────────────────────

class TestCrossEndpointDedup:
    def test_same_hash_different_endpoints_same_day(self, tmp_path):
        """
        If the same bytes appear from two different endpoints on the
        same day, dedup fires (hash-based, not endpoint-based).
        In practice this won't happen — different endpoints always differ.
        """
        payload = _payload_v1()
        storage = PayloadStorage(tmp_path / "bmkg")
        now = datetime.now(timezone.utc)

        _, ref_a, deduped_a = storage.preserve(payload, now, "autogempa", "poll001")
        _, ref_b, deduped_b = storage.preserve(payload, now, "gempaterkini", "poll002")

        # Second preserve finds the same hash in the same day directory
        assert not deduped_a
        assert deduped_b  # Same bytes → deduplicated


# ── Tests: hash identity ──────────────────────────────────────────────────────

class TestHashIdentity:
    def test_hash_is_sha256_of_raw_bytes(self):
        payload = _payload_v1()
        expected = hashlib.sha256(payload).hexdigest()
        actual = compute_sha256(payload)
        assert actual == expected

    def test_whitespace_difference_changes_hash(self):
        p1 = b'{"a": 1}'
        p2 = b'{"a":1}'  # No space after colon
        assert compute_sha256(p1) != compute_sha256(p2)

    def test_encoding_difference_changes_hash(self):
        text = "Sigi"
        p1 = text.encode("utf-8")
        p2 = text.encode("utf-16")
        assert compute_sha256(p1) != compute_sha256(p2)
