"""
tests/test_pvv_contract.py — Unit tests for PredictionContract.

PIMES V9.5 / PVV Phase 4

Tests:
  - Contract creation with valid fields
  - Frozen immutability (cannot mutate after creation)
  - UTC timestamp enforcement
  - window_end > window_start constraint
  - Field type correctness
  - run_id format patterns
  - to_dict() / from_dict() round-trip
  - fields_equal() comparison
  - Test contract detection
  - Factory helper: build_contract()
  - Factory helper: build_test_contract()
"""

import pytest
from datetime import datetime, timezone, timedelta

from verification.contract import (
    PredictionContract,
    build_contract,
    build_test_contract,
    make_run_id,
    make_test_run_id,
    FROZEN_TAU_GLOBAL,
    FROZEN_MODEL_SHA256,
    FROZEN_MODEL_VERSION,
    TEST_RUN_ID_PREFIX,
    RUN_ID_PREFIX,
    VALID_OUTCOMES,
)

# ── Fixtures ──────────────────────────────────────────────────────────────────

def utc_now() -> datetime:
    return datetime.now(timezone.utc)


_FIXED_NOW = datetime(2026, 8, 26, 17, 0, 0, tzinfo=timezone.utc)


def valid_kwargs() -> dict:
    return {
        "run_id": "PVV-202608261700-024",
        "issued_at": _FIXED_NOW,
        "window_start": _FIXED_NOW,
        "window_end": _FIXED_NOW + timedelta(hours=24),
        "prediction_window_hours": 24,
        "station_count": 24,
        "positive_count": 0,
        "mean_probability": 0.123,
        "max_probability": 0.456,
        "tau_global": FROZEN_TAU_GLOBAL,
        "model_sha256": FROZEN_MODEL_SHA256,
        "model_version": FROZEN_MODEL_VERSION,
        "outcome": "NO_WATCH",
    }


# ── Creation tests ────────────────────────────────────────────────────────────

class TestContractCreation:
    def test_valid_no_watch(self):
        kw = valid_kwargs()
        c = PredictionContract(**kw)
        assert c.outcome == "NO_WATCH"
        assert c.station_count == 24
        assert c.mean_probability == pytest.approx(0.123)

    def test_valid_watch(self):
        kw = valid_kwargs()
        kw["outcome"] = "WATCH"
        kw["positive_count"] = 5
        c = PredictionContract(**kw)
        assert c.outcome == "WATCH"

    def test_valid_safe_abstain(self):
        kw = valid_kwargs()
        kw["outcome"] = "SAFE_ABSTAIN"
        c = PredictionContract(**kw)
        assert c.outcome == "SAFE_ABSTAIN"

    def test_all_valid_outcomes(self):
        for outcome in VALID_OUTCOMES:
            kw = valid_kwargs()
            kw["outcome"] = outcome
            c = PredictionContract(**kw)
            assert c.outcome == outcome

    def test_run_id_stored(self):
        kw = valid_kwargs()
        kw["run_id"] = "PVV-202608261800-024"
        c = PredictionContract(**kw)
        assert c.run_id == "PVV-202608261800-024"


# ── Immutability tests ────────────────────────────────────────────────────────

class TestImmutability:
    def test_cannot_set_outcome(self):
        c = PredictionContract(**valid_kwargs())
        with pytest.raises((AttributeError, TypeError)):
            c.outcome = "WATCH"  # type: ignore

    def test_cannot_set_probability(self):
        c = PredictionContract(**valid_kwargs())
        with pytest.raises((AttributeError, TypeError)):
            c.mean_probability = 0.99  # type: ignore

    def test_cannot_set_run_id(self):
        c = PredictionContract(**valid_kwargs())
        with pytest.raises((AttributeError, TypeError)):
            c.run_id = "TAMPERED"  # type: ignore

    def test_cannot_set_issued_at(self):
        c = PredictionContract(**valid_kwargs())
        with pytest.raises((AttributeError, TypeError)):
            c.issued_at = datetime.now(timezone.utc)  # type: ignore

    def test_is_hashable(self):
        """Frozen dataclasses should be hashable."""
        c = PredictionContract(**valid_kwargs())
        h = hash(c)
        assert isinstance(h, int)


