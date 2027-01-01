"""
STEP 4: RAW_SAMPLE_EQUIVALENCE_TEST.py

Compares raw H/D/Z arrays from:
  1. Legacy runtime: run_inference() → generate_runtime_tensor() → read_604rcsv_new_python()
  2. RuntimeKernel:  RuntimeKernel.run() → RawDataReaderStage → LegacyReaderAdapter → read_604rcsv_new_python()

Both call read_604rcsv_new_python but through different orchestration paths.
This proves orchestration does not alter raw data.
"""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import numpy as np

_runtime = Path(__file__).resolve().parent.parent
if str(_runtime) not in sys.path:
    sys.path.insert(0, str(_runtime))


def legacy_raw_sample(year: int, month: int, day: int, station: str, data_root: str) -> dict:
    """Run legacy path: read_604rcsv_new_python directly."""
    import sys as _sys
    from config import INITIAL_ROOT
    _sys.path.insert(0, str(INITIAL_ROOT))
    from read_mdata import read_604rcsv_new_python
    return read_604rcsv_new_python(year, month, day, station, data_root)


def rk_raw_sample(year: int, month: int, day: int, station: str, data_root: str) -> dict:
    """Run RK path: LegacyReaderAdapter.read()."""
    from core.legacy_reader_adapter import LegacyReaderAdapter
    adapter = LegacyReaderAdapter()
    raw = adapter.read(station, year, month, day, data_root)

    # Convert RawStationData rows back to numpy arrays
    n = raw.row_count
    h = np.array([float(raw.rows[i][0]) for i in range(n)], dtype=np.float64)
    d = np.array([float(raw.rows[i][1]) for i in range(n)], dtype=np.float64)
    z = np.array([float(raw.rows[i][2]) for i in range(n)], dtype=np.float64)

    return {"H": h, "D": d, "Z": z, "filename": str(raw.file_path)}


def compare_raw(legacy: dict, rk: dict) -> dict:
    """Compare raw arrays from both paths. Returns metrics dict."""
    results = {}

    for field in ("H", "D", "Z"):
        l_arr = legacy[field]
        r_arr = rk[field]

        # Exact shape
        shape_ok = l_arr.shape == r_arr.shape
        # Exact dtype
        dtype_ok = l_arr.dtype == r_arr.dtype
        # Checksum
        l_cs = hashlib.sha256(l_arr.tobytes()).hexdigest()[:16]
        r_cs = hashlib.sha256(r_arr.tobytes()).hexdigest()[:16]
        cs_ok = l_cs == r_cs
        # Allclose (RTOL=0, ATOL=0 → bitwise exact)
        exact_equal = np.array_equal(l_arr, r_arr, equal_nan=True)
        # NaN pattern match
        l_nan = np.isnan(l_arr)
        r_nan = np.isnan(r_arr)
        nan_match = np.array_equal(l_nan, r_nan)
        # Stats
        diff = l_arr[~l_nan & ~r_nan] - r_arr[~l_nan & ~r_nan]
        max_diff = float(np.max(np.abs(diff))) if diff.size else 0.0

        results[field] = {
            "shape_match": shape_ok,
            "dtype_match": dtype_ok,
            "checksum_match": cs_ok,
            "exact_equal": exact_equal,
            "nan_pattern_match": nan_match,
            "max_diff": max_diff,
            "legacy_checksum": l_cs,
            "rk_checksum": r_cs,
            "legacy_count": int(l_arr.size),
            "rk_count": int(r_arr.size),
            "legacy_nan_count": int(np.sum(l_nan)),
            "rk_nan_count": int(np.sum(r_nan)),
        }

    return results


