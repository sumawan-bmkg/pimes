#!/usr/bin/env python3
"""
Idempotent NOAA SWPC (Kp & Kyoto Dst) ingestion script for
public.geomagnetic_space_weather_daily (PostgreSQL pocc).

SAFETY DEFAULTS:
- Default mode is --dry-run (zero DB mutations).
- Writes occur ONLY when --apply is explicitly passed.
- Does NOT modify or remove the static (2.7, -12.0) fallback in
  laws_stlaf_production_runner.py:89-91.
- Never prints credentials, tokens, or .pgpass contents.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import urllib.error
import urllib.request
from collections import defaultdict
from datetime import datetime, timezone
from statistics import mean
from typing import Any

NOAA_KP_URL = "https://services.swpc.noaa.gov/products/noaa-planetary-k-index.json"
NOAA_DST_URL = "https://services.swpc.noaa.gov/products/kyoto-dst.json"
GFZ_OPTIONAL_URL = "https://kp.gfz-potsdam.de/app/json/"
SOURCE_NAME = "NOAA_SWPC_KYOTO_DST"

UPSERT_SQL = """
INSERT INTO public.geomagnetic_space_weather_daily (
    observation_date_utc,
    timestamp_utc,
    kp,
    dst,
    kp_min,
    kp_max,
    kp_mean,
    dst_min,
    dst_max,
    dst_mean,
    source,
    source_timestamp,
    ingested_at,
    data_quality,
    provenance_hash
) VALUES (
    %(observation_date_utc)s,
    %(timestamp_utc)s,
    %(kp)s,
    %(dst)s,
    %(kp_min)s,
    %(kp_max)s,
    %(kp_mean)s,
    %(dst_min)s,
    %(dst_max)s,
    %(dst_mean)s,
    %(source)s,
    %(source_timestamp)s,
    NOW(),
    %(data_quality)s,
    %(provenance_hash)s
)
ON CONFLICT (observation_date_utc) DO UPDATE SET
    timestamp_utc = EXCLUDED.timestamp_utc,
    kp = EXCLUDED.kp,
    dst = EXCLUDED.dst,
    kp_min = EXCLUDED.kp_min,
    kp_max = EXCLUDED.kp_max,
    kp_mean = EXCLUDED.kp_mean,
    dst_min = EXCLUDED.dst_min,
    dst_max = EXCLUDED.dst_max,
    dst_mean = EXCLUDED.dst_mean,
    source = EXCLUDED.source,
    source_timestamp = EXCLUDED.source_timestamp,
    ingested_at = NOW(),
    data_quality = EXCLUDED.data_quality,
    provenance_hash = EXCLUDED.provenance_hash;
