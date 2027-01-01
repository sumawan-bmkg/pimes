#!/usr/bin/env python3
"""
PSEP Dual Execution Orchestrator — runs dual execution for station-days.

Usage: python -m validation.psep.dual_orchestrator --station ALR --date 2024-01-01
       python -m validation.psep.dual_orchestrator --all-stations --date-range 2024-01-01 2024-01-07
"""
import os, sys, json, time, csv, glob, uuid
from pathlib import Path
from datetime import datetime, timedelta
from typing import List, Optional

RUNTIME = "/opt/pimes/laws/runtime"
sys.path.insert(0, os.path.dirname(__file__))
from config import PSEP_DIR, PIMES_STATIONS, save_json, now_utc, timestamp_s
from dual_execution import LegacyPipelineWrapper, RuntimeKernelWrapper, provenance

DUAL_DIR = os.path.join(PSEP_DIR, "dual_execution")

# ── Data Locator ─────────────────────────────────────────
def find_raw_data(station: str, date: str) -> Optional[str]:
    """Find BMKG raw data for a station+date from repository or data dirs."""
    candidates = [
        f"/opt/pimes/repository/staging/{station}/{date}",
        f"/opt/pimes/data/raw/{station}",
        f"/opt/pimes/data/processed/{station}",
        f"/opt/pimes/data/{station}",
    ]
    for c in candidates:
        for ext in [".txt", ".csv", ".h5", ".npy"]:
            p = Path(c + ext)
            if p.exists(): return str(p)
        # Try dir
        p = Path(c)
        if p.exists() and p.is_dir():
            files = sorted(p.glob("*"))
            if files: return str(files[0])
    return None

def list_station_days() -> List[dict]:
    """List all available station-days from RDMC + data dir."""
    items = []
    for station in PIMES_STATIONS:
        for d in ["/opt/pimes/data/raw", "/opt/pimes/repository/staging"]:
            base = Path(d) / station
            if base.exists():
                for f in sorted(base.iterdir()):
                    items.append({"station": station, "path": str(f), "date": f.stem[:10]})
    return items

# ── Single Dual Execution ───────────────────────────────
def execute_dual(station: str, date: str, raw_path: Optional[str] = None) -> dict:
    """Run both pipelines on the same raw data. Capture all artifacts."""
    run_id = str(uuid.uuid4())
    run_dir = os.path.join(DUAL_DIR, "runs", run_id)
    os.makedirs(run_dir, exist_ok=True)
    
    result = {
        "run_id": run_id,
        "station": station, "date": date,
        "timestamp": now_utc(),
        "pipeline_uuid": provenance.pipeline_uuid,
    }
    
    # Pipeline A: Legacy
    t0 = timestamp_s()
    legacy = LegacyPipelineWrapper()
    try:
        legacy_artifacts = legacy.run(raw_path or "", station, 2.0, -10.0)
        legacy_report = legacy.finalize()
        result["legacy"] = {
            "artifacts": len(legacy_report["artifacts"]),
            "timing": timestamp_s() - t0,
            "status": "complete",
        }
    except Exception as e:
        result["legacy"] = {"status": "error", "error": str(e)[:200]}
    t_legacy = timestamp_s()
    
    # Pipeline B: RuntimeKernel
    t0 = timestamp_s()
    runtime = RuntimeKernelWrapper()
    try:
        runtime_artifacts = runtime.run(raw_path or "", station, 2.0, -10.0)
        runtime_report = runtime.finalize()
        result["runtime_kernel"] = {
            "artifacts": len(runtime_report["artifacts"]),
            "timing": timestamp_s() - t0,
            "status": "complete",
        }
    except Exception as e:
        result["runtime_kernel"] = {"status": "error", "error": str(e)[:200]}
    
    result["total_time"] = timestamp_s() - t_legacy
    result["dual_complete"] = result["legacy"].get("status") == "complete" and result["runtime_kernel"].get("status") == "complete"
    
    save_json(os.path.join(run_dir, "result.json"), result)
    return result

# ── Batch Execution ──────────────────────────────────────
def batch_execute(stations: List[str], dates: List[str]) -> List[dict]:
    """Execute dual pipeline for multiple station-days."""
    results = []
    total = len(stations) * len(dates)
    for i, station in enumerate(stations):
        for date in dates:
            raw_path = find_raw_data(station, date)
            print(f"[{i+1}/{total}] {station} {date}  {'found' if raw_path else 'NO DATA'}")
            r = execute_dual(station, date, raw_path)
            results.append(r)
    return results

# ── CLI ──────────────────────────────────────────────────
def main():
    import argparse
    parser = argparse.ArgumentParser(description="PSEP Dual Execution Orchestrator")
    parser.add_argument("--station", type=str, default=None, help="Single station")
    parser.add_argument("--date", type=str, default=None, help="Single date (YYYY-MM-DD)")
    parser.add_argument("--all-stations", action="store_true", help="All PIMES stations")
    parser.add_argument("--date-range", nargs=2, type=str, default=None, help="Date range start end")
    parser.add_argument("--list-available", action="store_true", help="List available station-days")
    args = parser.parse_args()
    
    if args.list_available:
        items = list_station_days()
        print(f"Available station-days: {len(items)}")
        for item in items[:20]:
            print(f"  {item['station']} {item['date']} -> {item['path']}")
        return
    
    if args.station and args.date:
        raw_path = find_raw_data(args.station, args.date)
        if not raw_path:
            print(f"No data for {args.station} {args.date}")
            return
        result = execute_dual(args.station, args.date, raw_path)
        print(json.dumps(result, indent=2))
        return
    
    if args.all_stations:
        stations = PIMES_STATIONS
        if args.date_range:
            start = datetime.strptime(args.date_range[0], "%Y-%m-%d")
            end = datetime.strptime(args.date_range[1], "%Y-%m-%d")
            dates = [(start + timedelta(days=d)).strftime("%Y-%m-%d") for d in range((end - start).days + 1)]
        elif args.date:
            dates = [args.date]
        else:
            dates = ["2024-01-01"]
        
        results = batch_execute(stations, dates)
        summary = {
            "total": len(results),
            "complete": sum(1 for r in results if r.get("dual_complete")),
            "failed": sum(1 for r in results if not r.get("dual_complete")),
        }
        save_json(os.path.join(DUAL_DIR, "batch_summary.json"), summary)
        print(f"Batch complete: {summary['complete']}/{summary['total']} dual executions")
        return
    
    parser.print_help()

if __name__ == "__main__":
    main()
