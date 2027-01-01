#!/usr/bin/env python3
"""
Scientific Burn-in Monitor v2 — RC1 Ubuntu Production.

Collects per-cycle:
  - Full stage timing breakdown
  - Prediction probability, class, azimuth, magnitude
  - Scientific hash v3 (per-prediction artifact hash)
  - Pipeline fingerprint v2
  - System metrics (RSS, VMS, CPU, threads, FDs)
  - Artifact snapshots (checksums per cycle)

Generates:
  - burnin_log.csv (append each cycle)
  - cycle_NNN/provenance.json (per-cycle checksums)
  - BURNIN_REPORT.md (final analysis)
  - RC1_READINESS.md (auto verdict)
  - burnin_dashboard.html (embedded-data dashboard)
"""

import sys
import os
import time
import csv
import json
import hashlib
import datetime
import signal
import traceback

# Paths
RUNTIME = "/opt/pimes/laws/runtime"
LOG_DIR = os.path.join(RUNTIME, "validation", "burnin")
os.makedirs(LOG_DIR, exist_ok=True)

CSV_PATH = os.path.join(LOG_DIR, "burnin_log.csv")
STATUS_PATH = os.path.join(LOG_DIR, "burnin_status.json")
REPORT_PATH = os.path.join(LOG_DIR, "BURNIN_REPORT.md")
READINESS_PATH = os.path.join(LOG_DIR, "RC1_READINESS.md")
DASHBOARD_PATH = os.path.join(LOG_DIR, "burnin_dashboard.html")

sys.path.insert(0, RUNTIME)
sys.path.insert(0, os.path.join(RUNTIME, "preprocessing_bundle", "core"))

# Config
INTERVAL_SECONDS = int(os.environ.get("BURNIN_INTERVAL", "3600"))
MAX_CYCLES = int(os.environ.get("BURNIN_CYCLES", "24"))
YEAR = int(os.environ.get("BURNIN_YEAR", "2026"))
MONTH = int(os.environ.get("BURNIN_MONTH", "6"))
DAY = int(os.environ.get("BURNIN_DAY", "11"))

running = True
def signal_handler(signum, frame):
    global running
    print(f"\n[burnin] Signal {signum}. Finishing current cycle...")
    running = False
signal.signal(signal.SIGTERM, signal_handler)
signal.signal(signal.SIGINT, signal_handler)

# ── System metrics (no psutil) ─────────────────────────────────────
def read_proc_status():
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
    except Exception:
        pass
    try:
        d["fd_count"] = len(os.listdir("/proc/self/fd"))
    except Exception:
        pass
    return d

def get_cpu_pct(start_clock, start_time):
    elapsed = time.time() - start_time
    if elapsed <= 0:
        return 0.0
    return ((time.process_time() - start_clock) / elapsed) * 100.0

# ── Deterministic hash (same as scientific_hash_v3.py) ─────────────
def deterministic_hash(data):
    """SHA256 over prediction values only (no PyTorch device repr)."""
    h = hashlib.sha256()
    if isinstance(data, dict):
        for k in sorted(data.keys()):
            h.update(str(k).encode())
            h.update(str(data[k]).encode())
    elif isinstance(data, (list, tuple)):
        for item in data:
            h.update(str(item).encode())
    else:
        h.update(str(data).encode())
    return h.hexdigest()

def hash_tensor(tensor):
    """Hash tensor via tobytes for speed."""
    h = hashlib.sha256()
    if hasattr(tensor, "tobytes"):
        h.update(tensor.tobytes())
    else:
        h.update(str(tensor).encode())
    return h.hexdigest()