""".strip()


def fetch_json(url: str, timeout: float) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": "PIMES-V9.5R-GeomagIngest/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def parse_iso_utc(value: str) -> datetime:
    cleaned = value.strip().replace("Z", "+00:00")
    dt = datetime.fromisoformat(cleaned)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def extract_records(payload: Any, field_name: str) -> list[tuple[datetime, float]]:
    """Support NOAA list[dict] format (and fallback list[list] with header)."""
    out: list[tuple[datetime, float]] = []
    if not isinstance(payload, list) or not payload:
        return out

    if isinstance(payload[0], dict):
        for item in payload:
            if not isinstance(item, dict):
                continue
            ts_raw = item.get("time_tag")
            val_raw = item.get(field_name)
            if ts_raw is None or val_raw is None:
                continue
            try:
                out.append((parse_iso_utc(str(ts_raw)), float(val_raw)))
            except (TypeError, ValueError):
                continue
    elif isinstance(payload[0], list):
        header = [str(h) for h in payload[0]]
        if "time_tag" not in header or field_name not in header:
            return out
        ti = header.index("time_tag")
        vi = header.index(field_name)
        for row in payload[1:]:
            if not isinstance(row, list) or len(row) <= max(ti, vi):
                continue
            try:
                out.append((parse_iso_utc(str(row[ti])), float(row[vi])))
            except (TypeError, ValueError):
                continue
    return out


def compute_provenance_hash(row: dict[str, Any]) -> str:
    canonical = json.dumps(
        {
            "observation_date_utc": row["observation_date_utc"],
            "kp": row["kp"],
            "kp_min": row["kp_min"],
            "kp_max": row["kp_max"],
            "kp_mean": row["kp_mean"],
            "dst": row["dst"],
            "dst_min": row["dst_min"],
            "dst_max": row["dst_max"],
            "dst_mean": row["dst_mean"],
            "source": row["source"],
            "source_timestamp": row["source_timestamp"],
            "data_quality": row["data_quality"],
        },
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def aggregate_daily(
    kp_records: list[tuple[datetime, float]],
    dst_records: list[tuple[datetime, float]],
    limit_days: int | None = None,
) -> list[dict[str, Any]]:
    kp_by_date: dict[str, list[tuple[datetime, float]]] = defaultdict(list)
    dst_by_date: dict[str, list[tuple[datetime, float]]] = defaultdict(list)

    for dt, val in kp_records:
        kp_by_date[dt.date().isoformat()].append((dt, val))
    for dt, val in dst_records:
        dst_by_date[dt.date().isoformat()].append((dt, val))

    all_dates = sorted(set(kp_by_date.keys()) | set(dst_by_date.keys()))
    if limit_days is not None and limit_days > 0:
        all_dates = all_dates[-limit_days:]

    rows: list[dict[str, Any]] = []
    for d in all_dates:
        k_items = sorted(kp_by_date.get(d, []), key=lambda x: x[0])
        d_items = sorted(dst_by_date.get(d, []), key=lambda x: x[0])
        k_vals = [v for _, v in k_items]
        d_vals = [v for _, v in d_items]
        ts_candidates = [dt for dt, _ in k_items] + [dt for dt, _ in d_items]
        latest_ts = max(ts_candidates).isoformat() if ts_candidates else None

        quality = "VERIFIED" if (k_vals and d_vals) else "PARTIAL"
        row: dict[str, Any] = {
            "observation_date_utc": d,
            "timestamp_utc": latest_ts,
            "kp": round(k_items[-1][1], 4) if k_items else None,
            "kp_min": round(min(k_vals), 4) if k_vals else None,
            "kp_max": round(max(k_vals), 4) if k_vals else None,
            "kp_mean": round(mean(k_vals), 4) if k_vals else None,
            "dst": round(d_items[-1][1], 4) if d_items else None,
            "dst_min": round(min(d_vals), 4) if d_vals else None,
            "dst_max": round(max(d_vals), 4) if d_vals else None,
            "dst_mean": round(mean(d_vals), 4) if d_vals else None,
            "source": SOURCE_NAME,
            "source_timestamp": latest_ts,
            "data_quality": quality,
        }
        row["provenance_hash"] = compute_provenance_hash(row)
        rows.append(row)
    return rows


def probe_optional_gfz(timeout: float) -> str:
    try:
        req = urllib.request.Request(
            GFZ_OPTIONAL_URL,
            method="HEAD",
            headers={"User-Agent": "PIMES-V9.5R-GeomagIngest/1.0"},
        )
        with urllib.request.urlopen(req, timeout=min(timeout, 3.0)) as resp:
            return f"HTTP_{resp.status}"
    except Exception as exc:
        return f"UNAVAILABLE({type(exc).__name__})"


def apply_rows(rows: list[dict[str, Any]], host: str, port: int, dbname: str, user: str) -> int:
    import psycopg2

    conn = psycopg2.connect(host=host, port=port, dbname=dbname, user=user)
    try:
        with conn:
            with conn.cursor() as cur:
                for row in rows:
                    cur.execute(UPSERT_SQL, row)
        return len(rows)
    finally:
        conn.close()


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Idempotent NOAA SWPC (Kp & Kyoto Dst) ingest for geomagnetic_space_weather_daily."
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="Preview aggregated rows without DB writes (default).")
    mode.add_argument("--apply", action="store_true", help="Upsert rows into public.geomagnetic_space_weather_daily.")
    parser.add_argument("--limit-days", type=int, default=0, help="Keep only the most recent N UTC dates (0 = all).")
    parser.add_argument("--timeout", type=float, default=10.0, help="HTTP request timeout in seconds.")
    parser.add_argument("--check-gfz", action="store_true", help="Optional HEAD probe to GFZ fallback host.")
    parser.add_argument("--db-host", default=os.environ.get("PGHOST", "127.0.0.1"))
    parser.add_argument("--db-port", type=int, default=int(os.environ.get("PGPORT", "5432")))
    parser.add_argument("--db-name", default=os.environ.get("PGDATABASE", "pocc"))
    parser.add_argument("--db-user", default=os.environ.get("PGUSER", "bmkg"))
    args = parser.parse_args()

    do_apply = bool(args.apply)
    limit_days = args.limit_days if args.limit_days > 0 else None

    try:
        kp_payload = fetch_json(NOAA_KP_URL, timeout=args.timeout)
        dst_payload = fetch_json(NOAA_DST_URL, timeout=args.timeout)
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        print(f"ERROR: failed to fetch NOAA SWPC payloads: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2

    kp_records = extract_records(kp_payload, "Kp")
    dst_records = extract_records(dst_payload, "dst")
    rows = aggregate_daily(kp_records, dst_records, limit_days=limit_days)

    if not rows:
        print("ERROR: no daily rows aggregated from NOAA SWPC payloads.", file=sys.stderr)
        return 3

    gfz_status = probe_optional_gfz(args.timeout) if args.check_gfz else "SKIPPED"
    verified_cnt = sum(1 for r in rows if r["data_quality"] == "VERIFIED")
    partial_cnt = sum(1 for r in rows if r["data_quality"] == "PARTIAL")

    summary = {
        "mode": "APPLY" if do_apply else "DRY_RUN",
        "kp_records": len(kp_records),
        "dst_records": len(dst_records),
        "daily_rows": len(rows),
        "date_min": rows[0]["observation_date_utc"],
        "date_max": rows[-1]["observation_date_utc"],
        "verified_days": verified_cnt,
        "partial_days": partial_cnt,
        "source": SOURCE_NAME,
        "gfz_optional_status": gfz_status,
    }
    print(json.dumps(summary, indent=2))

    if not do_apply:
        print("--- SAMPLE_ROWS_PREVIEW ---")
        for r in rows[:3] + (rows[-2:] if len(rows) > 3 else []):
            print(
                f"{r['observation_date_utc']} kp={r['kp']} (min={r['kp_min']},max={r['kp_max']},mean={r['kp_mean']}) "
                f"dst={r['dst']} (min={r['dst_min']},max={r['dst_max']},mean={r['dst_mean']}) "
                f"quality={r['data_quality']} sha256={r['provenance_hash'][:16]}..."
            )
        print("--- SQL_PREVIEW ---")
        print("INSERT INTO public.geomagnetic_space_weather_daily (...) VALUES (...) ON CONFLICT (observation_date_utc) DO UPDATE SET ...;")
        print("DB_MUTATIONS=0")
        return 0

    written = apply_rows(rows, args.db_host, args.db_port, args.db_name, args.db_user)
    print(f"DB_UPSERTED_ROWS={written}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
