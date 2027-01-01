#!/usr/bin/env python3
"""PSEP Phase 1+2 orchestrator — legacy vs RK, same data, full capture."""
import os, sys, json, time

sys.path.insert(0, "/opt/pimes/laws/runtime/validation/psep")
from config import save_json, now_utc, timestamp_s
from legacy_wiring import LegacyPipelineRunner
from runtime_wiring import RuntimeKernelRunner

def run_dual(station: str, raw_path: str, kp: float = 2.0, dst: float = -10.0):
    """Run both pipelines on same data, capture all artifacts."""
    print(f"\n{'='*60}")
    print(f"DUAL EXECUTION: {station} | {raw_path}")
    print(f"{'='*60}")
    
    # Pipeline A: Legacy
    print(f"\n[Pipeline A] Legacy Production...")
    t0 = time.time()
    legacy = LegacyPipelineRunner()
    result_a = legacy.run(raw_path, station, kp, dst)
    ta = time.time() - t0
    print(f"  Time: {ta:.2f}s")
    print(f"  Reader: {result_a.get('reader', {}).get('status', '?')}")
    if result_a.get('reader', {}).get('status') == 'error':
        print(f"  Reader Error: {result_a.get('reader', {}).get('detail', '')}")
    print(f"  Artifacts: {len(result_a.get('artifacts', []))}")
    
    # Pipeline B: RuntimeKernel
    print(f"\n[Pipeline B] RuntimeKernel...")
    t0 = time.time()
    runtime = RuntimeKernelRunner()
    result_b = runtime.run(raw_path, station, kp, dst)
    tb = time.time() - t0
    print(f"  Time: {tb:.2f}s")
    print(f"  Status: {result_b.get('status', '?')}")
    print(f"  Artifacts: {len(result_b.get('artifacts', []))}")
    
    # Summary
    return {
        "station": station, "raw_path": raw_path,
        "legacy": {"time_s": ta, "artifacts": len(result_a.get("artifacts", [])),
                   "reader": result_a.get("reader", {}).get("status"),
                   "inference": result_a.get("inference", {}).get("status")},
        "runtime": {"time_s": tb, "artifacts": len(result_b.get("artifacts", [])),
                    "status": result_b.get("status")},
        "result_a": result_a, "result_b": result_b,
    }

def main():
    # Phase 6: Single Station Certification — ALR 2026-06-11
    station = "ALR"
    raw_path = "/opt/pimes/data/raw/ALR/S260611.ALR"
    
    if not os.path.exists(raw_path):
        # Try alternative paths
        for alt in ["/opt/pimes/data/raw/ALR/Nowrec",
                     "/opt/pimes/data/processed/ALR"]:
            if os.path.exists(alt):
                raw_path = alt
                break
    
    print(f"Data path: {raw_path}")
    print(f"Exists: {os.path.exists(raw_path)}")
    
    result = run_dual(station, raw_path)
    
    # Save report
    report_dir = os.path.join(os.path.dirname(__file__), "reports")
    os.makedirs(report_dir, exist_ok=True)
    save_json(os.path.join(report_dir, "SINGLE_STATION_CERTIFICATION.json"), result)
    print(f"\nReport saved.")

if __name__ == "__main__":
    main()
