"""
verification/contract.py — Immutable PredictionContract.

PIMES V9.5 / PVV Phase 3 + 4

A PredictionContract is an immutable record of one hourly inference cycle.
It is created by the PIMES inference pipeline and persisted to PostgreSQL.
It cannot be modified after creation.

The contract encodes:
  - When the inference was run (issued_at)
  - What prediction window it covers (window_start, window_end)
  - How many stations contributed and how many were positive
  - The scientific output (probabilities, outcome)
  - The frozen model identity (sha256, version)

Scientific fields are never altered after persistence.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime, timezone, timedelta
from typing import Optional

# ── Constants ────────────────────────────────────────────────────────────────
VALID_OUTCOMES = frozenset({"WATCH", "NO_WATCH", "SAFE_ABSTAIN"})
FROZEN_TAU_GLOBAL = 0.3714
FROZEN_MODEL_VERSION = "best_epoch24"
FROZEN_MODEL_SHA256 = "44d96367b36b2af835eb85041991269ea2a09145b83e0ae4c1531d56b580a938"
RUN_ID_PREFIX = "PVV"
TEST_RUN_ID_PREFIX = "PVV-TEST"


# ── PredictionContract ────────────────────────────────────────────────────────

@dataclass(frozen=True)
class PredictionContract:
    """
    Immutable record of a single PVV inference cycle.

    All datetime fields MUST be UTC-aware (tzinfo=timezone.utc).
    After creation, no field may be mutated (frozen=True enforces this).

    run_id format: PVV-{YYYYMMDDHHmm}-{station_count:03d}
    Test run_id format: PVV-TEST-{uuid4_hex[:12]}
    """

    # ── Identity ──────────────────────────────────────────────────────────────
    run_id: str                          # Unique contract identifier

    # ── Timestamps (all UTC) ──────────────────────────────────────────────────
    issued_at: datetime                  # When this contract was created (UTC)
    window_start: datetime               # Start of prediction window (UTC)
    window_end: datetime                 # End of prediction window (UTC)

    # ── Window parameters ─────────────────────────────────────────────────────
    prediction_window_hours: int         # Configurable: default 24

    # ── Station telemetry ─────────────────────────────────────────────────────
    station_count: int                   # Canonical stations used (should be 24)
    positive_count: int                  # Stations above tau_global threshold

    # ── Scientific output ─────────────────────────────────────────────────────
    mean_probability: float              # Mean prediction probability [0,1]
    max_probability: float               # Max station probability [0,1]
    tau_global: float                    # Decision threshold (frozen 0.3714)
    model_sha256: str                    # Model checkpoint SHA-256
    model_version: str                   # Model version string

    # ── Outcome ───────────────────────────────────────────────────────────────
    outcome: str                         # "WATCH" | "NO_WATCH" | "SAFE_ABSTAIN"

    def __post_init__(self) -> None:
        """Validate all fields on creation. Raises ValueError on any violation."""
        errors = []

        # run_id
        if not self.run_id:
            errors.append("run_id must not be empty")

        # Timestamps must be UTC-aware
        for field_name, dt in [
            ("issued_at", self.issued_at),
            ("window_start", self.window_start),
            ("window_end", self.window_end),
        ]:
            if dt is None:
                errors.append(f"{field_name} must not be None")
            elif dt.tzinfo is None:
                errors.append(f"{field_name} must be UTC-aware (got naive datetime)")
            elif dt.utcoffset().total_seconds() != 0:
                errors.append(f"{field_name} must be UTC (utcoffset must be 0)")

        # window_end > window_start
        if (
            self.window_start is not None
            and self.window_end is not None
            and self.window_start.tzinfo is not None
            and self.window_end.tzinfo is not None
            and self.window_end <= self.window_start
        ):
            errors.append("window_end must be strictly after window_start")

        # prediction_window_hours
        if self.prediction_window_hours < 1 or self.prediction_window_hours > 168:
            errors.append(
                f"prediction_window_hours={self.prediction_window_hours} must be 1–168"
            )

        # station_count
        if self.station_count < 0:
            errors.append(f"station_count={self.station_count} must be >= 0")

        # positive_count
        if self.positive_count < 0:
            errors.append(f"positive_count={self.positive_count} must be >= 0")
        if self.positive_count > self.station_count:
            errors.append(
                f"positive_count={self.positive_count} cannot exceed "
                f"station_count={self.station_count}"
            )

        # probabilities [0, 1]
        for field_name, val in [
            ("mean_probability", self.mean_probability),
            ("max_probability", self.max_probability),
        ]:
            if not (0.0 <= val <= 1.0):
                errors.append(f"{field_name}={val} must be in [0, 1]")

        # outcome
        if self.outcome not in VALID_OUTCOMES:
            errors.append(
                f"outcome={self.outcome!r} must be one of {sorted(VALID_OUTCOMES)}"
            )

        # model_sha256
        if not self.model_sha256 or len(self.model_sha256) != 64:
            errors.append("model_sha256 must be a 64-character hex string")

        # tau_global sanity
        if not (0.0 < self.tau_global < 1.0):
            errors.append(f"tau_global={self.tau_global} must be in (0, 1)")

        if errors:
            raise ValueError(
                "PredictionContract validation failed:\n  " + "\n  ".join(errors)
            )

    @property
    def is_test_record(self) -> bool:
        """True if this is a test record (run_id starts with PVV-TEST-)."""
        return self.run_id.startswith(TEST_RUN_ID_PREFIX)

    def to_dict(self) -> dict:
        """Serialize to plain dict for persistence or logging."""
        return {
            "run_id": self.run_id,
            "issued_at": self.issued_at.isoformat(),
            "window_start": self.window_start.isoformat(),
            "window_end": self.window_end.isoformat(),
            "prediction_window_hours": self.prediction_window_hours,
            "station_count": self.station_count,
            "positive_count": self.positive_count,
            "mean_probability": self.mean_probability,
            "max_probability": self.max_probability,
            "tau_global": self.tau_global,
            "model_sha256": self.model_sha256,
            "model_version": self.model_version,
            "outcome": self.outcome,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "PredictionContract":
        """Reconstruct from a plain dict (e.g., loaded from DB or JSON)."""
        def _parse_dt(s: str) -> datetime:
            dt = datetime.fromisoformat(s)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt.astimezone(timezone.utc)

        return cls(
            run_id=str(d["run_id"]),
            issued_at=_parse_dt(str(d["issued_at"])),
            window_start=_parse_dt(str(d["window_start"])),
            window_end=_parse_dt(str(d["window_end"])),
            prediction_window_hours=int(d["prediction_window_hours"]),
            station_count=int(d["station_count"]),
            positive_count=int(d["positive_count"]),
            mean_probability=float(d["mean_probability"]),
            max_probability=float(d["max_probability"]),
            tau_global=float(d["tau_global"]),
            model_sha256=str(d["model_sha256"]),
            model_version=str(d["model_version"]),
            outcome=str(d["outcome"]),
        )

    def fields_equal(self, other: "PredictionContract") -> bool:
        """
        Compare all immutable scientific fields for exact equality.
        Used in round-trip and restart tests.
        """
        return (
            self.run_id == other.run_id
            and self.issued_at == other.issued_at
            and self.window_start == other.window_start
            and self.window_end == other.window_end
            and self.prediction_window_hours == other.prediction_window_hours
            and self.station_count == other.station_count
            and self.positive_count == other.positive_count
            and abs(self.mean_probability - other.mean_probability) < 1e-9
            and abs(self.max_probability - other.max_probability) < 1e-9
            and abs(self.tau_global - other.tau_global) < 1e-9
            and self.model_sha256 == other.model_sha256
            and self.model_version == other.model_version
            and self.outcome == other.outcome
        )

    def __repr__(self) -> str:
        return (
            f"PredictionContract(run_id={self.run_id!r}, outcome={self.outcome!r}, "
            f"window={self.window_start.isoformat()}/{self.window_end.isoformat()}, "
            f"mean_prob={self.mean_probability:.4f})"
        )


# ── Factory helpers ───────────────────────────────────────────────────────────

def make_run_id(issued_at: datetime, station_count: int) -> str:
    """
    Generate canonical run_id: PVV-{YYYYMMDDHHmm}-{station_count:03d}

    Example: PVV-202608261700-024
    """
    ts = issued_at.strftime("%Y%m%d%H%M")
    return f"{RUN_ID_PREFIX}-{ts}-{station_count:03d}"


def make_test_run_id() -> str:
    """
    Generate an unmistakable test run_id: PVV-TEST-{uuid4_hex[:12]}

    Example: PVV-TEST-a3f2b8c1d4e9
    """
    return f"{TEST_RUN_ID_PREFIX}-{uuid.uuid4().hex[:12]}"


def build_contract(
    station_count: int,
    positive_count: int,
    mean_probability: float,
    max_probability: float,
    outcome: str,
    prediction_window_hours: int = 24,
    issued_at: Optional[datetime] = None,
    tau_global: float = FROZEN_TAU_GLOBAL,
    model_sha256: str = FROZEN_MODEL_SHA256,
    model_version: str = FROZEN_MODEL_VERSION,
    run_id: Optional[str] = None,
) -> PredictionContract:
    """
    Build a PredictionContract for a completed inference cycle.

    issued_at defaults to now (UTC).
    window_start = issued_at (inference produced at start of window).
    window_end   = issued_at + prediction_window_hours.
    """
    now_utc = issued_at or datetime.now(timezone.utc)
    window_start = now_utc
    window_end = now_utc + timedelta(hours=prediction_window_hours)

    if run_id is None:
        run_id = make_run_id(now_utc, station_count)

    return PredictionContract(
        run_id=run_id,
        issued_at=now_utc,
        window_start=window_start,
        window_end=window_end,
        prediction_window_hours=prediction_window_hours,
        station_count=station_count,
        positive_count=positive_count,
        mean_probability=mean_probability,
        max_probability=max_probability,
        tau_global=tau_global,
        model_sha256=model_sha256,
        model_version=model_version,
        outcome=outcome,
    )


def build_test_contract(
    mean_probability: float = 0.12345,
    max_probability: float = 0.34567,
    outcome: str = "NO_WATCH",
    prediction_window_hours: int = 24,
    station_count: int = 24,
    positive_count: int = 0,
) -> PredictionContract:
    """
    Build an unmistakable test PredictionContract with a PVV-TEST-* run_id.
    Used exclusively in gate verification and integration tests.
    """
    return build_contract(
        station_count=station_count,
        positive_count=positive_count,
        mean_probability=mean_probability,
        max_probability=max_probability,
        outcome=outcome,
        prediction_window_hours=prediction_window_hours,
        run_id=make_test_run_id(),
    )
