#!/usr/bin/env python3
"""
verification/gate/run_gate_local.py — Local gate (Windows-compatible, no live DB).

PIMES V9.5 / PVV Phase 4

Exercises ALL gate logic using in-memory mocks and the actual module imports.
This gate validates:
  1. All modules import cleanly
  2. PredictionContract creates and validates correctly
  3. PredictionContract is truly immutable (frozen=True)
  4. UTC timestamp enforcement works
  5. to_dict() / from_dict() round-trip is lossless
  6. Repository save() returns False (not raise) when DB unavailable
  7. Repository load() returns None (not raise) when DB unavailable
  8. Inference result is unaffected by DB failure
  9. Config loads without error (no live DB needed)
 10. BMKG client rejects unknown endpoints (whitelist enforced)
 11. AcquisitionStatus has no prohibited values
 12. PayloadStorage SHA-256 is deterministic
 13. PayloadStorage deduplication logic

Usage:
  cd D:\\opt\\pimes
  python -m verification.gate.run_gate_local
"""

from __future__ import annotations

import hashlib
import sys
import tempfile
import traceback
from datetime import datetime, timezone, timedelta
from pathlib import Path

_HERE = Path(__file__).parent
_PROJECT_ROOT = _HERE.parent.parent
sys.path.insert(0, str(_PROJECT_ROOT))

_PASS = "PASS"
_FAIL = "FAIL"
_results: list[tuple[str, str, str]] = []


def _check(label: str, condition: bool, detail: str = "") -> bool:
    status = _PASS if condition else _FAIL
    _results.append((label, status, detail))
    icon = "+" if condition else "-"
    print(f"  [{icon}] {label:<52} {status}" + (f" - {detail}" if detail else ""))
    return condition


def _run_section(title: str) -> None:
    print(f"\n[{title}]")


# ── 1. Import checks ──────────────────────────────────────────────────────────

def check_imports() -> bool:
    _run_section("1. MODULE IMPORTS")
    all_ok = True
    modules = [
        "verification",
        "verification.config",
        "verification.contract",
        "verification.repository",
        "verification.scheduler",
        "verification.bmkg.models",
        "verification.bmkg.client",
        "verification.bmkg.storage",
        "verification.bmkg.acquisition",
    ]
    for mod in modules:
        try:
            __import__(mod)
            all_ok &= _check(f"import {mod}", True)
        except Exception as exc:
            all_ok &= _check(f"import {mod}", False, str(exc)[:60])
    return all_ok


# ── 2. Contract creation and validation ───────────────────────────────────────

