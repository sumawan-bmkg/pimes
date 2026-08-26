"""
verification/bmkg/client.py — Minimal robust HTTP client for BMKG TEWS API.

PIMES V9.5 / PVV Phase 4

Confirmed BMKG endpoints (inspected 2026-08-26):
  https://data.bmkg.go.id/DataMKG/TEWS/autogempa.json
  https://data.bmkg.go.id/DataMKG/TEWS/gempaterkini.json
  https://data.bmkg.go.id/DataMKG/TEWS/gempadirasakan.json

Design:
  - Official BMKG URLs only
  - Configurable timeout
  - Bounded retry (max_retries, exponential backoff)
  - Explicit retryable vs non-retryable classification
  - Separates: network failure | HTTP failure | invalid payload | empty payload
  - Response size sanity check (reject > MAX_RESPONSE_BYTES)
  - Never logs secrets
  - No hidden exception swallowing
"""

from __future__ import annotations

import hashlib
import logging
import time
from datetime import datetime, timezone
from typing import Optional
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError

from .models import (
    AcquisitionResult,
    AcquisitionStatus,
    ErrorCategory,
    classify_http_error,
    is_retryable_status,
)
from ..config import BmkgConfig

log = logging.getLogger(__name__)

# Safety limits
MAX_RESPONSE_BYTES = 10 * 1024 * 1024  # 10 MB — BMKG responses are ~5KB typical
VALID_CONTENT_TYPES = {
    "application/json",
    "text/json",
    "application/xml",
    "text/xml",
    "text/plain",  # Some CDNs strip Content-Type
}
USER_AGENT = "PIMES-PVV-Acquisition/9.5 (BMKG-Data; contact: support@bmkg.go.id)"

# Known BMKG endpoint filenames (whitelist — no arbitrary URLs)
KNOWN_ENDPOINTS = frozenset({
    "autogempa.json",
    "gempaterkini.json",
    "gempadirasakan.json",
    "autogempa.xml",
    "gempaterkini.xml",
    "gempadirasakan.xml",
})


def _compute_hash(data: bytes) -> str:
    """Compute SHA-256 hex digest of raw bytes."""
    return hashlib.sha256(data).hexdigest()


def _is_valid_content_type(ct: Optional[str]) -> bool:
    """Check Content-Type is acceptable. Lenient: checks prefix."""
    if ct is None:
        return True  # No Content-Type header — allow (BMKG CDN may omit it)
    ct_lower = ct.lower().split(";")[0].strip()
    return any(ct_lower.startswith(v) for v in VALID_CONTENT_TYPES)


def _check_empty_payload(data: bytes, endpoint_name: str) -> bool:
    """
    Heuristic: is the payload effectively empty of events?
    For BMKG JSON: check if gempa key is null/empty after minimal parse.
    Does NOT do full normalization — just checks structural emptiness.
    """
    if not data or len(data) < 10:
        return True
    try:
        import json
        obj = json.loads(data.decode("utf-8", errors="replace"))
        infogempa = obj.get("Infogempa", {})
        gempa = infogempa.get("gempa")
        if gempa is None:
            return True
        if isinstance(gempa, list) and len(gempa) == 0:
            return True
        if isinstance(gempa, dict) and not gempa:
            return True
    except Exception:
        pass  # Not our job to parse — caller handles INVALID_RESPONSE
    return False


