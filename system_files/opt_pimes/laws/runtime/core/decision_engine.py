"""
DecisionRule — plugin-based decision rules for DecisionEngine.

Each rule evaluates FusionResult and returns optional AlertDecision override.

Built-in:
  - AlertThresholdRule (prob ≥ threshold → ALERT)
  - WatchThresholdRule (prob ≥ watch → WATCH)
  - NoDataRule (no stations → NO_DATA)
  - StormRule (future: geophysical storm override)
  - ConsensusRule (future: multi-station consensus)
"""
from __future__ import annotations

import math
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum, auto
from typing import Any


class AlertLevel(Enum):
    NO_DATA = auto()
    NORMAL = auto()
    WATCH = auto()
    ALERT = auto()


@dataclass(frozen=True)
class AlertDecision:
    """Decision result for one fusion cycle."""
    level: AlertLevel = AlertLevel.NORMAL
    label: str = "NORMAL"
    probability: float = 0.0
    threshold_applied: float = 0.0
    azimuth_deg: float = 0.0
    best_station: str = ""
    stations_active: int = 0
    total_stations: int = 0
    timestamp: str = ""
    reason: str = ""
    decision_time_ms: float = 0.0

    def to_dict(self) -> dict:
        return {
            "level": self.label,
            "probability": self.probability,
            "threshold": self.threshold_applied,
            "azimuth": self.azimuth_deg,
            "best_station": self.best_station,
            "stations_active": self.stations_active,
            "total_stations": self.total_stations,
            "timestamp": self.timestamp,
            "reason": self.reason,
            "decision_time_ms": self.decision_time_ms,
        }


class DecisionRule(ABC):
    """Plugin-based decision rule."""

    @property
    @abstractmethod
    def name(self) -> str:
        ...

    @abstractmethod
    def evaluate(self, fusion_result: Any, context: Any = None) -> AlertDecision | None:
        """Return AlertDecision if rule fires, else None."""
        ...


class AlertThresholdRule(DecisionRule):
    """prob ≥ threshold → ALERT."""

    name = "alert_threshold"

    def __init__(self, threshold: float = 0.8):
        self._threshold = threshold

    def evaluate(self, fusion_result: Any, context: Any = None) -> AlertDecision | None:
        prob = getattr(fusion_result, "max_probability", 0.0)
        if prob >= self._threshold:
            import time
            t0 = time.perf_counter()
            elapsed = (time.perf_counter() - t0) * 1000
            return AlertDecision(
                level=AlertLevel.ALERT, label="ALERT",
                probability=prob, threshold_applied=self._threshold,
                azimuth_deg=getattr(fusion_result, "best_azimuth", 0.0),
                best_station=getattr(fusion_result, "best_station", ""),
                stations_active=getattr(fusion_result, "active", 0),
                total_stations=getattr(fusion_result, "total_stations", 0),
                timestamp=datetime.now(timezone.utc).isoformat(),
                reason=f"prob {prob:.3f} ≥ {self._threshold}",
                decision_time_ms=elapsed,
            )
        return None


class WatchThresholdRule(DecisionRule):
    """prob ≥ watch → WATCH."""

    name = "watch_threshold"

    def __init__(self, threshold: float = 0.4, alert_threshold: float = 0.8):
        self._threshold = threshold
        self._alert_threshold = alert_threshold

    def evaluate(self, fusion_result: Any, context: Any = None) -> AlertDecision | None:
        prob = getattr(fusion_result, "max_probability", 0.0)
        if self._threshold <= prob < self._alert_threshold:
            import time
            t0 = time.perf_counter()
            elapsed = (time.perf_counter() - t0) * 1000
            return AlertDecision(
                level=AlertLevel.WATCH, label="WATCH",
                probability=prob, threshold_applied=self._alert_threshold,
                azimuth_deg=getattr(fusion_result, "best_azimuth", 0.0),
                best_station=getattr(fusion_result, "best_station", ""),
                stations_active=getattr(fusion_result, "active", 0),
                total_stations=getattr(fusion_result, "total_stations", 0),
                timestamp=datetime.now(timezone.utc).isoformat(),
                reason=f"prob {prob:.3f} in [{self._threshold}, {self._alert_threshold})",
                decision_time_ms=elapsed,
            )
        return None


class NoDataRule(DecisionRule):
    """No stations → NO_DATA."""

    name = "no_data"

    def evaluate(self, fusion_result: Any, context: Any = None) -> AlertDecision | None:
        total = getattr(fusion_result, "total_stations", 0)
        if total == 0:
            import time
            t0 = time.perf_counter()
            elapsed = (time.perf_counter() - t0) * 1000
            return AlertDecision(
                level=AlertLevel.NO_DATA, label="NO_DATA",
                reason="no stations available", decision_time_ms=elapsed,
                timestamp=datetime.now(timezone.utc).isoformat(),
            )
        return None


class MinimumStationRule(DecisionRule):
    """Not enough active stations → NORMAL."""

    name = "minimum_station"

    def __init__(self, min_stations: int = 1):
        self._min_stations = min_stations

    def evaluate(self, fusion_result: Any, context: Any = None) -> AlertDecision | None:
        active = getattr(fusion_result, "active", 0)
        if active < self._min_stations:
            prob = getattr(fusion_result, "max_probability", 0.0)
            # Only if probability is above watch threshold — otherwise NORMAL applies
            if prob >= 0.4:
                import time
                t0 = time.perf_counter()
                elapsed = (time.perf_counter() - t0) * 1000
                return AlertDecision(
                    level=AlertLevel.NORMAL, label="NORMAL",
                    probability=prob,
                    stations_active=active,
                    total_stations=getattr(fusion_result, "total_stations", 0),
                    timestamp=datetime.now(timezone.utc).isoformat(),
                    reason=f"insufficient stations: {active} < {self._min_stations}",
                    decision_time_ms=elapsed,
                )
        return None


class DecisionEngine:
    """Orchestrate DecisionRules to produce AlertDecision.

    Rules evaluated in order.  First non-None result wins.
    If no rule fires → NORMAL.

    Usage:
        engine = DecisionEngine(rules=[NoDataRule(), AlertThresholdRule(threshold=0.8)])
        decision = engine.decide(fusion_result)
    """

    def __init__(self, rules: list[DecisionRule] | None = None):
        self._rules = rules or []

    def decide(self, fusion_result: Any) -> AlertDecision:
        """Evaluate all rules, return first matching decision."""
        for rule in self._rules:
            result = rule.evaluate(fusion_result)
            if result is not None:
                return result

        # Default: NORMAL
        import time
        t0 = time.perf_counter()
        elapsed = (time.perf_counter() - t0) * 1000
        prob = getattr(fusion_result, "max_probability", 0.0)
        return AlertDecision(
            level=AlertLevel.NORMAL, label="NORMAL",
            probability=prob,
            reason=f"no rule fired for prob={prob:.3f}",
            timestamp=datetime.now(timezone.utc).isoformat(),
            decision_time_ms=elapsed,
        )