def check_contract() -> bool:
    _run_section("2. PREDICTION CONTRACT")
    from verification.contract import (
        PredictionContract, build_contract, build_test_contract,
        make_run_id, make_test_run_id,
        FROZEN_TAU_GLOBAL, FROZEN_MODEL_SHA256, FROZEN_MODEL_VERSION,
        TEST_RUN_ID_PREFIX, VALID_OUTCOMES,
    )
    all_ok = True

    # Valid contract
    try:
        now = datetime.now(timezone.utc)
        c = build_contract(
            station_count=24,
            positive_count=0,
            mean_probability=0.123,
            max_probability=0.345,
            outcome="NO_WATCH",
        )
        all_ok &= _check("build_contract(NO_WATCH)", True)
        all_ok &= _check("run_id starts with PVV-", c.run_id.startswith("PVV-"))
        all_ok &= _check("issued_at is UTC-aware", c.issued_at.tzinfo is not None)
        all_ok &= _check("window_end > window_start", c.window_end > c.window_start)
        all_ok &= _check("outcome=NO_WATCH stored", c.outcome == "NO_WATCH")
        all_ok &= _check("mean_prob=0.123", abs(c.mean_probability - 0.123) < 1e-9)
    except Exception as exc:
        all_ok &= _check("build_contract", False, str(exc)[:80])

    # All outcomes
    for outcome in sorted(VALID_OUTCOMES):
        try:
            c = build_contract(24, 2, 0.4, 0.8, outcome)
            all_ok &= _check(f"build_contract({outcome})", c.outcome == outcome)
        except Exception as exc:
            all_ok &= _check(f"build_contract({outcome})", False, str(exc)[:60])

    # Immutability
    try:
        c = build_test_contract()
        raised = False
        try:
            c.outcome = "TAMPERED"  # type: ignore
        except (AttributeError, TypeError):
            raised = True
        all_ok &= _check("frozen: cannot set outcome", raised)
    except Exception as exc:
        all_ok &= _check("frozen test", False, str(exc)[:60])

    # UTC enforcement
    try:
        naive_dt = datetime(2026, 8, 26, 17, 0, 0)  # no tzinfo
        raised = False
        try:
            PredictionContract(
                run_id="PVV-TEST-abc",
                issued_at=naive_dt,
                window_start=datetime.now(timezone.utc),
                window_end=datetime.now(timezone.utc) + timedelta(hours=24),
                prediction_window_hours=24, station_count=24, positive_count=0,
                mean_probability=0.1, max_probability=0.2,
                tau_global=FROZEN_TAU_GLOBAL, model_sha256=FROZEN_MODEL_SHA256,
                model_version=FROZEN_MODEL_VERSION, outcome="NO_WATCH",
            )
        except ValueError:
            raised = True
        all_ok &= _check("naive datetime rejected", raised)
    except Exception as exc:
        all_ok &= _check("naive datetime test", False, str(exc)[:60])

    # Invalid outcome
    try:
        raised = False
        try:
            build_contract(24, 0, 0.1, 0.2, "INVALID_OUTCOME")
        except ValueError:
            raised = True
        all_ok &= _check("invalid outcome rejected", raised)
    except Exception as exc:
        all_ok &= _check("invalid outcome test", False, str(exc)[:60])

    # Test contract
    try:
        tc = build_test_contract()
        all_ok &= _check("test contract is_test_record", tc.is_test_record)
        all_ok &= _check("test run_id has TEST- prefix", tc.run_id.startswith(TEST_RUN_ID_PREFIX))
    except Exception as exc:
        all_ok &= _check("test contract", False, str(exc)[:60])

    # Serialization round-trip
    try:
        original = build_test_contract(mean_probability=0.12345)
        d = original.to_dict()
        restored = PredictionContract.from_dict(d)
        all_ok &= _check("to_dict/from_dict round-trip", original.fields_equal(restored))
        all_ok &= _check("restored UTC-aware", restored.issued_at.tzinfo is not None)
    except Exception as exc:
        all_ok &= _check("serialization round-trip", False, str(exc)[:80])

    return all_ok


# ── 3. Repository failure isolation ──────────────────────────────────────────

def check_repository() -> bool:
    _run_section("3. REPOSITORY FAILURE ISOLATION")
    from verification.contract import build_test_contract
    from verification.config import DatabaseConfig
    from verification.repository import PredictionContractRepository
    all_ok = True

    bad_cfg = DatabaseConfig(
        host="127.0.0.2", port=19999, dbname="nonexistent",
        user="nobody", password="wrong",
    )
    repo = PredictionContractRepository(bad_cfg)
    contract = build_test_contract()

    # save() must return False, never raise
    try:
        result = repo.save(contract)
        all_ok &= _check("save() returns False on bad DB", result is False)
    except Exception as exc:
        all_ok &= _check("save() does NOT raise", False, str(exc)[:60])

    # load() must return None, never raise
    try:
        loaded = repo.load(contract.run_id)
        all_ok &= _check("load() returns None on bad DB", loaded is None)
    except Exception as exc:
        all_ok &= _check("load() does NOT raise", False, str(exc)[:60])

    # Inference result unaffected
    try:
        _ = repo.save(contract)
        assert contract.outcome in {"WATCH", "NO_WATCH", "SAFE_ABSTAIN"}
        assert 0.0 <= contract.mean_probability <= 1.0
        all_ok &= _check("contract valid after DB failure", True)
    except Exception as exc:
        all_ok &= _check("contract valid after DB failure", False, str(exc)[:60])

    # health_check never leaks secrets
    try:
        h = repo.health_check()
        all_ok &= _check("health_check has 'status' key", "status" in h)
        all_ok &= _check("health_check has 'dsn_safe' key", "dsn_safe" in h)
        all_ok &= _check("dsn_safe has no password", "wrong" not in h.get("dsn_safe", ""))
    except Exception as exc:
        all_ok &= _check("health_check", False, str(exc)[:60])

    # DatabaseConfig repr hides password
    try:
        r = repr(bad_cfg)
        all_ok &= _check("config repr hides password", "wrong" not in r)
    except Exception as exc:
        all_ok &= _check("config repr", False, str(exc)[:60])

    return all_ok