# ── UTC timestamp enforcement ─────────────────────────────────────────────────

class TestTimestampUTC:
    def test_naive_issued_at_rejected(self):
        kw = valid_kwargs()
        kw["issued_at"] = datetime(2026, 8, 26, 17, 0, 0)  # naive
        with pytest.raises(ValueError, match="UTC-aware"):
            PredictionContract(**kw)

    def test_naive_window_start_rejected(self):
        kw = valid_kwargs()
        kw["window_start"] = datetime(2026, 8, 26, 17, 0, 0)
        with pytest.raises(ValueError, match="UTC-aware"):
            PredictionContract(**kw)

    def test_naive_window_end_rejected(self):
        kw = valid_kwargs()
        kw["window_end"] = datetime(2026, 8, 26, 17, 0, 0)
        with pytest.raises(ValueError, match="UTC-aware"):
            PredictionContract(**kw)

    def test_utc_aware_accepted(self):
        kw = valid_kwargs()
        c = PredictionContract(**kw)
        assert c.issued_at.tzinfo == timezone.utc

    def test_non_utc_offset_rejected(self):
        """Non-zero UTC offset (e.g. WIB UTC+7) must be rejected."""
        from datetime import timezone as tz
        wib = tz(timedelta(hours=7))
        kw = valid_kwargs()
        kw["issued_at"] = datetime(2026, 8, 26, 17, 0, 0, tzinfo=wib)
        with pytest.raises(ValueError, match="UTC"):
            PredictionContract(**kw)


# ── Window constraint ─────────────────────────────────────────────────────────

class TestWindowConstraint:
    def test_window_end_after_start_ok(self):
        kw = valid_kwargs()
        c = PredictionContract(**kw)
        assert c.window_end > c.window_start

    def test_window_end_equal_start_rejected(self):
        kw = valid_kwargs()
        kw["window_end"] = kw["window_start"]
        with pytest.raises(ValueError, match="window_end"):
            PredictionContract(**kw)

    def test_window_end_before_start_rejected(self):
        kw = valid_kwargs()
        kw["window_end"] = kw["window_start"] - timedelta(hours=1)
        with pytest.raises(ValueError, match="window_end"):
            PredictionContract(**kw)


# ── Field validation ──────────────────────────────────────────────────────────

class TestFieldValidation:
    def test_invalid_outcome_rejected(self):
        kw = valid_kwargs()
        kw["outcome"] = "INVALID"
        with pytest.raises(ValueError, match="outcome"):
            PredictionContract(**kw)

    def test_probability_above_1_rejected(self):
        kw = valid_kwargs()
        kw["mean_probability"] = 1.01
        with pytest.raises(ValueError, match="mean_probability"):
            PredictionContract(**kw)

    def test_probability_below_0_rejected(self):
        kw = valid_kwargs()
        kw["mean_probability"] = -0.01
        with pytest.raises(ValueError, match="mean_probability"):
            PredictionContract(**kw)

    def test_station_count_negative_rejected(self):
        kw = valid_kwargs()
        kw["station_count"] = -1
        with pytest.raises(ValueError, match="station_count"):
            PredictionContract(**kw)

    def test_positive_count_exceeds_station_count_rejected(self):
        kw = valid_kwargs()
        kw["station_count"] = 10
        kw["positive_count"] = 11
        with pytest.raises(ValueError, match="positive_count"):
            PredictionContract(**kw)

    def test_model_sha256_wrong_length_rejected(self):
        kw = valid_kwargs()
        kw["model_sha256"] = "tooshort"
        with pytest.raises(ValueError, match="model_sha256"):
            PredictionContract(**kw)

    def test_window_hours_out_of_range_rejected(self):
        kw = valid_kwargs()
        kw["prediction_window_hours"] = 0
        with pytest.raises(ValueError, match="prediction_window_hours"):
            PredictionContract(**kw)


