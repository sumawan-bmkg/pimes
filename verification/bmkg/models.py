"""
verification/bmkg/models.py — BMKG Acquisition result models.

PIMES V9.5 / PVV Phase 4

Acquisition result is NOT the verification result.

Prohibited status values:
  VALID, FAIL, MATCHED, UNMATCHED
  (These belong to later verification phases — not yet implemented)

Permitted status values:
  SUCCESS            — payload fetched and preserved
  EMPTY              — HTTP 200 but payload contained no events
  TEMPORARY_FAILURE  — retriable error (network timeout, 429, 5xx)
  PERMANENT_FAILURE  — non-retriable error (404, auth failure)
  INVALID_RESPONSE   — HTTP 200 but payload is malformed or wrong type
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Optional


# ── AcquisitionStatus ─────────────────────────────────────────────────────────

class AcquisitionStatus(Enum):
    """
    Classification of a single BMKG acquisition attempt.

    SUCCESS            — payload received, preserved, audit recorded
    EMPTY              — valid 200 response but no events in payload
    TEMPORARY_FAILURE  — retriable: network error, 429, 5xx
    PERMANENT_FAILURE  — non-retriable: 404, 400, invalid auth
    INVALID_RESPONSE   — 200 but payload malformed or wrong Content-Type

    NOT permitted here:
      VALID, FAIL, MATCHED, UNMATCHED
      (verification phase — not yet implemented)
    """
    SUCCESS = "SUCCESS"
    EMPTY = "EMPTY"
    TEMPORARY_FAILURE = "TEMPORARY_FAILURE"
    PERMANENT_FAILURE = "PERMANENT_FAILURE"
    INVALID_RESPONSE = "INVALID_RESPONSE"


# ── Error categories ──────────────────────────────────────────────────────────

class ErrorCategory(Enum):
    """High-level category for acquisition failures."""
    NETWORK_ERROR = "NETWORK_ERROR"         # Connection refused, DNS failure
    TIMEOUT = "TIMEOUT"                     # Request timed out
    HTTP_CLIENT_ERROR = "HTTP_CLIENT_ERROR" # 4xx response
    HTTP_SERVER_ERROR = "HTTP_SERVER_ERROR" # 5xx response
    HTTP_RATE_LIMIT = "HTTP_RATE_LIMIT"     # 429 response
    CONTENT_TYPE_ERROR = "CONTENT_TYPE_ERROR"  # Wrong Content-Type
    JSON_PARSE_ERROR = "JSON_PARSE_ERROR"   # Malformed JSON
    PAYLOAD_TOO_LARGE = "PAYLOAD_TOO_LARGE" # Response > size limit
    EMPTY_PAYLOAD = "EMPTY_PAYLOAD"         # Valid response, no events
    UNKNOWN = "UNKNOWN"


# ── AcquisitionResult ─────────────────────────────────────────────────────────

@dataclass
class AcquisitionResult:
    """
    Result of a single BMKG acquisition attempt.

    This is a transient in-memory object — not the DB audit record.
    Use AcquisitionRecord for persistence.

    error_message_redacted: error text MUST NOT contain secrets,
    passwords, auth tokens, or DSNs. Redact before storing.
    """
    status: AcquisitionStatus
    endpoint_name: str                  # e.g. "autogempa"
    source_url: str                     # full URL fetched
    fetched_at: datetime                # UTC timestamp of attempt
    http_status: Optional[int] = None
    content_type: Optional[str] = None
    payload: Optional[bytes] = None     # raw bytes (None if fetch failed)
    payload_hash: Optional[str] = None  # SHA-256 hex (None if no payload)
    payload_size: int = 0
    error_category: Optional[str] = None
    error_message_redacted: Optional[str] = None
    attempt_count: int = 1              # how many HTTP attempts were made

    @property
    def is_success(self) -> bool:
        return self.status == AcquisitionStatus.SUCCESS

    @property
    def has_payload(self) -> bool:
        return self.payload is not None and len(self.payload) > 0

    def __repr__(self) -> str:
        return (
            f"AcquisitionResult(status={self.status.value}, "
            f"endpoint={self.endpoint_name!r}, "
            f"http={self.http_status}, size={self.payload_size}, "
            f"hash={self.payload_hash[:12] + '...' if self.payload_hash else 'None'})"
        )


# ── AcquisitionRecord ─────────────────────────────────────────────────────────

@dataclass
class AcquisitionRecord:
    """
    Persistable audit record for pvv_bmkg_acquisitions table.

    Represents: "what was fetched from BMKG and when"
    NOT:        "what earthquake event was interpreted"

    raw_payload_reference: filesystem path to the preserved raw payload.
    May be None if status is not SUCCESS, or if payload matched an
    existing archived file (deduplication).

    error_message_redacted: MUST NOT contain secrets or credentials.
    """
    acquisition_id: str                 # UUID4 hex
    source_name: str                    # endpoint name (e.g. "autogempa")
    source_url: str                     # full URL (no credentials)
    fetched_at: datetime                # UTC
    status: str                         # AcquisitionStatus.value
    http_status: Optional[int]
    content_type: Optional[str]
    payload_hash: Optional[str]         # SHA-256 hex
    payload_size: int
    raw_payload_reference: Optional[str]  # relative path to preserved file
    error_category: Optional[str]
    error_message_redacted: Optional[str]
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    @classmethod
    def from_result(
        cls,
        result: AcquisitionResult,
        raw_payload_reference: Optional[str] = None,
    ) -> "AcquisitionRecord":
        """Build an AcquisitionRecord from an AcquisitionResult."""
        return cls(
            acquisition_id=uuid.uuid4().hex,
            source_name=result.endpoint_name,
            source_url=result.source_url,
            fetched_at=result.fetched_at,
            status=result.status.value,
            http_status=result.http_status,
            content_type=result.content_type,
            payload_hash=result.payload_hash,
            payload_size=result.payload_size,
            raw_payload_reference=raw_payload_reference,
            error_category=result.error_category,
            error_message_redacted=result.error_message_redacted,
        )

    def to_dict(self) -> dict:
        return {
            "acquisition_id": self.acquisition_id,
            "source_name": self.source_name,
            "source_url": self.source_url,
            "fetched_at": self.fetched_at.isoformat(),
            "status": self.status,
            "http_status": self.http_status,
            "content_type": self.content_type,
            "payload_hash": self.payload_hash,
            "payload_size": self.payload_size,
            "raw_payload_reference": self.raw_payload_reference,
            "error_category": self.error_category,
            "error_message_redacted": self.error_message_redacted,
            "created_at": self.created_at.isoformat(),
        }


# ── Retryability ──────────────────────────────────────────────────────────────

def is_retryable_status(http_status: Optional[int]) -> bool:
    """
    True if an HTTP status code indicates a retriable failure.

    Retriable:   429 (rate limit), 500, 502, 503, 504 (server errors)
    Not retriable: 400, 401, 403, 404, 405, other 4xx
    """
    if http_status is None:
        return True  # network failure — always retry
    return http_status in (429, 500, 502, 503, 504)


def classify_http_error(
    http_status: int,
) -> tuple[AcquisitionStatus, str]:
    """
    Map HTTP status code to (AcquisitionStatus, ErrorCategory).
    """
    if http_status == 429:
        return AcquisitionStatus.TEMPORARY_FAILURE, ErrorCategory.HTTP_RATE_LIMIT.value
    if 500 <= http_status < 600:
        return AcquisitionStatus.TEMPORARY_FAILURE, ErrorCategory.HTTP_SERVER_ERROR.value
    if 400 <= http_status < 500:
        return AcquisitionStatus.PERMANENT_FAILURE, ErrorCategory.HTTP_CLIENT_ERROR.value
    # Unexpected 3xx or anything else
    return AcquisitionStatus.PERMANENT_FAILURE, ErrorCategory.UNKNOWN.value
