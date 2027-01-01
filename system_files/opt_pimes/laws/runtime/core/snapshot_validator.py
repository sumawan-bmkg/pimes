"""
SnapshotValidator — validates RuntimeSnapshot completeness.

Called after RuntimeSnapshotBuilder.build() but before the snapshot
is passed to downstream consumers.

Raises SnapshotValidationError if required fields are missing.
"""

from __future__ import annotations

from core.exceptions import RuntimeException
from core.runtime_snapshot import RuntimeSnapshot


class SnapshotValidationError(RuntimeException):
    """Raised when a RuntimeSnapshot fails completeness validation."""

    def __init__(self, message: str = "", missing: list[str] = None):
        from core.exceptions import Severity
        super().__init__(
            error_code="SNAP-001",
            component="SnapshotValidator",
            message=message or f"Missing fields: {missing or []}",
            severity=Severity.ERROR,
            recoverable=False,
        )
        self.missing = missing or []


class SnapshotValidator:
    """Validates completeness of a RuntimeSnapshot.

    Usage
    -----
    >>> snapshot = builder.build()
    >>> SnapshotValidator.validate(snapshot)
    """

    REQUIRED_FIELDS = [
        "batch_results",
        "fusion_result",
    ]

    @classmethod
    def validate(cls, snapshot: RuntimeSnapshot) -> None:
        """Validate snapshot completeness.

        Parameters
        ----------
        snapshot : RuntimeSnapshot
            The snapshot to validate.

        Raises
        ------
        SnapshotValidationError
            If any required field is None.
        """
        missing = [
            field
            for field in cls.REQUIRED_FIELDS
            if getattr(snapshot, field, None) is None
        ]

        if missing:
            raise SnapshotValidationError(missing=missing)

    @classmethod
    def is_valid(cls, snapshot: RuntimeSnapshot) -> bool:
        """Return True if snapshot passes validation (no exception)."""
        try:
            cls.validate(snapshot)
            return True
        except SnapshotValidationError:
            return False
