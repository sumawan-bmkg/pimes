#!/usr/bin/env python3
"""24-hour Burn-in Monitor — RC1 Ubuntu Production.
Runs pipeline every hour, collects metrics, writes CSV. No psutil needed."""

import sys
import os
import time
import csv
import json
import datetime
import signal

# ── Paths ──────────────────────────────────────────────────────────
RUNTIME = "/opt/pimes/laws/runtime"
LOG_DIR = os.path.join(RUNTIME, "validation", "burnin")
os.makedirs(LOG_DIR, exist_ok=True)

CSV_PATH = os.path.join(LOG_DIR, "burnin_log.csv")
STATUS_PATH = os.path.join(LOG_DIR, "burnin_status.json")
REPORT_PATH = os.path.join(LOG_DIR, "BURNIN_REPORT.md")

sys.path.insert(0, RUNTIME)
sys.path.insert(0, os.path.join(RUNTIME, "preprocessing_bundle", "core"))

# ── Config ─────────────────────────────────────────────────────────
INTERVAL_SECONDS = int(os.environ.get("BURNIN_INTERVAL", "3600"))
MAX_CYCLES = int(os.environ.get("BURNIN_CYCLES", "24"))
YEAR = int(os.environ.get("BURNIN_YEAR", "2026"))
MONTH = int(os.environ.get("BURNIN_MONTH", "6"))
DAY = int(os.environ.get("BURNIN_DAY", "11"))

running = True

def signal_handler(signum, frame):
    global running
    print(f"\n[burnin] Signal {signum} received. Shutting down after current cycle...")
    running = False

signal.signal(signal.SIGTERM, signal_handler)
signal.signal(signal.SIGINT, signal_handler)

# ── System helpers (no psutil) ─────────────────────────────────────
def read_proc_status() -> dict:
    d = {"rss_mb": 0, "vms_mb": 0, "threads": 0, "fd_count": 0}
    try:
        with open("/proc/self/status") as f:
            for line in f:
                if line.startswith("VmRSS:"):
                    d["rss_mb"] = int(line.split()[1]) / 1024.0
                elif line.startswith("VmSize:"):
                    d["vms_mb"] = int(line.split()[1]) / 1024.0
                elif line.startswith("Threads:"):
                    d["threads"] = int(line.split()[1])
    except:
        pass
    try:
        d["fd_count"] = len(os.listdir("/proc/self/fd"))
    except:
        pass
    return d

def get_cpu_usage(start_clock, start_time) -> float:
    """Estimate CPU usage % from process clock."""
    elapsed = time.time() - start_time
    if elapsed <= 0:
        return 0.0
    clock_delta = time.process_time() - start_clock
    return (clock_delta / elapsed) * 100.0

# ── Pipeline runner ────────────────────────────────────────────────
def run_cycle() -> dict:
    import service_config as cfg
    from core.runtime_kernel import RuntimeKernel
    from core.runtime_context import RuntimeContext

    t0 = time.time()
    clock0 = time.process_time()
    mem0 = read_proc_status()

    k = RuntimeKernel()
    k.configuration = cfg.get_config()
    k.configuration["validation"] = {"max_age_days": 366}
    k.configuration["year"] = YEAR
    k.configuration["month"] = MONTH
    k.configuration["day"] = DAY
    k.initialize()

    runner = k._build_runner()
    ctx = RuntimeContext()
    ctx.pipeline.config = k.configuration

    stage_times = {}
    stage_statuses = {}
    errors = 0
    alerts_count = 0

    for s in runner._stages:
        name = type(s).__name__
        t1 = time.time()
        try:
            sr = s.execute(ctx)
            elapsed = time.time() - t1
            stage_times[name] = elapsed
            stage_statuses[name] = "PASS" if sr.is_success else "FAIL"
            if not sr.is_success:
                errors += 1
        except Exception as e:
            elapsed = time.time() - t1
            stage_times[name] = elapsed
            stage_statuses[name] = "ERROR: " + str(e)[:60]
            errors += 1

    total_time = time.time() - t0
    cpu_pct = get_cpu_usage(clock0, total_time)
    mem1 = read_proc_status()

    # Count alerts from fusion
    fusion = getattr(ctx, "fusion", None)
    if fusion and hasattr(fusion, "result") and fusion.result:
        alerts_count = 1 if getattr(fusion.result, "decision", False) else 0

    record = {
        "timestamp": datetime.datetime.utcnow().isoformat(),
        "cycle": 0,  # set by caller
        "total_s": round(total_time, 3),
        "init_s": round(stage_times.get("HealthStage", 0), 3),
        "reader_s": round(stage_times.get("RawDataReaderStage", 0), 3),
        "validation_s": round(stage_times.get("ValidationStage", 0), 3),
        "preprocess_s": round(stage_times.get("SignalPreprocessingStage", 0), 3),
        "tensor_s": round(stage_times.get("TensorStage", 0), 3),
        "inference_s": round(stage_times.get("InferenceStage", 0), 3),
        "ram_mb": round(mem1["rss_mb"], 1),
        "vms_mb": round(mem1["vms_mb"], 1),
        "cpu_pct": round(cpu_pct, 1),
        "threads": mem1["threads"],
        "fds": mem1["fd_count"],
        "errors": errors,
        "alerts": alerts_count,
        "stages": stage_statuses,
    }
    return record

