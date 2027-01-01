"""
Long-duration stability monitor — detect leaks, drift, anomalies.
Output: LONG_DURATION_STABILITY.md
"""
from __future__ import annotations

import os
import time
from typing import Any


class LongDurationMonitor:
    """Collect system metrics over extended runs."""

    def __init__(self):
        self.snapshots: list[dict] = []

    def snapshot(self, label: str = "") -> dict:
        """Take one system snapshot."""
        import psutil
        proc = psutil.Process()
        mem = proc.memory_info()
        s = {
            "timestamp": time.time(),
            "label": label,
            "rss_mb": mem.rss / 1024 / 1024,
            "vms_mb": mem.vms / 1024 / 1024,
            "cpu_percent": proc.cpu_percent(interval=0.1),
            "num_threads": proc.num_threads(),
            "num_fds": proc.num_fds() if hasattr(proc, "num_fds") else 0,
            "open_files": len(proc.open_files()),
            "connections": len(proc.connections()),
        }
        self.snapshots.append(s)
        return s

    def analyze(self) -> dict:
        """Analyze snapshots for leaks and drift."""
        if len(self.snapshots) < 2:
            return {"verdict": "PASS (single snapshot)", "n_snapshots": len(self.snapshots)}

        mems = [s["rss_mb"] for s in self.snapshots]
        threads = [s["num_threads"] for s in self.snapshots]
        fds = [s["num_fds"] for s in self.snapshots]

        mem_leak = abs(mems[-1] - mems[0]) > 100  # 100MB growth
        thread_leak = abs(threads[-1] - threads[0]) > 50  # 50 threads
        fd_leak = False
        if fds:
            fd_leak = abs(fds[-1] - fds[0]) > 100  # 100 descriptors

        return {
            "verdict": "PASS" if not (mem_leak or thread_leak or fd_leak) else "REVIEW",
            "n_snapshots": len(self.snapshots),
            "mem_start_mb": mems[0],
            "mem_end_mb": mems[-1],
            "mem_delta_mb": mems[-1] - mems[0],
            "mem_max_mb": max(mems),
            "mem_leak_detected": mem_leak,
            "thread_start": threads[0],
            "thread_end": threads[-1],
            "thread_leak_detected": thread_leak,
            "fd_leak_detected": fd_leak,
        }


def generate_report(analysis: dict, snapshots: list[dict]) -> str:
    lines = [
        "# LONG DURATION STABILITY",
        "",
        f"**Verdict:** {analysis.get('verdict', '?')}",
        f"**Snapshots:** {analysis.get('n_snapshots', 0)}",
        "",
        "## Memory",
        "",
        f"- Start: {analysis.get('mem_start_mb', 0):.1f} MB",
        f"- End: {analysis.get('mem_end_mb', 0):.1f} MB",
        f"- Delta: {analysis.get('mem_delta_mb', 0):.1f} MB",
        f"- Max: {analysis.get('mem_max_mb', 0):.1f} MB",
        f"- Leak detected: {analysis.get('mem_leak_detected', False)}",
        "",
        "## Threads",
        "",
        f"- Start: {analysis.get('thread_start', 0)}",
        f"- End: {analysis.get('thread_end', 0)}",
        f"- Leak detected: {analysis.get('thread_leak_detected', False)}",
        "",
        "## File Descriptors",
        "",
        f"- Leak detected: {analysis.get('fd_leak_detected', False)}",
        "",
        "| Snapshot | RSS (MB) | Threads | CPU % | Files |",
        "|----------|----------|---------|-------|-------|",
    ]
    for s in snapshots[-min(100, len(snapshots)):]:
        label = s.get("label", "")
        if not label:
            label = f"{s['timestamp']:.0f}"
        lines.append(f"| {label} | {s['rss_mb']:.1f} | {s['num_threads']} | {s['cpu_percent']:.1f} | {s['open_files']} |")
    lines.append("")
    return "\n".join(lines)
