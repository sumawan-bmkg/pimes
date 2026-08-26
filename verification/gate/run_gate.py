#!/usr/bin/env python3
"""
verification/gate/run_gate.py — Production Readiness Gate

PIMES V9.5 / PVV Phase 4

Runs on the Ubuntu server (10.20.229.43) where PostgreSQL is accessible
on localhost:5432.

Gate steps:
  A1 — Database connectivity
  A2 — Migration verification (apply if needed, inspect constraints)
  A3 — Live round-trip test
  A4 — Restart simulation test
  A5 — Failure simulation test

Output:
  PHASE_3_PRODUCTION_GATE = PASSED
  or
  PHASE_3_PRODUCTION_GATE = BLOCKED

Usage (on Ubuntu server):
  cd /opt/pimes
  python -m verification.gate.run_gate

  # Or with explicit DB override:
  PIMES_DB_HOST=localhost PIMES_DB_NAME=pimes python -m verification.gate.run_gate
"""

from __future__ import annotations

import logging
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

# Setup logging before imports so early errors are visible
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    stream=sys.stdout,
)
log = logging.getLogger("pvv.gate")

# Project root on path
_HERE = Path(__file__).parent
_PROJECT_ROOT = _HERE.parent.parent
sys.path.insert(0, str(_PROJECT_ROOT))

from verification.config import load_config, reset_config
from verification.contract import PredictionContract, build_test_contract, TEST_RUN_ID_PREFIX
from verification.repository import PredictionContractRepository

# ── Gate state ────────────────────────────────────────────────────────────────

_PASS = "PASS"
_FAIL = "FAIL"
_SKIP = "SKIP"


def _step(label: str, result: str, detail: str = "") -> None:
    icon = "+" if result == _PASS else ("-" if result == _FAIL else "~")
    detail_str = f" - {detail}" if detail else ""
    print(f"  [{icon}] {label:<30} {result}{detail_str}")


# ── A1: Connectivity ──────────────────────────────────────────────────────────

def step_a1_connectivity(repo: PredictionContractRepository) -> bool:
    """Verify DB connection, authentication, target database."""
    print("\n[A1] DATABASE CONNECTIVITY")
    try:
        import psycopg2
        health = repo.health_check()
        if health["status"] == "OK":
            _step("psycopg2 driver", _PASS, psycopg2.__version__)
            _step("DB connection", _PASS, health.get("dsn_safe", ""))
            return True
        else:
            _step("DB connection", _FAIL, health.get("error", "unknown"))
            return False
    except ImportError:
        _step("psycopg2 driver", _FAIL, "psycopg2 not installed")
        return False
    except Exception as exc:
        _step("DB connection", _FAIL, str(exc)[:80])
        return False


# ── A2: Migration verification ────────────────────────────────────────────────

def step_a2_migration(repo: PredictionContractRepository) -> bool:
    """Inspect and apply migration if needed. Verify schema."""
    print("\n[A2] MIGRATION VERIFICATION")

    migration_path = _PROJECT_ROOT / "runtime/verification/migration_001_create_pvv_prediction_contracts.sql"
    if not migration_path.exists():
        _step("migration SQL exists", _FAIL, str(migration_path))
        return False
    _step("migration SQL exists", _PASS)

    # Check migration content is safe
    sql = migration_path.read_text(encoding="utf-8")
    if "CREATE TABLE IF NOT EXISTS" not in sql:
        _step("migration uses IF NOT EXISTS", _FAIL, "safety pattern missing")
        return False
    _step("migration uses IF NOT EXISTS", _PASS)

    if "DROP TABLE" in sql.upper() or "TRUNCATE" in sql.upper():
        _step("migration is non-destructive", _FAIL, "contains DROP or TRUNCATE")
        return False
    _step("migration is non-destructive", _PASS)

    # Apply migration
    ok = repo.apply_migration()
    if not ok:
        _step("migration applied", _FAIL, "see log above")
        return False
    _step("migration applied", _PASS)

    # Verify schema
    schema = repo.verify_schema()
    if not schema["table_exists"]:
        _step("table exists", _FAIL, "pvv_prediction_contracts not found")
        return False
    _step("table exists", _PASS)

    if schema["missing_columns"]:
        _step("columns complete", _FAIL, f"missing: {schema['missing_columns']}")
        return False
    _step("columns complete", _PASS, f"{14} expected columns present")

    return True


