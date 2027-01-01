"""
Performance benchmark — measures execution time, memory, and generates PERFORMANCE_REPORT.md.
"""
from __future__ import annotations

import os
import time
from pathlib import Path
from dataclasses import dataclass, field

import psutil


@dataclass
class TimingRecord:
    stage: str = ""
    elapsed_ms: float = 0.0
    pipeline: str = ""


@dataclass
class BenchmarkResult:
    """Single benchmark result."""
    station: str = ""
    date: str = ""
    legacy_time_ms: float = 0.0
    rk_time_ms: float = 0.0
    peak_ram_mb: float = 0.0
    timings: list[TimingRecord] = field(default_factory=list)


class PerfBenchmark:
    """Collect timing and memory metrics."""

    def __init__(self, output_dir: str):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.results: list[BenchmarkResult] = []
        self._proc = psutil.Process(os.getpid())

    def start(self) -> float:
        """Start timing. Returns timestamp."""
        return time.perf_counter()

    def end(self, start: float) -> float:
        """End timing. Returns elapsed ms."""
        return (time.perf_counter() - start) * 1000.0

    def peak_ram_mb(self) -> float:
        """Current RSS in MB."""
        return self._proc.memory_info().rss / (1024 * 1024)

    def record(self, station: str, date: str, legacy_ms: float, rk_ms: float) -> BenchmarkResult:
        r = BenchmarkResult(
            station=station,
            date=date,
            legacy_time_ms=legacy_ms,
            rk_time_ms=rk_ms,
            peak_ram_mb=self.peak_ram_mb(),
        )
        self.results.append(r)
        return r

    def generate_report(self) -> str:
        lines = [
            "# Performance Report",
            "",
            "| Station | Date | Legacy (ms) | RuntimeKernel (ms) | Speedup | Peak RAM (MB) |",
            "|---------|------|-------------|-------------------|---------|---------------|",
        ]
        for r in self.results:
            speedup = r.rk_time_ms / max(r.legacy_time_ms, 0.001)
            lines.append(
                f"| {r.station} | {r.date} | {r.legacy_time_ms:.1f} | {r.rk_time_ms:.1f} | {speedup:.2f}x | {r.peak_ram_mb:.1f} |"
            )
        report = "\n".join(lines)
        path = self.output_dir / "PERFORMANCE_REPORT.md"
        path.write_text(report)
        return str(path)