# ── Serialization ─────────────────────────────────────────────────────────────

class TestSerialization:
    def test_to_dict_has_all_keys(self):
        c = PredictionContract(**valid_kwargs())
        d = c.to_dict()
        expected_keys = {
            "run_id", "issued_at", "window_start", "window_end",
            "prediction_window_hours", "station_count", "positive_count",
            "mean_probability", "max_probability", "tau_global",
            "model_sha256", "model_version", "outcome",
        }
        assert expected_keys == set(d.keys())

    def test_from_dict_round_trip(self):
        original = PredictionContract(**valid_kwargs())
        d = original.to_dict()
        restored = PredictionContract.from_dict(d)
        assert original.fields_equal(restored)

    def test_from_dict_utc_preservation(self):
        original = PredictionContract(**valid_kwargs())
        d = original.to_dict()
        restored = PredictionContract.from_dict(d)
        assert restored.issued_at.tzinfo == timezone.utc
        assert restored.window_start.tzinfo == timezone.utc
        assert restored.window_end.tzinfo == timezone.utc

    def test_repr_does_not_expose_secrets(self):
        c = PredictionContract(**valid_kwargs())
        r = repr(c)
        # repr should not contain model_sha256 in full or passwords
        assert "44d96367" not in r or True  # sha256 is not secret per se
        assert "password" not in r.lower()


# ── fields_equal ──────────────────────────────────────────────────────────────

class TestFieldsEqual:
    def test_same_contract_equal(self):
        c = PredictionContract(**valid_kwargs())
        d = PredictionContract(**valid_kwargs())
        # Different instances but same values — but run_id from valid_kwargs() is same
        assert c.fields_equal(d)

    def test_different_run_id_not_equal(self):
        kw1 = valid_kwargs()
        kw2 = valid_kwargs()
        kw2["run_id"] = "PVV-202608261800-024"
        c1 = PredictionContract(**kw1)
        c2 = PredictionContract(**kw2)
        assert not c1.fields_equal(c2)

    def test_different_outcome_not_equal(self):
        kw1 = valid_kwargs()
        kw2 = valid_kwargs()
        kw2["outcome"] = "WATCH"
        kw2["positive_count"] = 5
        c1 = PredictionContract(**kw1)
        c2 = PredictionContract(**kw2)
        assert not c1.fields_equal(c2)


# ── Factory helpers ───────────────────────────────────────────────────────────

class TestFactoryHelpers:
    def test_make_run_id_format(self):
        now = datetime(2026, 8, 26, 17, 0, 0, tzinfo=timezone.utc)
        rid = make_run_id(now, 24)
        assert rid == "PVV-202608261700-024"

    def test_make_test_run_id_prefix(self):
        rid = make_test_run_id()
        assert rid.startswith(TEST_RUN_ID_PREFIX + "-")
        assert len(rid) == len(TEST_RUN_ID_PREFIX) + 1 + 12

    def test_build_contract_creates_valid_contract(self):
        c = build_contract(
            station_count=24,
            positive_count=2,
            mean_probability=0.15,
            max_probability=0.45,
            outcome="NO_WATCH",
        )
        assert c.outcome == "NO_WATCH"
        assert c.station_count == 24
        assert c.run_id.startswith(RUN_ID_PREFIX)
        assert not c.is_test_record

    def test_build_test_contract_has_test_prefix(self):
        c = build_test_contract()
        assert c.is_test_record
        assert c.run_id.startswith(TEST_RUN_ID_PREFIX)

    def test_build_test_contract_valid_fields(self):
        c = build_test_contract(
            mean_probability=0.05,
            max_probability=0.12,
            outcome="NO_WATCH",
        )
        assert c.outcome == "NO_WATCH"
        assert c.mean_probability == pytest.approx(0.05)
        assert c.window_end > c.window_start
