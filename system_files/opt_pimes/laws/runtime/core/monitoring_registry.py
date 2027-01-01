"""
MonitoringRegistry — counters, gauges, histograms, timers, scientific KPIs.

Used by dashboard, alert conditions, and operational reporting.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable


@dataclass
class MonitoringRegistry:
    """Collect operational and scientific metrics.

    Built-in KPIs (call register_kpi to add):
      - StationsProcessed
      - AverageInferenceLatencyMs
      - AverageFusionLatencyMs
      - AlertCount24h
      - MeanDetectionProbability
      - ValidationFailureRate
      - MeanNoiseLevel
      - MeanPhysicsScore
      - CosmicSuppressionRate
      - TensorGenerationLatencyMs
    """

    _counters: dict[str, int] = field(default_factory=dict)
    _gauges: dict[str, float] = field(default_factory=dict)
    _histograms: dict[str, list[float]] = field(default_factory=dict)
    _kpi_calculators: dict[str, Callable[[], float]] = field(default_factory=dict)

    def increment(self, name: str, value: int = 1) -> None:
        self._counters[name] = self._counters.get(name, 0) + value

    def set_gauge(self, name: str, value: float) -> None:
        self._gauges[name] = value

    def record_histogram(self, name: str, value: float) -> None:
        if name not in self._histograms:
            self._histograms[name] = []
        self._histograms[name].append(value)

    def record_timer(self, name: str, elapsed_ms: float) -> None:
        self.record_histogram(name, elapsed_ms)

    def register_kpi(self, name: str, calculator: Callable[[], float]) -> None:
        self._kpi_calculators[name] = calculator

    def snapshot(self) -> dict:
        """Current snapshot of all counters, gauges, and histogram means."""
        result: dict = {}
        result.update(self._counters)
        result.update(self._gauges)
        for name, values in self._histograms.items():
            if values:
                result[f"{name}_mean"] = sum(values) / len(values)
                result[f"{name}_min"] = min(values)
                result[f"{name}_max"] = max(values)
                result[f"{name}_count"] = len(values)
        return result

    def kpi_report(self) -> dict[str, float]:
        """Compute all registered KPIs."""
        return {name: calc() for name, calc in self._kpi_calculators.items()}
