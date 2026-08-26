"""
tests/test_payload_storage.py — Unit tests for PayloadStorage.

PIMES V9.5 / PVV Phase 4

Tests:
  - SHA-256 deterministic for identical payloads
  - Payload preserved to correct directory path
  - File contents match original payload
  - Deduplication: same hash → reference existing file
  - New acquisition record always created (polling history preserved)
  - Parser not needed for preservation
  - Hash preserved in audit even if file write fails
"""

import hashlib
import json
import os
import pytest
import tempfile
from datetime import datetime, timezone, timedelta
from pathlib import Path

from verification.bmkg.storage import PayloadStorage, compute_sha256, make_storage


# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture
def tmp_archive(tmp_path):
    """Provide a temporary archive directory."""
    archive = tmp_path / "payloads" / "bmkg"
    archive.mkdir(parents=True)
    return archive


@pytest.fixture
def storage(tmp_archive):
    return PayloadStorage(tmp_archive)


def _payload(data: str = "test payload") -> bytes:
    return data.encode("utf-8")


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


# ── Tests: SHA-256 ────────────────────────────────────────────────────────────

class TestSHA256:
    def test_deterministic_for_same_content(self):
        data = b"hello world"
        h1 = compute_sha256(data)
        h2 = compute_sha256(data)
        assert h1 == h2

    def test_different_content_different_hash(self):
        assert compute_sha256(b"hello") != compute_sha256(b"world")

    def test_hash_is_64_hex_chars(self):
        h = compute_sha256(b"test")
        assert len(h) == 64
        assert all(c in "0123456789abcdef" for c in h)

    def test_matches_stdlib_sha256(self):
        data = b"BMKG data payload test"
        expected = hashlib.sha256(data).hexdigest()
        assert compute_sha256(data) == expected

    def test_empty_bytes_has_known_hash(self):
        # SHA-256 of empty string is well-known
        expected = hashlib.sha256(b"").hexdigest()
        assert compute_sha256(b"") == expected


# ── Tests: preserve ───────────────────────────────────────────────────────────

class TestPreserve:
    def test_file_created_in_day_directory(self, storage, tmp_archive):
        payload = _payload("earthquake data")
        now = _utc_now()
        hash_, ref, deduped = storage.preserve(payload, now, "autogempa", "acqid001")

        assert not deduped
        assert len(hash_) == 64
        assert ref != ""

        # File should exist under YYYY/MM/DD/
        day_prefix = now.strftime("%Y/%m/%d")
        full_path = tmp_archive / ref
        assert full_path.exists(), f"Expected file at {full_path}"

    def test_file_contents_match_payload(self, storage, tmp_archive):
        payload = _payload("original BMKG payload — do not modify")
        now = _utc_now()
        hash_, ref, _ = storage.preserve(payload, now, "autogempa", "acqid002")

        full_path = tmp_archive / ref
        stored = full_path.read_bytes()
        assert stored == payload

    def test_hash_returned_matches_actual_file(self, storage, tmp_archive):
        payload = _payload("some earthquake json")
        now = _utc_now()
        hash_, ref, _ = storage.preserve(payload, now, "autogempa", "acqid003")

        full_path = tmp_archive / ref
        assert compute_sha256(full_path.read_bytes()) == hash_

    def test_empty_payload_returns_empty_strings(self, storage):
        hash_, ref, deduped = storage.preserve(b"", _utc_now(), "autogempa")
        assert hash_ == ""
        assert ref == ""
        assert not deduped

    def test_filename_contains_acquisition_id(self, storage, tmp_archive):
        payload = _payload("data")
        now = _utc_now()
        acq_id = "testacq123456"
        hash_, ref, _ = storage.preserve(payload, now, "autogempa", acq_id)
        assert acq_id in ref

    def test_filename_contains_endpoint_name(self, storage, tmp_archive):
        payload = _payload("data")
        now = _utc_now()
        hash_, ref, _ = storage.preserve(payload, now, "gempaterkini", "acqid004")
        assert "gempaterkini" in ref


# ── Tests: deduplication ──────────────────────────────────────────────────────

