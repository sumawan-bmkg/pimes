"""
FusionEngine — fuses Evidence[] using configurable strategy.

Returns enriched FusionResult.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from core.fusion_strategy import FusionStrategy, WeightedAverageFusion
from core.provenance import Provenance


@dataclass
class FusionResult:
    """Result after fusing multi-station evidence."""
    timestamp: str = ""
    decision: str = "MISS"
    max_probability: float = 0.0
    mean_probability: float = 0.0
    best_azimuth: float = 0.0
    best_station: str = ""
    stations_contributing: int = 0
    total_stations: int = 0
    active: int = 0
    strategy: str = ""
    fusion_time_ms: float = 0.0
    weights: dict = field(default_factory=dict)
    evidence_scores: list = field(default_factory=list)
    metadata: dict = field(default_factory=dict)
    graph_data: Any = None
    confidence: float = 1.0
    uncertainty: float = 0.0
    participating_stations: list = field(default_factory=list)
    reasoning: str = ""
    provenance: Provenance = field(default_factory=Provenance)

    def to_dict(self) -> dict:
        return {
            "timestamp": self.timestamp,
            "decision": self.decision,
            "max_probability": self.max_probability,
            "mean_probability": self.mean_probability,
            "best_azimuth": self.best_azimuth,
            "best_station": self.best_station,
            "stations_contributing": self.stations_contributing,
            "total_stations": self.total_stations,
            "active": self.active,
            "strategy": self.strategy,
            "fusion_time_ms": self.fusion_time_ms,
            "confidence": self.confidence,
            "uncertainty": self.uncertainty,
            "participating_stations": self.participating_stations,
            "reasoning": self.reasoning,
        }


class FusionEngine:
    """Fuse evidence using configurable strategy."""

    def __init__(
        self,
        strategy: FusionStrategy | None = None,
        probability_threshold: float = 0.8,
    ):
        self._strategy = strategy or WeightedAverageFusion()
        self._threshold = probability_threshold

    def fuse(
        self,
        evidence_list: list,
        graph: Any = None,
        metadata: dict | None = None,
        context: Any = None,
    ) -> FusionResult:
        """Fuse evidence into FusionResult."""
        t0 = time.perf_counter()

        result = self._strategy.combine(evidence_list, self._threshold, graph, metadata, context)

        elapsed = (time.perf_counter() - t0) * 1000

        participating = []
        for es in result.get("evidence_scores", []):
            participating.append({
                "station": es.get("station", "?"),
                "prob": es.get("prob", 0.0),
                "weight": es.get("weight", 0.0),
                "score": es.get("score", {}),
            })

        n_contrib = result.get("contributing", 0)
        total = result.get("total", len(evidence_list))
        best_st = result.get("best_station", "")
        reasoning = f"{n_contrib}/{total} stations contribute"
        if best_st:
            reasoning += f"; best: {best_st}"

        return FusionResult(
            timestamp=datetime.now(timezone.utc).isoformat(),
            decision=result.get("decision", "MISS"),
            max_probability=float(result.get("max_prob", 0.0)),
            mean_probability=float(result.get("mean_prob", 0.0)),
            best_azimuth=float(result.get("best_azimuth", 0.0)),
            best_station=best_st,
            stations_contributing=n_contrib,
            total_stations=total,
            active=int(result.get("active", 0)),
            strategy=self._strategy.name,
            fusion_time_ms=elapsed,
            weights=result.get("weights", {}),
            evidence_scores=result.get("evidence_scores", []),
            graph_data=graph,
            confidence=result.get("max_prob", 0.0),
            uncertainty=1.0 - result.get("max_prob", 0.0),
            participating_stations=participating,
            reasoning=reasoning,
        )