# ── 4. BMKG models — no prohibited status values ──────────────────────────────

def check_bmkg_models() -> bool:
    _run_section("4. BMKG ACQUISITION MODELS")
    from verification.bmkg.models import AcquisitionStatus
    all_ok = True

    prohibited = {"VALID", "FAIL", "MATCHED", "UNMATCHED"}
    for member in AcquisitionStatus:
        ok = member.value not in prohibited
        all_ok &= _check(
            f"AcquisitionStatus.{member.name} not prohibited",
            ok,
            f"= {member.value!r}",
        )

    permitted = {"SUCCESS", "EMPTY", "TEMPORARY_FAILURE", "PERMANENT_FAILURE", "INVALID_RESPONSE"}
    actual = {m.value for m in AcquisitionStatus}
    all_ok &= _check("all permitted values present", permitted == actual)

    return all_ok


# ── 5. BMKG client whitelist ──────────────────────────────────────────────────

def check_bmkg_client() -> bool:
    _run_section("5. BMKG CLIENT WHITELIST")
    from verification.bmkg.client import BmkgHttpClient, KNOWN_ENDPOINTS
    from verification.config import BmkgConfig
    all_ok = True

    cfg = BmkgConfig()
    client = BmkgHttpClient(cfg)

    for ep in KNOWN_ENDPOINTS:
        try:
            url = client._endpoint_url(ep)
            all_ok &= _check(f"whitelist: {ep}", "bmkg.go.id" in url)
        except Exception as exc:
            all_ok &= _check(f"whitelist: {ep}", False, str(exc)[:60])

    for bad_ep in ["../../etc/passwd", "https://evil.com/data.json", ""]:
        try:
            raised = False
            try:
                client._endpoint_url(bad_ep)
            except (ValueError, KeyError):
                raised = True
            all_ok &= _check(f"rejected: {bad_ep[:30]!r}", raised)
        except Exception as exc:
            all_ok &= _check(f"rejected bad ep", False, str(exc)[:60])

    return all_ok


# ── 6. Payload storage — SHA-256 and dedup ────────────────────────────────────

def check_payload_storage() -> bool:
    _run_section("6. PAYLOAD STORAGE — SHA-256 + DEDUPLICATION")
    from verification.bmkg.storage import PayloadStorage, compute_sha256
    all_ok = True

    # SHA-256 determinism
    data = b"BMKG test payload"
    h1 = compute_sha256(data)
    h2 = compute_sha256(data)
    all_ok &= _check("SHA-256 deterministic", h1 == h2)
    all_ok &= _check("SHA-256 length 64", len(h1) == 64)
    expected = hashlib.sha256(data).hexdigest()
    all_ok &= _check("SHA-256 matches stdlib", h1 == expected)
    all_ok &= _check("different data -> different hash",
                     compute_sha256(b"hello") != compute_sha256(b"world"))

    with tempfile.TemporaryDirectory() as tmp:
        archive = Path(tmp) / "bmkg"
        storage = PayloadStorage(archive)
        now = datetime.now(timezone.utc)

        # First preserve
        payload = b"earthquake payload A"
        hash1, ref1, deduped1 = storage.preserve(payload, now, "autogempa", "acq001")
        all_ok &= _check("first preserve not deduped", not deduped1)
        all_ok &= _check("first preserve has hash", len(hash1) == 64)
        all_ok &= _check("first preserve has ref", ref1 != "")

        # Second preserve — same payload
        hash2, ref2, deduped2 = storage.preserve(payload, now, "autogempa", "acq002")
        all_ok &= _check("second preserve IS deduped", deduped2)
        all_ok &= _check("both hashes identical", hash1 == hash2)
        all_ok &= _check("refs identical (same file)", ref1 == ref2)

        # Third preserve — different payload
        payload_b = b"earthquake payload B (new event)"
        hash3, ref3, deduped3 = storage.preserve(payload_b, now, "autogempa", "acq003")
        all_ok &= _check("different payload not deduped", not deduped3)
        all_ok &= _check("different payload different ref", ref3 != ref1)

        # File count
        day_dir = archive / now.strftime("%Y/%m/%d")
        files = list(day_dir.glob("*.raw"))
        all_ok &= _check("only 2 raw files on disk (dedup worked)", len(files) == 2,
                         f"found {len(files)}")

        # Load
        loaded = storage.load(ref1)
        all_ok &= _check("load returns original bytes", loaded == payload)

        # Verify hash
        all_ok &= _check("verify_hash passes for correct hash",
                         storage.verify_hash(ref1, hash1))
        all_ok &= _check("verify_hash fails for wrong hash",
                         not storage.verify_hash(ref1, "a" * 64))

    return all_ok


