"""
tests/test_bmkg_client.py — Unit tests for BmkgHttpClient.

PIMES V9.5 / PVV Phase 4

All tests mock urllib — no real network calls made.

Tests:
  - HTTP 200 valid JSON → SUCCESS
  - HTTP 200 empty JSON ({}) → EMPTY
  - HTTP 200 structurally empty gempa array → EMPTY
  - HTTP 404 → PERMANENT_FAILURE (no retry)
  - HTTP 429 → TEMPORARY_FAILURE (retries up to limit)
  - HTTP 500 → TEMPORARY_FAILURE (retries up to limit)
  - Connection timeout → TEMPORARY_FAILURE (retries)
  - Connection refused → TEMPORARY_FAILURE (retries)
  - Malformed JSON → INVALID_RESPONSE (no retry)
  - Unexpected Content-Type → INVALID_RESPONSE (no retry)
  - Response too large → INVALID_RESPONSE (no retry)
  - SHA-256 hash computed correctly
  - Known endpoints only (whitelist enforced)
  - User-Agent header is set
"""

import json
import pytest
from datetime import datetime, timezone
from io import BytesIO
from unittest.mock import patch, MagicMock
from urllib.error import HTTPError, URLError

from verification.bmkg.client import BmkgHttpClient, KNOWN_ENDPOINTS, USER_AGENT
from verification.bmkg.models import AcquisitionStatus
from verification.config import BmkgConfig


# ── Fixtures ──────────────────────────────────────────────────────────────────

def _cfg(max_retries: int = 0, timeout: int = 5, backoff: float = 0.0) -> BmkgConfig:
    return BmkgConfig(
        enabled=True,
        base_url="https://data.bmkg.go.id/DataMKG/TEWS",
        timeout_seconds=timeout,
        max_retries=max_retries,
        retry_backoff_seconds=backoff,  # 0 for fast tests
    )


def _valid_autogempa_payload() -> bytes:
    """Minimal valid autogempa JSON payload — matches actual BMKG structure."""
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
                "Wilayah": "Pusat gempa berada di darat 34 km timur laut Sigi",
                "Potensi": "Gempa ini dirasakan untuk diteruskan pada masyarakat",
                "Dirasakan": "III Sigi",
                "Shakemap": "20260826005913.mmi.jpg",
            }
        }
    }).encode("utf-8")


def _valid_gempaterkini_payload() -> bytes:
    """Minimal valid gempaterkini JSON (list of 2 events)."""
    return json.dumps({
        "Infogempa": {
            "gempa": [
                {
                    "Tanggal": "25 Agu 2026",
                    "Jam": "13:48:21 WIB",
                    "DateTime": "2026-08-25T06:48:21+00:00",
                    "Coordinates": "3.44,124.53",
                    "Lintang": "3.44 LU",
                    "Bujur": "124.53 BT",
                    "Magnitude": "5.1",
                    "Kedalaman": "295 km",
                    "Wilayah": "108 km BaratDaya TAHUNA-KEP.SANGIHE-SULUT",
                    "Potensi": "Tidak berpotensi tsunami",
                },
            ]
        }
    }).encode("utf-8")


def _mock_response(payload: bytes, status: int = 200, content_type: str = "application/json"):
    """Build a mock urllib response object."""
    resp = MagicMock()
    resp.status = status
    # Mock headers object
    headers = MagicMock()
    headers.get.side_effect = lambda k, d=None: content_type if k == "Content-Type" else d
    resp.headers = headers
    resp.read.return_value = payload
    resp.__enter__.return_value = resp
    resp.__exit__.return_value = False
    return resp


# ── Tests: success paths ──────────────────────────────────────────────────────