# ── Report generation ──────────────────────────────────────────────
def generate_report(records: list):
    if not records:
        return

    totals = [r["total_s"] for r in records if "total_s" in r]
    tensors = [r["tensor_s"] for r in records if "tensor_s" in r]
    rams = [r["ram_mb"] for r in records if "ram_mb" in r]
    cpus = [r["cpu_pct"] for r in records if "cpu_pct" in r]
    threads = [r["threads"] for r in records if "threads" in r]
    fds = [r["fds"] for r in records if "fds" in r]
    errors_list = [r for r in records if r.get("errors", 0) > 0]

    def stats(arr):
        if not arr:
            return 0, 0, 0, 0
        return min(arr), max(arr), sum(arr) / len(arr), (
            (sum((x - sum(arr) / len(arr)) ** 2 for x in arr) / len(arr)) ** 0.5
            if len(arr) > 1 else 0
        )

    t_min, t_max, t_mean, t_std = stats(totals)
    r_min, r_max, r_mean, r_std = stats(rams)
    c_min, c_max, c_mean, c_std = stats(cpus)
    th_start = threads[0] if threads else 0
    th_end = threads[-1] if threads else 0
    fd_start = fds[0] if fds else 0
    fd_end = fds[-1] if fds else 0

    mem_leak = (r_max - r_mean > 50) or (rams[-1] - rams[0] > 100) if len(rams) >= 2 else False
    thread_leak = (th_end - th_start > 10) if len(threads) >= 2 else False
    fd_leak = (fd_end - fd_start > 20) if len(fds) >= 2 else False
    cpu_spike = c_max / (c_mean + 1) > 3 if c_mean > 0 else False

    stability_verdict = "PASS"
    issues = []
    if mem_leak:
        stability_verdict = "REVIEW"
        issues.append(f"Memory growth: {rams[0]:.0f} -> {rams[-1]:.0f} MB")
    if thread_leak:
        stability_verdict = "REVIEW"
        issues.append(f"Thread growth: {th_start} -> {th_end}")
    if fd_leak:
        stability_verdict = "REVIEW"
        issues.append(f"FD growth: {fd_start} -> {fd_end}")
    if errors_list:
        stability_verdict = "REVIEW"
        issues.append(f"{len(errors_list)} cycles with errors")
    if cpu_spike:
        issues.append(f"CPU spike detected: max {c_max:.1f}% vs mean {c_mean:.1f}%")

    with open(REPORT_PATH, "w") as f:
        f.write("# BURN-IN REPORT — RC1 Ubuntu Production\n\n")
        f.write(f"**Duration:** {len(records)} cycles x {INTERVAL_SECONDS}s interval\n")
        f.write(f"**Period:** {records[0]['timestamp']} to {records[-1]['timestamp']}\n")
        f.write(f"**Stability Verdict:** {stability_verdict}\n\n")

        if issues:
            f.write("## Issues\n\n")
            for issue in issues:
                f.write(f"- {issue}\n")
            f.write("\n")

        f.write("## Pipeline Timing\n\n")
        f.write("| Metric | Min | Max | Mean | Std |\n")
        f.write("|--------|-----|-----|------|-----|\n")
        f.write(f"| Total (s) | {t_min:.1f} | {t_max:.1f} | {t_mean:.1f} | {t_std:.3f} |\n")

        if tensors:
            tr_min, tr_max, tr_mean, tr_std = stats(tensors)
            f.write(f"| Tensor (s) | {tr_min:.2f} | {tr_max:.2f} | {tr_mean:.2f} | {tr_std:.3f} |\n")

        f.write("\n## System Resources\n\n")
        f.write("| Metric | Min | Max | Mean | Std |\n")
        f.write("|--------|-----|-----|------|-----|\n")
        f.write(f"| RAM RSS (MB) | {r_min:.0f} | {r_max:.0f} | {r_mean:.0f} | {r_std:.1f} |\n")
        f.write(f"| CPU (%) | {c_min:.1f} | {c_max:.1f} | {c_mean:.1f} | {c_std:.1f} |\n")
        f.write(f"| Threads | {th_start} (start) | {th_end} (end) | | |\n")
        f.write(f"| FDs | {fd_start} (start) | {fd_end} (end) | | |\n\n")

        f.write("## Leak Detection\n\n")
        f.write(f"| Check | Threshold | Result |\n")
        f.write(f"|-------|-----------|--------|\n")
        f.write(f"| Memory leak (>100MB from start) | 100 MB | {'PASS' if not mem_leak else 'REVIEW'} |\n")
        f.write(f"| Thread leak (>10 threads from start) | 10 | {'PASS' if not thread_leak else 'REVIEW'} |\n")
        f.write(f"| FD leak (>20 FDs from start) | 20 | {'PASS' if not fd_leak else 'REVIEW'} |\n")
        f.write(f"| CPU spike (max > 3x mean) | 3x | {'PASS' if not cpu_spike else 'REVIEW'} |\n")
        f.write(f"| Pipeline errors | 0 | {'PASS' if not errors_list else f'{len(errors_list)} cycles'} |\n\n")

        f.write("## Cycle Log\n\n")
        f.write("| Cycle | Time (s) | RAM (MB) | CPU% | Errors | Alerts |\n")
        f.write("|-------|----------|----------|------|--------|--------|\n")
        for i, r in enumerate(records):
            if "total_s" in r:
                f.write(f"| {i+1} | {r['total_s']:.1f} | {r['ram_mb']:.0f} | {r['cpu_pct']:.0f} | {r['errors']} | {r['alerts']} |\n")

    print(f"[burnin] Report written to {REPORT_PATH}")