# ── Pipeline runner ────────────────────────────────────────────────
def run_cycle(cycle_num):
    import service_config as cfg
    from core.runtime_kernel import RuntimeKernel
    from core.runtime_context import RuntimeContext

    t0 = time.time()
    clock0 = time.process_time()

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

    # Stage-level timing
    stage_times = {}
    stage_statuses = {}
    errors = []
    warnings = []

    for s in runner._stages:
        name = type(s).__name__
        t1 = time.time()
        try:
            sr = s.execute(ctx)
            elapsed = time.time() - t1
            stage_times[name] = elapsed
            stage_statuses[name] = "PASS" if sr.is_success else "FAIL"
            if not sr.is_success:
                errors.append(name)
        except Exception as e:
            elapsed = time.time() - t1
            stage_times[name] = elapsed
            stage_statuses[name] = "ERROR"
            errors.append(f"{name}: {str(e)[:80]}")

    total_time = time.time() - t0
    cpu_pct = get_cpu_pct(clock0, total_time)
    mem = read_proc_status()

    # Predictions
    preds = getattr(ctx, "predictions", None) or []
    pred_dicts = []
    for p in preds:
        pd = {
            "station": getattr(p, "station_code", ""),
            "prob": round(float(getattr(p, "detection_prob", 0)), 6),
            "class": int(getattr(p, "detection_class", 0)),
            "azimuth": round(float(getattr(p, "azimuth_deg", 0)), 2),
        }
        pred_dicts.append(pd)

    # Evidence
    evidence = getattr(ctx, "evidence_list", None) or []

    # Fusion
    fusion_decision = False
    fusion_prob = 0.0
    fusion = getattr(ctx, "fusion", None)
    if fusion and hasattr(fusion, "result") and fusion.result:
        fusion_decision = bool(getattr(fusion.result, "decision", False))
        fusion_prob = round(float(getattr(fusion.result, "max_probability", 0)), 6)

    # Tensors
    tensors = getattr(ctx, "tensor_data", None) or []
    tensor_hashes = [hash_tensor(t.tensor) for t in tensors]

    # Artifact hashes
    prediction_hash = deterministic_hash(pred_dicts) if pred_dicts else deterministic_hash("no_predictions")
    fusion_hash = deterministic_hash({"decision": fusion_decision, "prob": fusion_prob})
    metadata_hash = deterministic_hash({
        "stage_statuses": stage_statuses,
        "pred_count": len(preds),
        "tensor_count": len(tensors),
    })
    pipeline_fingerprint = deterministic_hash({
        "total_s": round(total_time, 3),
        "errors": errors,
        "tensor_hashes": tensor_hashes[:5],
    })

    # ── Artifact snapshot ──────────────────────────────────────────
    cycle_dir = os.path.join(LOG_DIR, f"cycle_{cycle_num:03d}")
    os.makedirs(cycle_dir, exist_ok=True)

    provenance = {
        "cycle": cycle_num,
        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "pipeline_duration_s": round(total_time, 3),
        "stage_times": {k: round(v, 3) for k, v in stage_times.items()},
        "stage_statuses": stage_statuses,
        "prediction_hash": prediction_hash,
        "fusion_hash": fusion_hash,
        "metadata_hash": metadata_hash,
        "pipeline_fingerprint": pipeline_fingerprint,
        "tensor_hashes": tensor_hashes,
        "predictions": pred_dicts,
        "fusion_decision": fusion_decision,
        "fusion_probability": fusion_prob,
        "system": {
            "rss_mb": round(mem["rss_mb"], 1),
            "vms_mb": round(mem["vms_mb"], 1),
            "cpu_pct": round(cpu_pct, 1),
            "threads": mem["threads"],
            "fds": mem["fd_count"],
        },
        "errors": errors,
        "warnings": warnings,
    }
    with open(os.path.join(cycle_dir, "provenance.json"), "w") as f:
        json.dump(provenance, f, indent=2)

    # ── CSV record ─────────────────────────────────────────────────
    record = {
        "cycle": cycle_num,
        "timestamp": provenance["timestamp"],
        "total_s": round(total_time, 3),
        "reader_s": round(stage_times.get("RawDataReaderStage", 0), 3),
        "validation_s": round(stage_times.get("ValidationStage", 0), 3),
        "preprocess_s": round(stage_times.get("SignalPreprocessingStage", 0), 3),
        "tensor_s": round(stage_times.get("TensorStage", 0), 3),
        "inference_s": round(stage_times.get("InferenceStage", 0), 3),
        "fusion_s": round(stage_times.get("FusionStage", 0), 3),
        "ram_mb": round(mem["rss_mb"], 1),
        "vms_mb": round(mem["vms_mb"], 1),
        "cpu_pct": round(cpu_pct, 1),
        "threads": mem["threads"],
        "fds": mem["fd_count"],
        "pred_count": len(preds),
        "pred_prob": pred_dicts[0]["prob"] if pred_dicts else 0,
        "pred_class": pred_dicts[0]["class"] if pred_dicts else 0,
        "pred_azimuth": pred_dicts[0]["azimuth"] if pred_dicts else 0,
        "fusion_decision": fusion_decision,
        "fusion_prob": fusion_prob,
        "prediction_hash": prediction_hash[:16],
        "fusion_hash": fusion_hash[:16],
        "pipeline_fingerprint": pipeline_fingerprint[:16],
        "errors": len(errors),
        "warnings": len(warnings),
    }
    return record, provenance

