"""
verification/bmkg/acquisition.py — BMKG acquisition orchestrator.

PIMES V9.5 / PVV Phase 4

Orchestrates:
  1. HTTP fetch (client.py)
  2. Raw payload preservation BEFORE any parsing (storage.py)
  3. Acquisition audit record creation
  4. Optionally persists audit record to pvv_bmkg_acquisitions (if DB available)

This module does NOT:
  - Normalize earthquake fields
  - Parse Tanggal, Jam, Coordinates, Magnitude, etc.
  - Create VALID/FAIL/MATCHED/UNMATCHED results
  - Match against PredictionContracts

CLI entry point:
  python -m verification.bmkg.acquisition --endpoint autogempa [--dry-run]
"""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from .client import BmkgHttpClient
from .models import AcquisitionRecord, AcquisitionResult, AcquisitionStatus
from .storage import PayloadStorage, make_storage
from ..config import BmkgConfig, DatabaseConfig, get_config

log = logging.getLogger(__name__)

# ── SQL for pvv_bmkg_acquisitions ─────────────────────────────────────────────

_SQL_INSERT_ACQ = """
INSERT INTO pvv_bmkg_acquisitions (
    acquisition_id, source_name, source_url, fetched_at,
    status, http_status, content_type, payload_hash,
    payload_size, raw_payload_reference,
    error_category, error_message_redacted
) VALUES (
    %(acquisition_id)s, %(source_name)s, %(source_url)s, %(fetched_at)s,
    %(status)s, %(http_status)s, %(content_type)s, %(payload_hash)s,
    %(payload_size)s, %(raw_payload_reference)s,
    %(error_category)s, %(error_message_redacted)s
)
ON CONFLICT (acquisition_id) DO NOTHING
"""

# ── DB guard ──────────────────────────────────────────────────────────────────

try:
    import psycopg2
    import psycopg2.extras
    _HAS_PSYCOPG2 = True
except ImportError:
    psycopg2 = None  # type: ignore
    _HAS_PSYCOPG2 = False


def _persist_record(record: AcquisitionRecord, db_config: DatabaseConfig) -> bool:
    """
    Persist an AcquisitionRecord to pvv_bmkg_acquisitions.
    Returns True on success, False on failure.
    Failure is logged but NOT raised.
    """
    if not _HAS_PSYCOPG2:
        log.warning("psycopg2 unavailable — acquisition record not persisted to DB")
        return False
    conn = None
    try:
        conn = psycopg2.connect(**db_config.as_psycopg2_kwargs())
        with conn.cursor() as cur:
            cur.execute(_SQL_INSERT_ACQ, {
                "acquisition_id": record.acquisition_id,
                "source_name": record.source_name,
                "source_url": record.source_url,
                "fetched_at": record.fetched_at,
                "status": record.status,
                "http_status": record.http_status,
                "content_type": record.content_type,
                "payload_hash": record.payload_hash,
                "payload_size": record.payload_size,
                "raw_payload_reference": record.raw_payload_reference,
                "error_category": record.error_category,
                "error_message_redacted": record.error_message_redacted,
            })
        conn.commit()
        log.info(
            "bmkg.acq: record %s persisted (%s)",
            record.acquisition_id[:12],
            record.status,
        )
        return True
    except Exception as exc:
        log.error("bmkg.acq: DB persist FAILED — %s", exc)
        return False
    finally:
        if conn:
            try:
                conn.close()
            except Exception:
                pass


# ── Acquisition orchestrator ──────────────────────────────────────────────────