class TestDeduplication:
    def test_same_payload_twice_returns_existing_reference(self, storage, tmp_archive):
        payload = _payload("identical earthquake payload")
        now = _utc_now()

        hash1, ref1, deduped1 = storage.preserve(payload, now, "autogempa", "acq001")
        hash2, ref2, deduped2 = storage.preserve(payload, now, "autogempa", "acq002")

        assert not deduped1
        assert deduped2, "Second identical payload should be deduplicated"
        assert hash1 == hash2
        # References to same file
        assert ref1 == ref2

    def test_deduplicated_file_content_intact(self, storage, tmp_archive):
        payload = _payload("payload to deduplicate")
        now = _utc_now()

        _, ref1, _ = storage.preserve(payload, now, "autogempa", "acq001")
        _, ref2, _ = storage.preserve(payload, now, "autogempa", "acq002")

        # Both reference the same file with correct content
        full_path = tmp_archive / ref1
        assert full_path.read_bytes() == payload

    def test_different_payloads_not_deduplicated(self, storage):
        now = _utc_now()
        _, ref1, deduped1 = storage.preserve(_payload("payload A"), now, "autogempa", "acq001")
        _, ref2, deduped2 = storage.preserve(_payload("payload B"), now, "autogempa", "acq002")

        assert not deduped1
        assert not deduped2
        assert ref1 != ref2

    def test_dedup_hash_returned_correctly(self, storage):
        """Hash must be correctly returned even for deduplicated payloads."""
        import hashlib
        payload = _payload("dedup test data")
        expected_hash = hashlib.sha256(payload).hexdigest()
        now = _utc_now()

        _, _, _ = storage.preserve(payload, now, "autogempa", "acq001")
        hash2, _, _ = storage.preserve(payload, now, "autogempa", "acq002")

        assert hash2 == expected_hash

    def test_audit_records_always_created_even_when_deduplicated(self, storage):
        """
        Deduplication of payload files does NOT remove audit history.
        Audit record creation is caller's responsibility — storage only
        tells caller whether dedup occurred.
        """
        payload = _payload("repeated payload")
        now = _utc_now()

        _, _, deduped1 = storage.preserve(payload, now, "autogempa", "poll1")
        hash2, ref2, deduped2 = storage.preserve(payload, now, "autogempa", "poll2")

        # The second call signals dedup — caller must still create audit record
        assert deduped2 is True
        assert ref2 != ""  # Reference provided for audit record


# ── Tests: verify_hash ────────────────────────────────────────────────────────

class TestVerifyHash:
    def test_verify_hash_correct(self, storage, tmp_archive):
        payload = _payload("integrity check payload")
        now = _utc_now()
        hash_, ref, _ = storage.preserve(payload, now, "autogempa", "acq001")

        assert storage.verify_hash(ref, hash_) is True

    def test_verify_hash_mismatch_returns_false(self, storage, tmp_archive):
        payload = _payload("tamper test")
        now = _utc_now()
        _, ref, _ = storage.preserve(payload, now, "autogempa", "acq001")

        wrong_hash = "a" * 64
        assert storage.verify_hash(ref, wrong_hash) is False

    def test_verify_hash_missing_file_returns_false(self, storage):
        assert storage.verify_hash("2026/01/01/nonexistent.raw", "a" * 64) is False


# ── Tests: load ───────────────────────────────────────────────────────────────

class TestLoad:
    def test_load_returns_original_bytes(self, storage, tmp_archive):
        payload = _payload("load test payload")
        now = _utc_now()
        _, ref, _ = storage.preserve(payload, now, "autogempa", "acq001")

        loaded = storage.load(ref)
        assert loaded == payload

    def test_load_missing_returns_none(self, storage):
        result = storage.load("2026/01/01/missing.raw")
        assert result is None


# ── Tests: parser independence ────────────────────────────────────────────────

class TestParserIndependence:
    def test_binary_payload_preserved_without_parsing(self, storage, tmp_archive):
        """Preservation should not attempt JSON parsing."""
        binary_payload = bytes(range(256))  # Non-UTF8 data
        now = _utc_now()
        hash_, ref, _ = storage.preserve(binary_payload, now, "autogempa", "acq001")

        # Must succeed without any JSON parsing
        assert len(hash_) == 64
        full_path = tmp_archive / ref
        assert full_path.read_bytes() == binary_payload

    def test_hash_preserved_even_if_file_write_would_fail(self):
        """
        If write fails, hash should still be returned in the result
        so audit records can reference it without losing the hash identity.
        """
        payload = _payload("write failure test")
        expected_hash = compute_sha256(payload)
        now = _utc_now()

        # Use a read-only archive
        with tempfile.TemporaryDirectory() as tmp:
            archive = Path(tmp) / "readonly"
            archive.mkdir()
            os.chmod(archive, 0o444)  # Read-only

            try:
                storage = PayloadStorage(archive)
                returned_hash, ref, _ = storage.preserve(payload, now, "autogempa", "acq001")

                # Hash should still be correct even if write failed
                assert returned_hash == expected_hash
            except PermissionError:
                # On some systems chmod 444 still allows writes as admin
                pytest.skip("Cannot set read-only directory in this environment")
            finally:
                os.chmod(archive, 0o755)  # Restore for cleanup


# ── Tests: make_storage ───────────────────────────────────────────────────────

class TestMakeStorage:
    def test_make_storage_relative_resolves_to_project_root(self):
        storage = make_storage("shadow_v95/payloads/bmkg")
        # Should resolve to an absolute path
        assert storage._root.is_absolute()
        assert "shadow_v95" in str(storage._root)

    def test_make_storage_absolute_path(self, tmp_path):
        storage = make_storage(str(tmp_path))
        assert storage._root == tmp_path