# ── Report generation ──────────────────────────────────────────────
def generate_report(records):
    if not records:
        return

    totals = [r["total_s"] for r in records]
    rams = [r["ram_mb"] for r in records]
    cpus = [r["cpu_pct"] for r in records]
    threads = [r["threads"] for r in records]
    fds = [r["fds"] for r in records]
    tensors_t = [r["tensor_s"] for r in records]
    inferences_t = [r["inference_s"] for r in records]
    pred_probs = [r["pred_prob"] for r in records]
    pred_hashes = [r["prediction_hash"] for r in records]
    fp_hashes = [r["pipeline_fingerprint"] for r in records]
    error_cycles = [r for r in records if r["errors"] > 0]

    def stats(arr):
        if not arr:
            return 0, 0, 0, 0
        mn, mx, avg = min(arr), max(arr), sum(arr) / len(arr)
        std = (sum((x - avg) ** 2 for x in arr) / len(arr)) ** 0.5 if len(arr) > 1 else 0
        return mn, mx, avg, std

    def linear_slope(arr):
        n = len(arr)
        if n < 2:
            return 0
        x_mean = (n - 1) / 2
        y_mean = sum(arr) / n
        num = sum((i - x_mean) * (y - y_mean) for i, y in enumerate(arr))
        den = sum((i - x_mean) ** 2 for i in range(n))
        return num / den if den > 0 else 0

    t_min, t_max, t_mean, t_std = stats(totals)
    r_min, r_max, r_mean, r_std = stats(rams)
    c_min, c_max, c_mean, c_std = stats(cpus)
    th_start, th_end = threads[0], threads[-1]
    fd_start, fd_end = fds[0], fds[-1]

    mem_start, mem_end = rams[0], rams[-1]
    mem_growth = mem_end - mem_start
    mem_leak = mem_growth > 100 or (r_max - r_mean > 50)
    thread_leak = abs(th_end - th_start) > 10
    fd_leak = abs(fd_end - fd_start) > 20
    cpu_spike = c_max / (c_mean + 1) > 3 if c_mean > 0 else False

    ram_slope = linear_slope(rams)
    cpu_slope = linear_slope(cpus)
    time_slope = linear_slope(totals)

    # Hash stability
    hash_first = pred_hashes[0]
    hash_stable = all(h == hash_first for h in pred_hashes)
    fp_first = fp_hashes[0]
    fp_stable = all(h == fp_first for h in fp_hashes)

    # Prediction stability
    prob_stdev = (sum((p - sum(pred_probs) / len(pred_probs)) ** 2 for p in pred_probs) / len(pred_probs)) ** 0.5

    # Final verdict
    checks = {
        "Memory Leak": not mem_leak,
        "Thread Leak": not thread_leak,
        "FD Leak": not fd_leak,
        "CPU Spike": not cpu_spike,
        "Pipeline Errors": len(error_cycles) == 0,
        "Hash Stability": hash_stable,
        "Fingerprint Stability": fp_stable,
        "Prediction Stability": prob_stdev < 0.01,
    }
    passed = sum(1 for v in checks.values() if v)
    total_checks = len(checks)
    score = (passed / total_checks) * 100 if total_checks > 0 else 0
    final_verdict = "READY FOR RC1" if all(checks.values()) else "NOT READY"

    # Write BURNIN_REPORT.md
    with open(REPORT_PATH, "w") as f:
        f.write("# BURN-IN REPORT v2 — RC1 Ubuntu Production\n\n")
        f.write(f"**Generated:** {datetime.datetime.now(datetime.timezone.utc).isoformat()}\n")
        f.write(f"**Duration:** {len(records)} cycles x {INTERVAL_SECONDS}s\n")
        f.write(f"**Period:** {records[0]['timestamp']} to {records[-1]['timestamp']}\n")
        f.write(f"**Stability Verdict:** {'PASS' if all(checks.values()) else 'REVIEW'}\n\n")

        f.write("## Pipeline Timing\n\n")
        f.write("| Metric | Min | Max | Mean | Std | Slope/cycle |\n")
        f.write("|--------|-----|-----|------|-----|-------------|\n")
        f.write(f"| Total (s) | {t_min:.1f} | {t_max:.1f} | {t_mean:.1f} | {t_std:.3f} | {time_slope:.4f} |\n")
        f.write(f"| Tensor (s) | {min(tensors_t):.2f} | {max(tensors_t):.2f} | {sum(tensors_t)/len(tensors_t):.2f} | | |\n")
        f.write(f"| Inference (s) | {min(inferences_t):.4f} | {max(inferences_t):.4f} | {sum(inferences_t)/len(inferences_t):.4f} | | |\n\n")

        f.write("## System Resources\n\n")
        f.write("| Metric | Start | End | Delta | Min | Max | Mean | Slope/cycle |\n")
        f.write("|--------|-------|-----|-------|-----|-----|------|-------------|\n")
        f.write(f"| RAM RSS (MB) | {mem_start:.0f} | {mem_end:.0f} | {mem_growth:+.0f} | {r_min:.0f} | {r_max:.0f} | {r_mean:.0f} | {ram_slope:+.2f} |\n")
        f.write(f"| CPU (%) | - | - | - | {c_min:.1f} | {c_max:.1f} | {c_mean:.1f} | {cpu_slope:+.2f} |\n")
        f.write(f"| Threads | {th_start} | {th_end} | {th_end - th_start:+d} | | | | |\n")
        f.write(f"| FDs | {fd_start} | {fd_end} | {fd_end - fd_start:+d} | | | | |\n\n")

        f.write("## Predictions\n\n")
        f.write(f"| Metric | Value |\n|--------|-------|\n")
        f.write(f"| Mean probability | {sum(pred_probs)/len(pred_probs):.6f} |\n")
        f.write(f"| Probability stdev | {prob_stdev:.6f} |\n")
        f.write(f"| Hash stable | {hash_stable} |\n")
        f.write(f"| Fingerprint stable | {fp_stable} |\n\n")

        f.write("## Auto Verdict\n\n")
        f.write("| Check | Result |\n|-------|--------|\n")
        for check, ok in checks.items():
            f.write(f"| {check} | {'PASS' if ok else 'REVIEW'} |\n")
        f.write(f"\n**Score:** {score:.1f}%\n")
        f.write(f"**Final:** {final_verdict}\n\n")

        f.write("## Cycle Log\n\n")
        f.write("| # | Time (s) | RAM (MB) | CPU% | Pred Prob | Hash | FP | Errors |\n")
        f.write("|---|----------|----------|------|-----------|------|----|--------|\n")
        for r in records:
            f.write(f"| {r['cycle']} | {r['total_s']:.1f} | {r['ram_mb']:.0f} | {r['cpu_pct']:.0f} | {r['pred_prob']:.6f} | {r['prediction_hash']} | {r['pipeline_fingerprint']} | {r['errors']} |\n")

    # Write RC1_READINESS.md
    with open(READINESS_PATH, "w") as f:
        f.write("# RC1 READINESS REPORT\n\n")
        f.write(f"**Generated:** {datetime.datetime.now(datetime.timezone.utc).isoformat()}\n")
        f.write(f"**Cycles:** {len(records)}\n\n")
        f.write("| Check | Result |\n|-------|--------|\n")
        for check, ok in checks.items():
            f.write(f"| {check} | {'PASS' if ok else 'REVIEW'} |\n")
        f.write(f"\n**Final Score:** {score:.1f}%\n")
        f.write(f"**Verdict:** {final_verdict}\n")

    # Write dashboard HTML
    generate_dashboard(records, checks, score, final_verdict)

    print(f"[burnin] Reports written to {LOG_DIR}")