# ── 7. Config loads cleanly ───────────────────────────────────────────────────

def check_config() -> bool:
    _run_section("7. CONFIGURATION")
    from verification.config import reset_config, load_config
    all_ok = True
    try:
        reset_config()
        cfg = load_config()
        all_ok &= _check("config loads without error", True)
        all_ok &= _check("db.port is valid", 1 <= cfg.db.port <= 65535)
        all_ok &= _check("bmkg.base_url starts with https://",
                         cfg.bmkg.base_url.startswith("https://"))
        all_ok &= _check("pvv.prediction_window_hours in [1,168]",
                         1 <= cfg.pvv.prediction_window_hours <= 168)
        all_ok &= _check("config repr hides db password",
                         cfg.db.password not in repr(cfg.db))
        all_ok &= _check("dsn_safe no password",
                         cfg.db.password not in cfg.db.as_dsn_no_secret() or not cfg.db.password)
    except Exception as exc:
        all_ok &= _check("config load", False, str(exc)[:100])
    return all_ok


# ── 8. SQL migration files exist and are safe ─────────────────────────────────

def check_migrations() -> bool:
    _run_section("8. SQL MIGRATIONS")
    all_ok = True

    migrations = [
        _PROJECT_ROOT / "runtime/verification/migration_001_create_pvv_prediction_contracts.sql",
        _PROJECT_ROOT / "runtime/verification/migration_002_create_pvv_bmkg_acquisitions.sql",
    ]

    for m in migrations:
        all_ok &= _check(f"{m.name} exists", m.exists())
        if m.exists():
            sql = m.read_text(encoding="utf-8")
            all_ok &= _check(f"{m.name}: IF NOT EXISTS", "IF NOT EXISTS" in sql)
            all_ok &= _check(f"{m.name}: no DROP TABLE",
                             "DROP TABLE" not in sql.upper())
            all_ok &= _check(f"{m.name}: no TRUNCATE",
                             "TRUNCATE" not in sql.upper())

    return all_ok


# ── Main ──────────────────────────────────────────────────────────────────────

def run_local_gate() -> int:
    print()
    print("=" * 62)
    print("  PIMES V9.5 — PVV PHASE 4 LOCAL GATE (no live DB)")
    print(f"  {datetime.now(timezone.utc).isoformat()}")
    print("=" * 62)

    sections = [
        ("imports", check_imports),
        ("contract", check_contract),
        ("repository", check_repository),
        ("bmkg_models", check_bmkg_models),
        ("bmkg_client", check_bmkg_client),
        ("payload_storage", check_payload_storage),
        ("config", check_config),
        ("migrations", check_migrations),
    ]

    overall = True
    for _name, fn in sections:
        try:
            ok = fn()
        except Exception as exc:
            print(f"\n  [UNHANDLED] {fn.__name__}: {exc}")
            traceback.print_exc()
            ok = False
        overall = overall and ok

    # Summary
    passed = sum(1 for _, s, _ in _results if s == _PASS)
    failed = sum(1 for _, s, _ in _results if s == _FAIL)

    print()
    print("=" * 62)
    print(f"  Checks: {passed + failed}  Passed: {passed}  Failed: {failed}")
    print()

    if overall:
        print("  LOCAL_GATE = PASSED")
        print("  - All module logic verified without live database")
        print("  - Ready to deploy run_gate.py to Ubuntu server")
    else:
        print("  LOCAL_GATE = BLOCKED")
        if failed > 0:
            print("\n  Failed checks:")
            for label, status, detail in _results:
                if status == _FAIL:
                    print(f"    - {label}" + (f" - {detail}" if detail else ""))

    print("=" * 62)
    print()
    return 0 if overall else 1


if __name__ == "__main__":
    sys.exit(run_local_gate())