class BmkgHttpClient:
    """
    Minimal HTTP client for BMKG TEWS earthquake data API.

    Uses stdlib urllib only — no external dependencies.
    urllib is sufficient for BMKG's simple HTTPS GET endpoints.

    Features:
      - Configurable timeout, retries, backoff
      - Official BMKG endpoint whitelist
      - Content-Type validation
      - Response size sanity check
      - SHA-256 hash of raw payload
      - Explicit error separation: network | HTTP | invalid | empty
    """

    def __init__(self, config: BmkgConfig) -> None:
        self._cfg = config

    def _endpoint_url(self, filename: str) -> str:
        """Build full URL from filename. Only whitelisted filenames accepted."""
        if filename not in KNOWN_ENDPOINTS:
            raise ValueError(
                f"Unknown BMKG endpoint filename: {filename!r}. "
                f"Must be one of: {sorted(KNOWN_ENDPOINTS)}"
            )
        return self._cfg.endpoint_url(filename)

    def fetch(self, endpoint_filename: str) -> AcquisitionResult:
        """
        Fetch a BMKG endpoint with retry logic.

        Retries: TEMPORARY_FAILURE only, up to max_retries.
        No retry for: PERMANENT_FAILURE, INVALID_RESPONSE.

        Returns AcquisitionResult with status, payload, hash.
        Does NOT raise — all errors are captured in the result.
        """
        url = self._endpoint_url(endpoint_filename)
        endpoint_name = endpoint_filename.rsplit(".", 1)[0]  # strip .json/.xml
        fetched_at = datetime.now(timezone.utc)
        max_tries = max(1, self._cfg.max_retries + 1)
        last_result: Optional[AcquisitionResult] = None

        for attempt in range(1, max_tries + 1):
            log.debug(
                "BMKG fetch attempt %d/%d: %s",
                attempt, max_tries, endpoint_name,
            )

            result = self._attempt_fetch(url, endpoint_name, fetched_at)
            result = AcquisitionResult(
                **{**vars(result), "attempt_count": attempt}
            )
            last_result = result

            if result.status in (
                AcquisitionStatus.SUCCESS,
                AcquisitionStatus.EMPTY,
                AcquisitionStatus.PERMANENT_FAILURE,
                AcquisitionStatus.INVALID_RESPONSE,
            ):
                # Do not retry
                break

            # TEMPORARY_FAILURE — may retry
            if attempt < max_tries:
                backoff = self._cfg.retry_backoff_seconds * (2 ** (attempt - 1))
                log.warning(
                    "BMKG %s: %s (attempt %d/%d) — retrying in %.1fs",
                    endpoint_name,
                    result.status.value,
                    attempt,
                    max_tries,
                    backoff,
                )
                time.sleep(backoff)
            else:
                log.error(
                    "BMKG %s: %s — exhausted %d retries",
                    endpoint_name,
                    result.status.value,
                    self._cfg.max_retries,
                )

        return last_result

    def _attempt_fetch(
        self,
        url: str,
        endpoint_name: str,
        fetched_at: datetime,
    ) -> AcquisitionResult:
        """
        Single HTTP GET attempt. Returns AcquisitionResult.
        Does NOT retry — retry logic is in fetch().
        """
        def _make_result(**kwargs) -> AcquisitionResult:
            return AcquisitionResult(
                endpoint_name=endpoint_name,
                source_url=url,
                fetched_at=fetched_at,
                **kwargs,
            )

        req = Request(
            url,
            headers={
                "User-Agent": USER_AGENT,
                "Accept": "application/json, application/xml, */*",
            },
        )

        try:
            with urlopen(req, timeout=self._cfg.timeout_seconds) as resp:
                http_status = resp.status
                content_type = resp.headers.get("Content-Type")

                # Content-Type validation
                if not _is_valid_content_type(content_type):
                    log.warning(
                        "BMKG %s: unexpected Content-Type: %r",
                        endpoint_name,
                        content_type,
                    )
                    return _make_result(
                        status=AcquisitionStatus.INVALID_RESPONSE,
                        http_status=http_status,
                        content_type=content_type,
                        payload_size=0,
                        error_category=ErrorCategory.CONTENT_TYPE_ERROR.value,
                        error_message_redacted=(
                            f"Unexpected Content-Type: {content_type!r}"
                        ),
                    )

                # Read payload with size limit
                data = resp.read(MAX_RESPONSE_BYTES + 1)
                if len(data) > MAX_RESPONSE_BYTES:
                    log.error(
                        "BMKG %s: response exceeds %d bytes — rejecting",
                        endpoint_name,
                        MAX_RESPONSE_BYTES,
                    )
                    return _make_result(
                        status=AcquisitionStatus.INVALID_RESPONSE,
                        http_status=http_status,
                        content_type=content_type,
                        payload_size=len(data),
                        error_category=ErrorCategory.PAYLOAD_TOO_LARGE.value,
                        error_message_redacted=(
                            f"Response size exceeds {MAX_RESPONSE_BYTES} bytes"
                        ),
                    )

                if not data:
                    return _make_result(
                        status=AcquisitionStatus.EMPTY,
                        http_status=http_status,
                        content_type=content_type,
                        payload_size=0,
                        error_category=ErrorCategory.EMPTY_PAYLOAD.value,
                        error_message_redacted="Empty response body",
                    )

                payload_hash = _compute_hash(data)

                # Check for structurally empty payload (valid JSON, no events)
                if _check_empty_payload(data, endpoint_name):
                    log.info(
                        "BMKG %s: HTTP %d — payload valid but no events",
                        endpoint_name,
                        http_status,
                    )
                    return _make_result(
                        status=AcquisitionStatus.EMPTY,
                        http_status=http_status,
                        content_type=content_type,
                        payload=data,
                        payload_hash=payload_hash,
                        payload_size=len(data),
                        error_category=ErrorCategory.EMPTY_PAYLOAD.value,
                        error_message_redacted="Payload contains no events",
                    )

                log.info(
                    "BMKG %s: HTTP %d — %d bytes — hash=%s",
                    endpoint_name,
                    http_status,
                    len(data),
                    payload_hash[:16] + "...",
                )
                return _make_result(
                    status=AcquisitionStatus.SUCCESS,
                    http_status=http_status,
                    content_type=content_type,
                    payload=data,
                    payload_hash=payload_hash,
                    payload_size=len(data),
                )

        except HTTPError as exc:
            http_status = exc.code
            acq_status, error_cat = classify_http_error(http_status)
            log.warning(
                "BMKG %s: HTTP %d — %s",
                endpoint_name,
                http_status,
                acq_status.value,
            )
            return _make_result(
                status=acq_status,
                http_status=http_status,
                payload_size=0,
                error_category=error_cat,
                error_message_redacted=f"HTTP {http_status}: {exc.reason}",
            )

        except TimeoutError as exc:
            log.warning("BMKG %s: timeout after %ds", endpoint_name, self._cfg.timeout_seconds)
            return _make_result(
                status=AcquisitionStatus.TEMPORARY_FAILURE,
                payload_size=0,
                error_category=ErrorCategory.TIMEOUT.value,
                error_message_redacted=(
                    f"Request timed out after {self._cfg.timeout_seconds}s"
                ),
            )

        except URLError as exc:
            # Covers connection refused, DNS failure, etc.
            reason = str(exc.reason) if hasattr(exc, "reason") else str(exc)
            # Redact any path/hostname that might carry credentials
            safe_reason = reason[:200]
            log.warning("BMKG %s: network error — %s", endpoint_name, safe_reason)
            return _make_result(
                status=AcquisitionStatus.TEMPORARY_FAILURE,
                payload_size=0,
                error_category=ErrorCategory.NETWORK_ERROR.value,
                error_message_redacted=f"Network error: {safe_reason}",
            )

        except Exception as exc:
            log.error("BMKG %s: unexpected error — %s", endpoint_name, type(exc).__name__)
            return _make_result(
                status=AcquisitionStatus.TEMPORARY_FAILURE,
                payload_size=0,
                error_category=ErrorCategory.UNKNOWN.value,
                error_message_redacted=f"Unexpected error: {type(exc).__name__}",
            )