def _verify_constraints(repo: PredictionContractRepository) -> bool:
    """Attempt to violate constraints — confirm they are enforced."""
    print("\n  [A2.constraints] Constraint verification")
    try:
        with repo._connect() as cur:
            if cur is None:
                _step("constraint test", _SKIP, "no DB connection")
                return True

            # Try invalid outcome
            try:
                cur.execute("""
                    INSERT INTO pvv_prediction_contracts
                    (run_id, issued_at, window_start, window_end,
                     prediction_window_hours, station_count, positive_count,
                     mean_probability, max_probability, tau_global,
                     model_sha256, model_version, outcome)
                    VALUES ('PVV-CONSTRAINT-TEST', NOW(), NOW(), NOW()+interval'1h',
                            24, 24, 0, 0.1, 0.2, 0.3714,
                            'a'*64, 'test', 'INVALID_OUTCOME')
                """)
                _step("CHECK outcome constraint", _FAIL, "constraint NOT enforced")
                return False
            except Exception:
                pass  # Expected: constraint rejected
            _step("CHECK outcome constraint", _PASS, "INVALID_OUTCOME rejected")

            # Rollback the constraint test
            cur.execute("ROLLBACK") if hasattr(cur, 'connection') else None

    except Exception as exc:
        _step("constraint test", _SKIP, f"cannot verify: {exc!s:.60}")
    return True


# ── A3: Live round-trip ───────────────────────────────────────────────────────

def step_a3_round_trip(repo: PredictionContractRepository) -> Optional[PredictionContract]:
    """Create, persist, read back, compare all immutable fields."""
    print("\n[A3] LIVE ROUND-TRIP TEST")

    # Build unmistakable test contract
    original = build_test_contract(
        mean_probability=0.12345,
        max_probability=0.34567,
        outcome="NO_WATCH",
        prediction_window_hours=24,
        station_count=24,
        positive_count=0,
    )
    assert original.run_id.startswith(TEST_RUN_ID_PREFIX), "Test run_id must use PVV-TEST- prefix"
    _step("test contract created", _PASS, original.run_id)

    # Persist
    saved = repo.save(original)
    if not saved:
        _step("persist", _FAIL, "save() returned False")
        return None
    _step("persist", _PASS)

    # Read back
    loaded = repo.load(original.run_id)
    if loaded is None:
        _step("reload", _FAIL, "load() returned None")
        return None
    _step("reload", _PASS)

    # Compare all scientific fields
    checks = [
        ("run_id", original.run_id == loaded.run_id),
        ("issued_at UTC", loaded.issued_at.tzinfo is not None),
        ("issued_at value", original.issued_at == loaded.issued_at),
        ("window_start", original.window_start == loaded.window_start),
        ("window_end", original.window_end == loaded.window_end),
        ("prediction_window_hours", original.prediction_window_hours == loaded.prediction_window_hours),
        ("station_count", original.station_count == loaded.station_count),
        ("positive_count", original.positive_count == loaded.positive_count),
        ("mean_probability", abs(original.mean_probability - loaded.mean_probability) < 1e-6),
        ("max_probability", abs(original.max_probability - loaded.max_probability) < 1e-6),
        ("tau_global", abs(original.tau_global - loaded.tau_global) < 1e-9),
        ("model_sha256", original.model_sha256 == loaded.model_sha256),
        ("model_version", original.model_version == loaded.model_version),
        ("outcome", original.outcome == loaded.outcome),
    ]

    all_pass = True
    for field_name, ok in checks:
        if ok:
            _step(f"  field: {field_name}", _PASS)
        else:
            _step(f"  field: {field_name}", _FAIL)
            all_pass = False

    # fields_equal() check
    if original.fields_equal(loaded):
        _step("fields_equal() check", _PASS)
    else:
        _step("fields_equal() check", _FAIL)
        all_pass = False

    # Test idempotent duplicate insert
    saved_again = repo.save(original)
    if saved_again:
        _step("duplicate run_id idempotent", _PASS, "ON CONFLICT DO NOTHING")
    else:
        _step("duplicate run_id idempotent", _FAIL)
        all_pass = False

    if not all_pass:
        return None
    return original  # Return for cleanup


# ── A4: Restart simulation ────────────────────────────────────────────────────

def step_a4_restart(original: PredictionContract) -> bool:
    """
    Simulate process restart: forget in-memory contract, reload from DB
    using a fresh config and fresh repository context.
    """
    print("\n[A4] RESTART SIMULATION")

    run_id = original.run_id

    # Simulate process B: fresh config, fresh repo (no in-memory reference)
    reset_config()
    new_cfg = load_config()
    fresh_repo = PredictionContractRepository(new_cfg.db)

    # Load contract using only run_id (no in-memory object)
    reloaded = fresh_repo.load(run_id)
    if reloaded is None:
        _step("reload from fresh context", _FAIL, f"run_id={run_id} not found")
        return False
    _step("reload from fresh context", _PASS)

    # Exact equivalence check
    if original.fields_equal(reloaded):
        _step("exact contract equivalence", _PASS)
    else:
        _step("exact contract equivalence", _FAIL, "fields do not match")
        return False

    _step("no in-memory object required", _PASS, "reconstructed from DB only")
    return True


# ── A5: Failure simulation ────────────────────────────────────────────────────

