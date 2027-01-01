"""
FusionStrategy — abstract fusion algorithm operating on Evidence[].

Supports graph, metadata, and context for advanced strategies.
Returns enriched result dict with evidence_scores.
"""
from __future__ import annotations

import math
from abc import ABC, abstractmethod
from typing import Any


class FusionStrategy(ABC):
    """Abstract fusion strategy operating on Evidence[]."""

    @property
    @abstractmethod
    def name(self) -> str:
        ...

    @abstractmethod
    def combine(
        self,
        evidence_list: list,
        threshold: float,
        graph: Any = None,
        metadata: dict | None = None,
        context: Any = None,
    ) -> dict:
        ...


class MaxProbabilityFusion(FusionStrategy):
    """Pick evidence with highest probability."""

    name = "max_probability"

    def combine(
        self,
        evidence_list: list,
        threshold: float,
        graph: Any = None,
        metadata: dict | None = None,
        context: Any = None,
    ) -> dict:
        from core.evidence import Evidence

        if not evidence_list:
            return {"decision": "MISS", "max_prob": 0.0, "mean_prob": 0.0,
                    "contributing": 0, "total": 0, "active": 0,
                    "weights": {}, "evidence_scores": [], "best_station": "",
                    "graph": graph}

        best = max(evidence_list, key=lambda e: e.detection_prob)
        probs = [e.detection_prob for e in evidence_list]
        max_prob = best.detection_prob
        mean_prob = sum(probs) / len(probs)
        active = sum(1 for p in probs if p >= threshold)

        return {
            "decision": "ALERT" if max_prob >= threshold else "MISS",
            "max_prob": max_prob,
            "mean_prob": mean_prob,
            "best_azimuth": best.azimuth_deg if active > 0 else 0.0,
            "best_station": best.station_code if active > 0 else "",
            "contributing": active,
            "total": len(evidence_list),
            "active": active,
            "weights": {e.station_code: e.weight() for e in evidence_list},
            "evidence_scores": [{
                "station": e.station_code,
                "prob": e.detection_prob,
                "score": e.score.to_dict() if hasattr(e.score, "to_dict") else {},
                "weight": e.weight(),
            } for e in evidence_list],
            "graph": graph,
        }


class WeightedAverageFusion(FusionStrategy):
    """Weighted average by Evidence.weight()."""

    name = "weighted_average"

    def combine(
        self,
        evidence_list: list,
        threshold: float,
        graph: Any = None,
        metadata: dict | None = None,
        context: Any = None,
    ) -> dict:
        if not evidence_list:
            return {"decision": "MISS", "max_prob": 0.0, "mean_prob": 0.0,
                    "contributing": 0, "total": 0, "active": 0,
                    "weights": {}, "evidence_scores": [], "best_station": "",
                    "graph": graph}

        import math as M

        total_weight = 0.0
        weighted_az_sin = 0.0
        weighted_az_cos = 0.0
        probs = []
        active_count = 0
        weights = {}
        evidence_scores = []

        for e in evidence_list:
            prob = e.detection_prob
            probs.append(prob)
            w = e.weight()
            weights[e.station_code] = w

            evidence_scores.append({
                "station": e.station_code,
                "prob": prob,
                "effective_prob": e.effective_probability(),
                "score": e.score.to_dict() if hasattr(e.score, "to_dict") else {},
                "weight": w,
            })

            if prob >= threshold:
                az_sin = M.sin(M.radians(e.azimuth_deg))
                az_cos = M.cos(M.radians(e.azimuth_deg))
                weighted_az_sin += az_sin * w
                weighted_az_cos += az_cos * w
                total_weight += w
                active_count += 1

        max_prob = max(probs) if probs else 0.0
        mean_prob = sum(probs) / len(probs) if probs else 0.0

        if total_weight > 0:
            avg_sin = weighted_az_sin / total_weight
            avg_cos = weighted_az_cos / total_weight
            best_az = M.degrees(M.atan2(avg_sin, avg_cos))
            best_station = ""
            min_diff = 360.0
            for e in evidence_list:
                diff = abs(e.azimuth_deg - best_az)
                if diff < min_diff:
                    min_diff = diff
                    best_station = e.station_code
        else:
            best_az = 0.0
            best_station = ""

        return {
            "decision": "ALERT" if max_prob >= threshold else "MISS",
            "max_prob": max_prob,
            "mean_prob": mean_prob,
            "best_azimuth": best_az,
            "best_station": best_station,
            "contributing": active_count,
            "total": len(evidence_list),
            "active": active_count,
            "weights": weights,
            "evidence_scores": evidence_scores,
            "graph": graph,
        }