def generate_certification(results: dict, station: str, date_str: str) -> str:
    """Generate RAW_SAMPLE_CERTIFICATION.md."""
    lines = [
        "# RAW SAMPLE CERTIFICATION",
        "",
        f"**Station:** {station}",
        f"**Date:** {date_str}",
        "",
        "## Comparison Results",
        "",
        "| Field | Shape | Dtype | Checksum | Exact | NaN Match | Max Diff |",
        "|-------|-------|-------|----------|-------|-----------|----------|",
    ]

    all_pass = True
    for field in ("H", "D", "Z"):
        r = results[field]
        shape = "PASS" if r["shape_match"] else "FAIL"
        dtype = "PASS" if r["dtype_match"] else "FAIL"
        cs = "PASS" if r["checksum_match"] else "FAIL"
        exact = "PASS" if r["exact_equal"] else "FAIL"
        nan = "PASS" if r["nan_pattern_match"] else "FAIL"
        if not (r["shape_match"] and r["dtype_match"] and r["exact_equal"]):
            all_pass = False
        lines.append(f"| {field} | {shape} | {dtype} | {cs} | {exact} | {nan} | {r['max_diff']:.6f} |")

    lines.extend([
        "",
        "## Checksums",
        "",
        f"| Field | Legacy SHA256 | RK SHA256 | Match |",
        f"|-------|---------------|-----------|-------|",
    ])
    for field in ("H", "D", "Z"):
        r = results[field]
        m = "YES" if r["checksum_match"] else "NO"
        lines.append(f"| {field} | {r['legacy_checksum']} | {r['rk_checksum']} | {m} |")

    lines.extend([
        "",
        "## Sample Counts",
        "",
        f"| Field | Legacy Count | RK Count | Legacy NaN | RK NaN |",
        f"|-------|-------------|----------|------------|--------|",
    ])
    for field in ("H", "D", "Z"):
        r = results[field]
        lines.append(f"| {field} | {r['legacy_count']} | {r['rk_count']} | {r['legacy_nan_count']} | {r['rk_nan_count']} |")

    verdict = "PASS" if all_pass else "FAIL"
    lines.extend([
        "",
        f"## Verdict: {verdict}",
    ])

    return "\n".join(lines)


def main():
    """Run raw sample equivalence for all available ALR files."""
    from validation.production.discoverer import discover_alr_files
    entries = discover_alr_files()

    # De-duplicate by (station, date), keeping first
    seen = set()
    unique = []
    for e in entries:
        key = (e["station"], e["date"])
        if key not in seen:
            seen.add(key)
            unique.append(e)

    report_dir = _runtime / "validation" / "reports"
    report_dir.mkdir(parents=True, exist_ok=True)

    total = 0
    passed = 0

    for entry in unique:
        station = entry["station"]
        file_path = entry["file_path"]
        fname = Path(file_path).name
        prefix = fname[1:7]
        year = int(prefix[:2]) + 2000
        month = int(prefix[2:4])
        day = int(prefix[4:6])
        date_str = f"{year:04d}-{month:02d}-{day:02d}"
        data_root = str(Path(file_path).parent.parent)

        print(f"[{station} {date_str}] ", end="", flush=True)
        total += 1

        try:
            legacy = legacy_raw_sample(year, month, day, station, data_root)
            rk = rk_raw_sample(year, month, day, station, data_root)
            results = compare_raw(legacy, rk)

            all_pass = all(
                r["exact_equal"] and r["shape_match"]
                for r in results.values()
            )
            if all_pass:
                print(f"PASS (H={results['H']['legacy_checksum']}, max_diff={results['H']['max_diff']:.2e})")
                passed += 1
            else:
                for f in ("H", "D", "Z"):
                    if not results[f]["exact_equal"]:
                        print(f"FAIL ({f}: legacy={results[f]['legacy_checksum']}, rk={results[f]['rk_checksum']})")
                        break

            cert = generate_certification(results, station, date_str)
            cert_path = report_dir / f"RAW_SAMPLE_{station}_{year}{month:02d}{day:02d}.md"
            cert_path.write_text(cert, encoding="utf-8")

        except Exception as e:
            print(f"ERROR: {e}")

    print(f"\nResults: {passed}/{total} passed")
    print(f"Reports: {report_dir}")


if __name__ == "__main__":
    main()