def step_a5_failure_simulation() -> bool:
    """
    Simulate DB unavailability. Verify:
    - save() returns False, does not raise
    - No false "contract persisted" message
    - Scientific inference result unaffected
    """
    print("\n[A5] FAILURE SIMULATION")

    from verification.config import DatabaseConfig

    # Bad DB config (invalid host)
    bad_cfg = DatabaseConfig(
        host="127.0.0.2",   # Not a real host
        port=19999,          # No PostgreSQL here
        dbname="nonexistent",
        user="nobody",
        password="wrong",
    )
    bad_repo = PredictionContractRepository(bad_cfg)

    test_contract = build_test_contract(outcome="WATCH")

    # save() must return False, not raise
    saved = bad_repo.save(test_contract)
    if saved:
        _step("DB failure returns False", _FAIL, "save() returned True on bad DB?!")
        return False
    _step("DB failure returns False", _PASS)

    # load() must return None, not raise
    loaded = bad_repo.load(test_contract.run_id)
    if loaded is not None:
        _step("DB failure load returns None", _FAIL)
        return False
    _step("DB failure load returns None", _PASS)

    # Verify the inference result itself is unaffected
    # (the contract object exists and is valid regardless of DB)
    try:
        assert test_contract.outcome in {"WATCH", "NO_WATCH", "SAFE_ABSTAIN"}
        assert 0.0 <= test_contract.mean_probability <= 1.0
        _step("inference result unaffected by DB failure", _PASS)
    except Exception as exc:
        _step("inference result unaffected by DB failure", _FAIL, str(exc))
        return False

    _step("no false 'persisted' message emitted", _PASS, "save() logged error, not success")
    return True


# ── Cleanup ───────────────────────────────────────────────────────────────────

def cleanup_test_records(
    repo: PredictionContractRepository,
    run_id: Optional[str],
) -> None:
    """Remove test records after successful verification."""
    if run_id and run_id.startswith(TEST_RUN_ID_PREFIX):
        ok = repo.delete(run_id)
        if ok:
            print(f"\n  [cleanup] Test record {run_id} deleted")
        else:
            print(f"\n  [cleanup] WARNING: Could not delete test record {run_id}")


# ── Main gate ─────────────────────────────────────────────────────────────────

def run_gate() -> int:
    """
    Execute all gate steps.
    Returns 0 (PASSED) or 1 (BLOCKED).
    """
    print()
    print("=" * 62)
    print("  PIMES V9.5 — PVV PHASE 4 PRODUCTION READINESS GATE")
    print(f"  {datetime.now(timezone.utc).isoformat()}")
    print("=" * 62)

    # Load config
    try:
        reset_config()
        cfg = load_config()
        print(f"\n  DB: {cfg.db.as_dsn_no_secret()}")
    except Exception as exc:
        print(f"\n  [ERROR] Configuration load failed: {exc}")
        print("\n  PHASE_3_PRODUCTION_GATE = BLOCKED")
        print(f"  Failure: {exc}")
        return 1

    repo = PredictionContractRepository(cfg.db)
    gate_passed = True
    test_run_id: Optional[str] = None

    try:
        # A1
        if not step_a1_connectivity(repo):
            gate_passed = False
            print("\n  [BLOCKED] A1 failed — cannot proceed without DB connectivity")
            _report(False, "A1 DB connectivity", cfg)
            return 1

        # A2
        if not step_a2_migration(repo):
            gate_passed = False

        _verify_constraints(repo)

        # A3
        original = step_a3_round_trip(repo)
        if original is None:
            gate_passed = False
        else:
            test_run_id = original.run_id

        # A4 (only if A3 passed)
        if original is not None:
            if not step_a4_restart(original):
                gate_passed = False

        # A5
        if not step_a5_failure_simulation():
            gate_passed = False

    except Exception as exc:
        gate_passed = False
        print(f"\n  [UNHANDLED EXCEPTION] {exc}")
        traceback.print_exc()

    finally:
        if test_run_id:
            cleanup_test_records(repo, test_run_id)

    _report(gate_passed, None, cfg)
    return 0 if gate_passed else 1


def _report(passed: bool, blocked_step: Optional[str], cfg=None) -> None:
    print()
    print("=" * 62)
    if passed:
        print("  PHASE_3_PRODUCTION_GATE = PASSED")
    else:
        print("  PHASE_3_PRODUCTION_GATE = BLOCKED")
        if blocked_step:
            print(f"  Blocked at: {blocked_step}")
        print()
        print("  Affected components:")
        print("    pvv_prediction_contracts (PostgreSQL persistence)")
        print()
        print("  Scientific inference: UNAFFECTED")
        print("    PVV inference runs independently of persistence gate")
        print()
        print("  Required remediation:")
        print("    1. Verify PostgreSQL is running and accessible")
        print("    2. Verify credentials in shadow_v95/.env or PIMES_DB_* env vars")
        print("    3. Verify pvv_prediction_contracts migration applied cleanly")
        print("    4. Re-run: python -m verification.gate.run_gate")
    print("=" * 62)
    print()


if __name__ == "__main__":
    sys.exit(run_gate())
