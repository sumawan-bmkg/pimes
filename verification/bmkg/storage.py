"""
verification/bmkg/storage.py — Raw payload preservation for BMKG acquisitions.

PIMES V9.5 / PVV Phase 4

Architecture:
  BMKG HTTP RESPONSE
        |
        v
  RAW PAYLOAD PRESERVATION  ← this module
        |
        v
  ACQUISITION METADATA
        |
        v
  FUTURE NORMALIZER (not this phase)

Principles:
  - Payload preserved BEFORE any parsing or normalization
  - A parser failure cannot destroy the original evidence
  - SHA-256 is deterministic for identical payloads
  - Deduplication: same hash → reference existing file, new audit record
  - Polling history is never deduplicated away
  - No interpretation of earthquake fields
"""

from __future__ import annotations

import hashlib
import logging
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

log = logging.getLogger(__name__)

# Archive subdirectory structure: {archive_root}/{YYYY}/{MM}/{DD}/{acquisition_id}.raw
_SUBDIR_FMT = "%Y/%m/%d"


def compute_sha256(data: bytes) -> str:
    """Compute deterministic SHA-256 hex digest of raw bytes."""
    return hashlib.sha256(data).hexdigest()


class PayloadStorage:
    """
    Preserves raw BMKG HTTP response payloads to the filesystem.

    Archive structure:
      {archive_root}/YYYY/MM/DD/{acquisition_id}.raw

    Deduplication:
      If a file with the same SHA-256 hash already exists anywhere
      in the same day's directory, the new acquisition references the
      existing file path instead of writing a duplicate.

      Even if the payload is deduplicated, a NEW acquisition audit
      record is always created — polling history is never lost.
    """

    def __init__(self, archive_root: Path) -> None:
        """
        archive_root: absolute path to the payload archive directory.
        E.g. /opt/pimes/shadow_v95/payloads/bmkg
        """
        self._root = archive_root

    def preserve(
        self,
        payload: bytes,
        fetched_at: datetime,
        endpoint_name: str,
        acquisition_id: Optional[str] = None,
    ) -> tuple[str, str, bool]:
        """
        Preserve a raw payload to the filesystem.

        Returns:
            (payload_hash, raw_payload_reference, was_deduplicated)

            payload_hash          — SHA-256 hex of the payload
            raw_payload_reference — relative path to the stored file
            was_deduplicated      — True if an existing file was reused

        Never raises on storage failure — returns ('', '', False) instead.
        The acquisition audit record creation is the caller's responsibility.
        """
        if not payload:
            return ("", "", False)

        payload_hash = compute_sha256(payload)
        acq_id = acquisition_id or uuid.uuid4().hex

        # Build target directory
        day_str = fetched_at.strftime(_SUBDIR_FMT)
        day_dir = self._root / day_str
        filename = f"{acq_id}_{endpoint_name}.raw"
        target_path = day_dir / filename

        # Check for existing file with same hash (deduplication)
        existing = self._find_by_hash(day_dir, payload_hash)
        if existing is not None:
            relative = self._relative(existing)
            log.info(
                "payload.deduplicate: hash=%s already at %s — referencing existing",
                payload_hash[:16] + "...",
                relative,
            )
            return (payload_hash, relative, True)

        # Write new payload
        try:
            day_dir.mkdir(parents=True, exist_ok=True)
            target_path.write_bytes(payload)
            relative = self._relative(target_path)
            log.info(
                "payload.preserve: %d bytes → %s (hash=%s)",
                len(payload),
                relative,
                payload_hash[:16] + "...",
            )
            return (payload_hash, relative, False)
        except Exception as exc:
            log.error(
                "payload.preserve: FAILED to write to %s — %s "
                "(raw payload lost — hash=%s preserved in audit)",
                target_path,
                exc,
                payload_hash,
            )
            return (payload_hash, "", False)

    def _find_by_hash(self, day_dir: Path, target_hash: str) -> Optional[Path]:
        """
        Search day_dir for any .raw file whose content matches target_hash.
        Returns Path if found, None otherwise.
        """
        if not day_dir.exists():
            return None
        try:
            for f in day_dir.glob("*.raw"):
                try:
                    if compute_sha256(f.read_bytes()) == target_hash:
                        return f
                except Exception:
                    continue
        except Exception as exc:
            log.warning("payload.dedup_search failed: %s", exc)
        return None

    def _relative(self, path: Path) -> str:
        """Return path relative to archive root as a POSIX string."""
        try:
            return path.relative_to(self._root).as_posix()
        except ValueError:
            return str(path)

    def load(self, raw_payload_reference: str) -> Optional[bytes]:
        """
        Load a previously preserved payload by its reference string.
        Returns None if not found or unreadable.
        """
        target = self._root / raw_payload_reference
        if not target.exists():
            log.warning("payload.load: not found at %s", raw_payload_reference)
            return None
        try:
            return target.read_bytes()
        except Exception as exc:
            log.error("payload.load: failed for %s — %s", raw_payload_reference, exc)
            return None

    def verify_hash(self, raw_payload_reference: str, expected_hash: str) -> bool:
        """
        Verify that a stored payload matches its expected SHA-256 hash.
        Returns False if file not found, unreadable, or hash mismatch.
        """
        data = self.load(raw_payload_reference)
        if data is None:
            return False
        actual = compute_sha256(data)
        if actual != expected_hash:
            log.error(
                "payload.verify: HASH MISMATCH for %s "
                "(expected %s, got %s)",
                raw_payload_reference,
                expected_hash[:16] + "...",
                actual[:16] + "...",
            )
            return False
        return True


def make_storage(archive_dir: str) -> PayloadStorage:
    """
    Create a PayloadStorage from a path string (absolute or relative to project root).
    Converts relative paths relative to the project root.
    """
    path = Path(archive_dir)
    if not path.is_absolute():
        # Resolve relative to project root
        project_root = Path(__file__).parent.parent.parent
        path = project_root / path
    return PayloadStorage(path)