# ── Dashboard generator ────────────────────────────────────────────
def generate_dashboard(records, checks, score, verdict):
    """Generate self-contained HTML dashboard with embedded CSV data."""
    csv_rows = []
    for r in records:
        csv_rows.append(
            f"{r['cycle']},{r['timestamp']},{r['total_s']},{r['reader_s']},"
            f"{r['validation_s']},{r['preprocess_s']},{r['tensor_s']},"
            f"{r['inference_s']},{r['fusion_s']},{r['ram_mb']},{r['vms_mb']},"
            f"{r['cpu_pct']},{r['threads']},{r['fds']},"
            f"{r['pred_prob']},{r['pred_class']},{r['pred_azimuth']},"
            f"{r['fusion_decision']},{r['fusion_prob']},"
            f"{r['prediction_hash']},{r['fusion_hash']},{r['pipeline_fingerprint']},"
            f"{r['errors']},{r['warnings']}"
        )
    embedded_csv = "\n".join(csv_rows)

    checks_json = json.dumps(checks)
    verdict_color = "#00e676" if verdict == "READY FOR RC1" else "#ff5252"

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>RC1 Burn-in Dashboard — BMKG PIMES</title>
<style>
*{{margin:0;padding:0;box-sizing:border-box}}
body{{background:#0a0e1a;color:#e0e0e0;font-family:'Segoe UI',system-ui,sans-serif;padding:20px}}
.header{{text-align:center;padding:30px 0;border-bottom:1px solid #1e2a3a}}
.header h1{{font-size:28px;color:#4fc3f7;margin-bottom:8px}}
.header .subtitle{{color:#78909c;font-size:14px}}
.verdict-box{{text-align:center;padding:30px;margin:20px 0;border-radius:12px;border:2px solid {verdict_color};background:rgba({','.join(str(int(verdict_color[i:i+2],16)) for i in (1,3,5))},0.1)}}
.verdict-box .verdict{{font-size:32px;font-weight:bold;color:{verdict_color}}}
.verdict-box .score{{font-size:18px;color:#90a4ae;margin-top:8px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(400px,1fr));gap:20px;margin-top:20px}}
.card{{background:#111827;border:1px solid #1e2a3a;border-radius:10px;padding:20px}}
.card h3{{color:#4fc3f7;font-size:15px;margin-bottom:15px;text-transform:uppercase;letter-spacing:1px}}
.chart-container{{position:relative;height:200px}}
canvas{{width:100%!important;height:100%!important}}
table{{width:100%;border-collapse:collapse;font-size:13px}}
th{{text-align:left;color:#78909c;padding:6px 8px;border-bottom:1px solid #1e2a3a}}
td{{padding:6px 8px;border-bottom:1px solid #0d1117}}
.pass{{color:#00e676}}
.fail{{color:#ff5252}}
.hash{{font-family:monospace;font-size:11px;color:#78909c}}
.status-grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:10px}}
.status-item{{padding:12px;border-radius:8px;background:#0d1117;border:1px solid #1e2a3a}}
.status-item .label{{font-size:12px;color:#78909c}}
.status-item .value{{font-size:18px;font-weight:bold;margin-top:4px}}
.cycle-table{{max-height:400px;overflow-y:auto}}
</style>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4"></script>
</head>
<body>
<div class="header">
  <h1>RC1 Burn-in Dashboard</h1>
  <div class="subtitle">BMKG PIMES — RuntimeKernel Production Certification</div>
</div>

<div class="verdict-box">
  <div class="verdict">{verdict}</div>
  <div class="score">Score: {score:.1f}% | Cycles: {len(records)}</div>
</div>

<div class="status-grid">
  <div class="status-item"><div class="label">Cycles</div><div class="value">{len(records)}</div></div>
  <div class="status-item"><div class="label">Mean Pipeline</div><div class="value">{sum(r['total_s'] for r in records)/len(records):.1f}s</div></div>
  <div class="status-item"><div class="label">RAM Mean</div><div class="value">{sum(r['ram_mb'] for r in records)/len(records):.0f} MB</div></div>
  <div class="status-item"><div class="label">Errors</div><div class="value {'pass' if sum(r['errors'] for r in records)==0 else 'fail'}">{sum(r['errors'] for r in records)}</div></div>
  <div class="status-item"><div class="label">Hash Stable</div><div class="value {'pass' if checks.get('Hash Stability') else 'fail'}">{'YES' if checks.get('Hash Stability') else 'NO'}</div></div>
  <div class="status-item"><div class="label">Memory Leak</div><div class="value {'pass' if checks.get('Memory Leak') else 'fail'}">{'PASS' if checks.get('Memory Leak') else 'REVIEW'}</div></div>
</div>

<div class="grid">
  <div class="card">
    <h3>Pipeline Duration</h3>
    <div class="chart-container"><canvas id="chartPipeline"></canvas></div>
  </div>
  <div class="card">
    <h3>RAM Usage</h3>
    <div class="chart-container"><canvas id="chartRam"></canvas></div>
  </div>
  <div class="card">
    <h3>CPU Usage</h3>
    <div class="chart-container"><canvas id="chartCpu"></canvas></div>
  </div>
  <div class="card">
    <h3>Prediction Probability</h3>
    <div class="chart-container"><canvas id="chartPred"></canvas></div>
  </div>
  <div class="card">
    <h3>Stage Timing Breakdown</h3>
    <div class="chart-container"><canvas id="chartStage"></canvas></div>
  </div>
  <div class="card">
    <h3>Auto Verdict</h3>
    <table>
      <tr><th>Check</th><th>Result</th></tr>
      {"".join(f'<tr><td>{k}</td><td class="{"pass" if v else "fail"}">{"PASS" if v else "REVIEW"}</td></tr>' for k, v in checks.items())}
    </table>
  </div>
</div>

<div class="card" style="margin-top:20px">
  <h3>Cycle Log</h3>
  <div class="cycle-table">
    <table>
      <tr><th>#</th><th>Time(s)</th><th>RAM(MB)</th><th>CPU%</th><th>Pred Prob</th><th>Pred Azimuth</th><th>Pred Hash</th><th>Fusion</th><th>Errors</th></tr>
      {"".join(f'<tr><td>{r["cycle"]}</td><td>{r["total_s"]:.1f}</td><td>{r["ram_mb"]:.0f}</td><td>{r["cpu_pct"]:.0f}</td><td>{r["pred_prob"]:.6f}</td><td>{r["pred_azimuth"]:.1f}</td><td class="hash">{r["prediction_hash"]}</td><td>{"YES" if r["fusion_decision"] else "NO"}</td><td class="{"fail" if r["errors"]>0 else ""}">{r["errors"]}</td></tr>' for r in records)}
    </table>
  </div>
</div>

<script>
const CSV_DATA = `{embedded_csv}`;
const HEADERS = ["cycle","timestamp","total_s","reader_s","validation_s","preprocess_s","tensor_s","inference_s","fusion_s","ram_mb","vms_mb","cpu_pct","threads","fds","pred_prob","pred_class","pred_azimuth","fusion_decision","fusion_prob","prediction_hash","fusion_hash","pipeline_fingerprint","errors","warnings"];

function parseCSV(text) {{
  return text.trim().split("\\n").map(line => {{
    const vals = line.split(",");
    const obj = {{}};
    HEADERS.forEach((h, i) => obj[h] = vals[i]);
    return obj;
  }});
}}

const data = parseCSV(CSV_DATA);
const labels = data.map(d => "C" + d.cycle);
const chartOpts = {{
  responsive: true,
  maintainAspectRatio: false,
  plugins: {{ legend: {{ display: false }} }},
  scales: {{
    x: {{ grid: {{ color: '#1e2a3a' }}, ticks: {{ color: '#78909c', font: {{ size: 10 }} }} }},
    y: {{ grid: {{ color: '#1e2a3a' }}, ticks: {{ color: '#78909c' }} }}
  }},
  elements: {{ point: {{ radius: 2 }}, line: {{ tension: 0.3, borderWidth: 2 }} }}
}};

function makeChart(id, key, color) {{
  new Chart(document.getElementById(id), {{
    type: 'line',
    data: {{ labels, datasets: [{{ data: data.map(d => +d[key]), borderColor: color, backgroundColor: color+'33', fill: true }}] }},
    options: {{ ...chartOpts }}
  }});
}}

makeChart('chartPipeline', 'total_s', '#4fc3f7');
makeChart('chartRam', 'ram_mb', '#81c784');
makeChart('chartCpu', 'cpu_pct', '#ffb74d');
makeChart('chartPred', 'pred_prob', '#ce93d8');

// Stage breakdown (stacked)
new Chart(document.getElementById('chartStage'), {{
  type: 'bar',
  data: {{
    labels,
    datasets: [
      {{ label: 'Reader', data: data.map(d => +d.reader_s), backgroundColor: '#4fc3f7' }},
      {{ label: 'Validation', data: data.map(d => +d.validation_s), backgroundColor: '#81c784' }},
      {{ label: 'Preprocess', data: data.map(d => +d.preprocess_s), backgroundColor: '#ffb74d' }},
      {{ label: 'Tensor', data: data.map(d => +d.tensor_s), backgroundColor: '#ce93d8' }},
      {{ label: 'Inference', data: data.map(d => +d.inference_s), backgroundColor: '#f48fb1' }},
    ]
  }},
  options: {{
    responsive: true, maintainAspectRatio: false,
    plugins: {{ legend: {{ labels: {{ color: '#78909c', font: {{ size: 10 }} }} }} }},
    scales: {{
      x: {{ stacked: true, grid: {{ color: '#1e2a3a' }}, ticks: {{ color: '#78909c', font: {{ size: 10 }} }} }},
      y: {{ stacked: true, grid: {{ color: '#1e2a3a' }}, ticks: {{ color: '#78909c' }} }}
    }}
  }}
}});
</script>
</body>
</html>"""

    with open(DASHBOARD_PATH, "w") as f:
        f.write(html)

# ── Main loop ──────────────────────────────────────────────────────
def main():
    print("=== SCIENTIFIC BURN-IN MONITOR v2 ===")
    print(f"Start:    {datetime.datetime.now(datetime.timezone.utc).isoformat()}")
    print(f"Interval: {INTERVAL_SECONDS}s")
    print(f"Cycles:   {MAX_CYCLES}")
    print(f"Date:     {YEAR}-{MONTH:02d}-{DAY:02d}")
    print(f"Log:      {CSV_PATH}")
    print()

    # CSV header
    with open(CSV_PATH, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow([
            "cycle", "timestamp", "total_s", "reader_s", "validation_s",
            "preprocess_s", "tensor_s", "inference_s", "fusion_s",
            "ram_mb", "vms_mb", "cpu_pct", "threads", "fds",
            "pred_count", "pred_prob", "pred_class", "pred_azimuth",
            "fusion_decision", "fusion_prob",
            "prediction_hash", "fusion_hash", "pipeline_fingerprint",
            "errors", "warnings"
        ])

    records = []
    for cycle in range(1, MAX_CYCLES + 1):
        if not running:
            print("[burnin] Interrupted.")
            break

        print(f"Cycle {cycle}/{MAX_CYCLES}...", end=" ", flush=True)
        try:
            record, provenance = run_cycle(cycle)
            records.append(record)

            # Append CSV
            with open(CSV_PATH, "a", newline="") as f:
                w = csv.writer(f)
                w.writerow([record[k] for k in [
                    "cycle", "timestamp", "total_s", "reader_s", "validation_s",
                    "preprocess_s", "tensor_s", "inference_s", "fusion_s",
                    "ram_mb", "vms_mb", "cpu_pct", "threads", "fds",
                    "pred_count", "pred_prob", "pred_class", "pred_azimuth",
                    "fusion_decision", "fusion_prob",
                    "prediction_hash", "fusion_hash", "pipeline_fingerprint",
                    "errors", "warnings"
                ]])

            print(f"OK  total={record['total_s']:.1f}s  ram={record['ram_mb']:.0f}MB  "
                  f"cpu={record['cpu_pct']:.0f}%  prob={record['pred_prob']:.4f}  "
                  f"hash={record['prediction_hash'][:8]}  err={record['errors']}")

        except Exception as e:
            print(f"CRASHED: {e}")
            traceback.print_exc()

        # Update status
        with open(STATUS_PATH, "w") as f:
            json.dump({
                "cycles_completed": len(records),
                "max_cycles": MAX_CYCLES,
                "status": "RUNNING",
                "last_timestamp": records[-1]["timestamp"] if records else None,
            }, f)

        # Generate interim dashboard + report
        if cycle % 1 == 0:
            generate_report(records)

        if cycle < MAX_CYCLES and running:
            for _ in range(INTERVAL_SECONDS):
                if not running:
                    break
                time.sleep(1)

    # Final report
    with open(STATUS_PATH, "w") as f:
        json.dump({
            "cycles_completed": len(records),
            "max_cycles": MAX_CYCLES,
            "status": "COMPLETE",
            "last_timestamp": records[-1]["timestamp"] if records else None,
        }, f)

    generate_report(records)
    print(f"\n=== BURN-IN COMPLETE ===")
    print(f"Cycles:  {len(records)}")
    print(f"Reports: {LOG_DIR}")

if __name__ == "__main__":
    main()