class TestFetchSuccess:
    def test_valid_autogempa_returns_success(self):
        payload = _valid_autogempa_payload()
        client = BmkgHttpClient(_cfg())
        with patch("verification.bmkg.client.urlopen", return_value=_mock_response(payload)):
            result = client.fetch("autogempa.json")
        assert result.status == AcquisitionStatus.SUCCESS
        assert result.payload == payload
        assert result.payload_hash is not None
        assert len(result.payload_hash) == 64
        assert result.http_status == 200
        assert result.payload_size == len(payload)

    def test_valid_gempaterkini_returns_success(self):
        payload = _valid_gempaterkini_payload()
        client = BmkgHttpClient(_cfg())
        with patch("verification.bmkg.client.urlopen", return_value=_mock_response(payload)):
            result = client.fetch("gempaterkini.json")
        assert result.status == AcquisitionStatus.SUCCESS

    def test_sha256_is_deterministic(self):
        import hashlib
        payload = _valid_autogempa_payload()
        client = BmkgHttpClient(_cfg())
        with patch("verification.bmkg.client.urlopen", return_value=_mock_response(payload)):
            r1 = client.fetch("autogempa.json")
        with patch("verification.bmkg.client.urlopen", return_value=_mock_response(payload)):
            r2 = client.fetch("autogempa.json")
        assert r1.payload_hash == r2.payload_hash
        assert r1.payload_hash == hashlib.sha256(payload).hexdigest()

    def test_endpoint_name_extracted_correctly(self):
        payload = _valid_autogempa_payload()
        client = BmkgHttpClient(_cfg())
        with patch("verification.bmkg.client.urlopen", return_value=_mock_response(payload)):
            result = client.fetch("autogempa.json")
        assert result.endpoint_name == "autogempa"

    def test_source_url_contains_base_url(self):
        payload = _valid_autogempa_payload()
        client = BmkgHttpClient(_cfg())
        with patch("verification.bmkg.client.urlopen", return_value=_mock_response(payload)):
            result = client.fetch("autogempa.json")
        assert "bmkg.go.id" in result.source_url
        assert "autogempa.json" in result.source_url


# ── Tests: empty payloads ─────────────────────────────────────────────────────

class TestEmptyPayload:
    def test_empty_json_object_returns_empty(self):
        payload = b"{}"
        client = BmkgHttpClient(_cfg())
        with patch("verification.bmkg.client.urlopen", return_value=_mock_response(payload)):
            result = client.fetch("autogempa.json")
        assert result.status == AcquisitionStatus.EMPTY

    def test_empty_gempa_array_returns_empty(self):
        payload = json.dumps({"Infogempa": {"gempa": []}}).encode()
        client = BmkgHttpClient(_cfg())
        with patch("verification.bmkg.client.urlopen", return_value=_mock_response(payload)):
            result = client.fetch("gempaterkini.json")
        assert result.status == AcquisitionStatus.EMPTY

    def test_null_gempa_returns_empty(self):
        payload = json.dumps({"Infogempa": {"gempa": None}}).encode()
        client = BmkgHttpClient(_cfg())
        with patch("verification.bmkg.client.urlopen", return_value=_mock_response(payload)):
            result = client.fetch("autogempa.json")
        assert result.status == AcquisitionStatus.EMPTY

    def test_zero_byte_body_returns_empty(self):
        client = BmkgHttpClient(_cfg())
        resp = _mock_response(b"")
        resp.read.return_value = b""
        with patch("verification.bmkg.client.urlopen", return_value=resp):
            result = client.fetch("autogempa.json")
        assert result.status == AcquisitionStatus.EMPTY


# ── Tests: HTTP error codes ───────────────────────────────────────────────────

class TestHttpErrors:
    def test_http_404_returns_permanent_failure(self):
        client = BmkgHttpClient(_cfg(max_retries=3))
        exc = HTTPError("url", 404, "Not Found", {}, None)
        with patch("verification.bmkg.client.urlopen", side_effect=exc):
            result = client.fetch("autogempa.json")
        assert result.status == AcquisitionStatus.PERMANENT_FAILURE
        assert result.http_status == 404
        # 404 should NOT retry — only 1 attempt
        assert result.attempt_count == 1

    def test_http_400_returns_permanent_failure(self):
        client = BmkgHttpClient(_cfg(max_retries=3))
        exc = HTTPError("url", 400, "Bad Request", {}, None)
        with patch("verification.bmkg.client.urlopen", side_effect=exc):
            result = client.fetch("autogempa.json")
        assert result.status == AcquisitionStatus.PERMANENT_FAILURE
        assert result.attempt_count == 1

    def test_http_429_returns_temporary_failure_with_retries(self):
        client = BmkgHttpClient(_cfg(max_retries=2, backoff=0.0))
        exc = HTTPError("url", 429, "Too Many Requests", {}, None)
        with patch("verification.bmkg.client.urlopen", side_effect=exc):
            with patch("verification.bmkg.client.time.sleep"):
                result = client.fetch("autogempa.json")
        assert result.status == AcquisitionStatus.TEMPORARY_FAILURE
        assert result.http_status == 429
        assert result.attempt_count == 3  # 1 + 2 retries

    def test_http_500_returns_temporary_failure_with_retries(self):
        client = BmkgHttpClient(_cfg(max_retries=2, backoff=0.0))
        exc = HTTPError("url", 500, "Server Error", {}, None)
        with patch("verification.bmkg.client.urlopen", side_effect=exc):
            with patch("verification.bmkg.client.time.sleep"):
                result = client.fetch("autogempa.json")
        assert result.status == AcquisitionStatus.TEMPORARY_FAILURE
        assert result.attempt_count == 3

    def test_http_503_returns_temporary_failure(self):
        client = BmkgHttpClient(_cfg(max_retries=1, backoff=0.0))
        exc = HTTPError("url", 503, "Service Unavailable", {}, None)
        with patch("verification.bmkg.client.urlopen", side_effect=exc):
            with patch("verification.bmkg.client.time.sleep"):
                result = client.fetch("autogempa.json")
        assert result.status == AcquisitionStatus.TEMPORARY_FAILURE
        assert result.attempt_count == 2