class BmkgAcquisition:
    """
    Full BMKG acquisition pipeline for one endpoint.

    Order of operations (INVARIANT):
      1. HTTP fetch
      2. Raw payload preserved to filesystem (BEFORE any parsing)
      3. AcquisitionRecord created
      4. AcquisitionRecord persisted to DB (if available)

    Returns AcquisitionResult — never raises.
    """

    def __init__(
        self,
        bmkg_config: BmkgConfig,
        db_config: DatabaseConfig,
        storage: Optional[PayloadStorage] = None,
        persist_to_db: bool = True,
    ) -> None:
        self._cfg = bmkg_config
        self._db = db_config
        self._storage = storage or make_storage(bmkg_config.payload_archive_dir)
        self._client = BmkgHttpClient(bmkg_config)
        self._persist_to_db = persist_to_db

    def run(self, endpoint_filename: str) -> tuple[AcquisitionResult, AcquisitionRecord]:
        """
        Execute one complete acquisition cycle.

        Returns (AcquisitionResult, AcquisitionRecord).
        Never raises.

        Guarantees:
          - raw payload is preserved BEFORE any parsing attempt
          - acquisition record is created regardless of DB availability
          - DB failure does NOT prevent payload preservation
        """
        acq_id = uuid.uuid4().hex

        # 1. HTTP fetch
        result = self._client.fetch(endpoint_filename)

        # 2. Preserve raw payload (BEFORE any parsing)
        raw_ref: Optional[str] = None
        if result.payload and result.payload_hash:
            payload_hash, raw_ref, deduped = self._storage.preserve(
                payload=result.payload,
                fetched_at=result.fetched_at,
                endpoint_name=result.endpoint_name,
                acquisition_id=acq_id,
            )
            if deduped:
                log.info(
                    "bmkg.acq: payload deduplicated (same as existing %s)",
                    raw_ref,
                )

        # 3. Create acquisition audit record
        record = AcquisitionRecord.from_result(result, raw_payload_reference=raw_ref)
        record = AcquisitionRecord(
            **{**vars(record), "acquisition_id": acq_id}
        )

        log.info(
            "bmkg.acq: %s → %s (HTTP %s, %d bytes, ref=%s)",
            result.endpoint_name,
            result.status.value,
            result.http_status or "N/A",
            result.payload_size,
            raw_ref or "none",
        )

        # 4. Persist to DB (failure isolated)
        if self._persist_to_db:
            _persist_record(record, self._db)

        return result, record


def acquire_endpoint(
    endpoint_filename: str,
    dry_run: bool = False,
) -> tuple[AcquisitionResult, AcquisitionRecord]:
    """
    Convenience function: acquire one BMKG endpoint using project config.

    dry_run=True: fetches and preserves payload but does NOT write to DB.
    """
    cfg = get_config()
    acq = BmkgAcquisition(
        bmkg_config=cfg.bmkg,
        db_config=cfg.db,
        persist_to_db=(not dry_run),
    )
    return acq.run(endpoint_filename)


# ── CLI entry point ───────────────────────────────────────────────────────────

def _cli_main() -> None:
    import argparse
    import json

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    parser = argparse.ArgumentParser(
        description="PIMES PVV Phase 4 — BMKG Acquisition CLI"
    )
    parser.add_argument(
        "--endpoint",
        default="autogempa.json",
        choices=["autogempa.json", "gempaterkini.json", "gempadirasakan.json",
                 "autogempa", "gempaterkini", "gempadirasakan"],
        help="BMKG endpoint to fetch (default: autogempa.json)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Fetch and preserve payload but do NOT write to database",
    )
    args = parser.parse_args()

    # Normalise endpoint name
    ep = args.endpoint
    if not ep.endswith(".json") and not ep.endswith(".xml"):
        ep = ep + ".json"

    print(f"\n=== PIMES BMKG Acquisition CLI ===")
    print(f"Endpoint : {ep}")
    print(f"Dry-run  : {args.dry_run}")
    print()

    result, record = acquire_endpoint(ep, dry_run=args.dry_run)

    print(f"Status   : {result.status.value}")
    print(f"HTTP     : {result.http_status}")
    print(f"Size     : {result.payload_size} bytes")
    print(f"Hash     : {result.payload_hash or 'N/A'}")
    print(f"Acq ID   : {record.acquisition_id}")
    print(f"Ref      : {record.raw_payload_reference or 'N/A'}")

    if result.error_message_redacted:
        print(f"Error    : {result.error_message_redacted}")

    print()
    if result.status == AcquisitionStatus.SUCCESS:
        print("ACQUISITION: OK")
    else:
        print(f"ACQUISITION: {result.status.value}")


if __name__ == "__main__":
    _cli_main()