def save_summary(records: list):
    summary = {
        "cycles_completed": len(records),
        "interval_seconds": INTERVAL_SECONDS,
        "status": "COMPLETE" if len(records) >= MAX_CYCLES else "PARTIAL",
        "last_timestamp": records[-1]["timestamp"] if records else None,
    }
    with open(STATUS_PATH, "w") as f:
        json.dump(summary, f)

# ── Main loop ──────────────────────────────────────────────────────
def main():
    print(f"=== 24-HOUR BURN-IN MONITOR ===")
    print(f"Start:    {datetime.datetime.utcnow().isoformat()}Z")
    print(f"Interval: {INTERVAL_SECONDS}s")
    print(f"Cycles:   {MAX_CYCLES}")
    print(f"Date:     {YEAR}-{MONTH:02d}-{DAY:02d}")
    print(f"Log:      {CSV_PATH}")
    print(f"Report:   {REPORT_PATH}")
    print()

    # Write CSV header
    with open(CSV_PATH, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["cycle", "timestamp", "total_s", "ram_mb", "vms_mb",
                     "cpu_pct", "threads", "fds", "tensor_s", "inference_s",
                     "errors", "alerts"])

    records = []
    for cycle in range(1, MAX_CYCLES + 1):
        if not running:
            print("[burnin] Interrupted. Finishing...")
            break

        print(f"Cycle {cycle}/{MAX_CYCLES}...", end=" ", flush=True)
        try:
            rec = run_cycle()
            rec["cycle"] = cycle
            records.append(rec)

            # Append CSV
            with open(CSV_PATH, "a", newline="") as f:
                w = csv.writer(f)
                w.writerow([cycle, rec["timestamp"], rec["total_s"],
                           rec["ram_mb"], rec["vms_mb"], rec["cpu_pct"],
                           rec["threads"], rec["fds"], rec["tensor_s"],
                           rec["inference_s"], rec["errors"], rec["alerts"]])

            print(f"OK  total={rec['total_s']:.1f}s  ram={rec['ram_mb']:.0f}MB  "
                  f"cpu={rec['cpu_pct']:.0f}%  err={rec['errors']}  alert={rec['alerts']}")

        except Exception as e:
            print(f"CRASHED: {e}")
            import traceback
            traceback.print_exc()
            rec = {"cycle": cycle, "timestamp": datetime.datetime.utcnow().isoformat(), "error": str(e)}
            records.append(rec)

        # Save partial status
        save_summary(records)

        if cycle < MAX_CYCLES and running:
            print(f"  Sleep {INTERVAL_SECONDS}s...")
            for _ in range(INTERVAL_SECONDS):
                if not running:
                    break
                time.sleep(1)

    # Generate final report
    generate_report(records)
    save_summary(records)

    duration = datetime.datetime.utcnow() - datetime.datetime.fromisoformat(records[0]["timestamp"])
    print(f"\n=== BURN-IN COMPLETE ===")
    print(f"Cycles:    {len(records)}")
    print(f"Duration:  {duration}")
    print(f"CSV:       {CSV_PATH}")
    print(f"Report:    {REPORT_PATH}")

if __name__ == "__main__":
    main()