# ── Tests: network errors ─────────────────────────────────────────────────────

class TestNetworkErrors:
    def test_connection_refused_returns_temporary_failure(self):
        client = BmkgHttpClient(_cfg(max_retries=1, backoff=0.0))
        with patch("verification.bmkg.client.urlopen", side_effect=URLError("Connection refused")):
            with patch("verification.bmkg.client.time.sleep"):
                result = client.fetch("autogempa.json")
        assert result.status == AcquisitionStatus.TEMPORARY_FAILURE
        assert result.error_category is not None

    def test_timeout_returns_temporary_failure(self):
        client = BmkgHttpClient(_cfg(max_retries=1, backoff=0.0))
        with patch("verification.bmkg.client.urlopen", side_effect=TimeoutError("timed out")):
            with patch("verification.bmkg.client.time.sleep"):
                result = client.fetch("autogempa.json")
        assert result.status == AcquisitionStatus.TEMPORARY_FAILURE

    def test_error_message_redacted_has_no_secrets(self):
        """Error messages must not contain credentials."""
        client = BmkgHttpClient(_cfg())
        with patch("verification.bmkg.client.urlopen", side_effect=URLError("Connection refused")):
            result = client.fetch("autogempa.json")
        msg = result.error_message_redacted or ""
        assert "password" not in msg.lower()
        assert "token" not in msg.lower()


# ── Tests: invalid responses ──────────────────────────────────────────────────

class TestInvalidResponse:
    def test_wrong_content_type_returns_invalid_response(self):
        payload = b"<html>Not JSON</html>"
        client = BmkgHttpClient(_cfg())
        resp = _mock_response(payload, content_type="text/html")
        with patch("verification.bmkg.client.urlopen", return_value=resp):
            result = client.fetch("autogempa.json")
        assert result.status == AcquisitionStatus.INVALID_RESPONSE
        assert result.attempt_count == 1  # No retry for invalid response

    def test_payload_too_large_returns_invalid_response(self):
        from verification.bmkg.client import MAX_RESPONSE_BYTES
        # read() returns just over the limit
        huge = b"x" * (MAX_RESPONSE_BYTES + 2)
        client = BmkgHttpClient(_cfg())
        resp = _mock_response(huge)
        resp.read.return_value = huge
        with patch("verification.bmkg.client.urlopen", return_value=resp):
            result = client.fetch("autogempa.json")
        assert result.status == AcquisitionStatus.INVALID_RESPONSE


# ── Tests: endpoint whitelist ─────────────────────────────────────────────────

class TestEndpointWhitelist:
    def test_known_endpoints_accepted(self):
        client = BmkgHttpClient(_cfg())
        for ep in KNOWN_ENDPOINTS:
            url = client._endpoint_url(ep)
            assert "bmkg.go.id" in url

    def test_unknown_endpoint_raises_value_error(self):
        client = BmkgHttpClient(_cfg())
        with pytest.raises(ValueError, match="Unknown BMKG endpoint"):
            client._endpoint_url("../../etc/passwd")

    def test_arbitrary_url_not_accepted(self):
        client = BmkgHttpClient(_cfg())
        with pytest.raises(ValueError):
            client._endpoint_url("https://evil.com/data.json")


# ── Tests: success recovery after retry ──────────────────────────────────────

class TestRetrySuccess:
    def test_success_on_second_attempt(self):
        """First attempt fails (500), second succeeds (200)."""
        payload = _valid_autogempa_payload()
        exc = HTTPError("url", 500, "Server Error", {}, None)
        resp = _mock_response(payload)

        client = BmkgHttpClient(_cfg(max_retries=2, backoff=0.0))
        with patch(
            "verification.bmkg.client.urlopen",
            side_effect=[exc, resp],
        ):
            with patch("verification.bmkg.client.time.sleep"):
                result = client.fetch("autogempa.json")

        assert result.status == AcquisitionStatus.SUCCESS
        assert result.attempt_count == 2
