"""
Explanation — structured explanation for scientific audit.

Stations → evidence → fusion → decision → rendered.
Renderers produce text, markdown, HTML, JSON, or dashboard format.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class StationExplanation:
    """Per-station explanation."""
    station_code: str = ""
    probability: float = 0.0
    azimuth_deg: float = 0.0
    scores: dict = field(default_factory=dict)
    summary: str = ""


@dataclass(frozen=True)
class FusionExplanation:
    """Explanation of fusion strategy."""
    strategy: str = ""
    contributing_count: int = 0
    total_count: int = 0
    best_station: str = ""
    summary: str = ""


@dataclass(frozen=True)
class DecisionExplanation:
    """Explanation of alert decision."""
    level: str = ""
    probability: float = 0.0
    threshold: float = 0.0
    reason: str = ""
    key_factors: tuple = ()


@dataclass(frozen=True)
class Explanation:
    """Structured scientific explanation.

    Stations → Evidence → Fusion → Decision.
    Renderer produces final output format.
    """
    station_explanations: tuple[StationExplanation, ...] = ()
    fusion: FusionExplanation = field(default_factory=FusionExplanation)
    decision: DecisionExplanation = field(default_factory=DecisionExplanation)
    metadata: dict = field(default_factory=dict)


class ExplanationBuilder:
    """Build structured Explanation from pipeline outputs."""

    def build(
        self,
        evidence_list: list,
        fusion_result: Any = None,
        alert_decision: Any = None,
    ) -> Explanation:
        """Build structured Explanation."""
        station_exps = []

        for ev in evidence_list:
            s = self._build_station(ev)
            station_exps.append(s)

        fusion_exp = self._build_fusion(fusion_result) if fusion_result else FusionExplanation()
        decision_exp = self._build_decision(alert_decision) if alert_decision else DecisionExplanation()

        return Explanation(
            station_explanations=tuple(station_exps),
            fusion=fusion_exp,
            decision=decision_exp,
        )

    def _build_station(self, ev: Any) -> StationExplanation:
        scores = {}
        if hasattr(ev, "score") and ev.score:
            scores = ev.score.to_dict() if hasattr(ev.score, "to_dict") else {}
        summary = (
            f"{ev.station_code}: prob={ev.detection_prob:.3f}, "
            f"az={ev.azimuth_deg:.1f}°, "
            f"quality={scores.get('quality', 0):.2f}"
        )
        return StationExplanation(
            station_code=ev.station_code,
            probability=ev.detection_prob,
            azimuth_deg=ev.azimuth_deg,
            scores=scores,
            summary=summary,
        )

    def _build_fusion(self, fr: Any) -> FusionExplanation:
        return FusionExplanation(
            strategy=getattr(fr, "strategy", ""),
            contributing_count=getattr(fr, "active", 0),
            total_count=getattr(fr, "total_stations", 0),
            best_station=getattr(fr, "best_station", ""),
            summary=f"{getattr(fr, 'strategy', '?')}: "
                    f"max_prob={getattr(fr, 'max_probability', 0):.3f}, "
                    f"contributing={getattr(fr, 'active', 0)}/{getattr(fr, 'total_stations', 0)}",
        )

    def _build_decision(self, ad: Any) -> DecisionExplanation:
        return DecisionExplanation(
            level=getattr(ad, "label", "NORMAL"),
            probability=getattr(ad, "probability", 0.0),
            threshold=getattr(ad, "threshold_applied", 0.0),
            reason=getattr(ad, "reason", ""),
            key_factors=tuple(getattr(ad, "reason", "").split("; ")),
        )


class ExplanationRenderer:
    """Render Explanation into output formats."""

    @staticmethod
    def to_text(ex: Explanation) -> str:
        lines = []
        lines.append("=== Decision ===")
        lines.append(f"  {ex.decision.level}: {ex.decision.reason}")
        if ex.fusion.summary:
            lines.append("=== Fusion ===")
            lines.append(f"  {ex.fusion.summary}")
        lines.append("=== Stations ===")
        for s in ex.station_explanations:
            lines.append(f"  {s.summary}")
        return "\n".join(lines)

    @staticmethod
    def to_markdown(ex: Explanation) -> str:
        md = ["## Decision", f"**{ex.decision.level}**: {ex.decision.reason}", ""]
        if ex.fusion.summary:
            md.append("### Fusion")
            md.append(f"Strategy: `{ex.fusion.strategy}`")
            md.append(f"Contributing: {ex.fusion.contributing_count}/{ex.fusion.total_count}")
            md.append(f"Best station: {ex.fusion.best_station}")
            md.append("")
        md.append("### Stations")
        for s in ex.station_explanations:
            md.append(f"- {s.summary}")
        return "\n".join(md)

    @staticmethod
    def to_json(ex: Explanation) -> dict:
        return {
            "decision": {
                "level": ex.decision.level,
                "probability": ex.decision.probability,
                "threshold": ex.decision.threshold,
                "reason": ex.decision.reason,
                "key_factors": list(ex.decision.key_factors),
            },
            "fusion": {
                "strategy": ex.fusion.strategy,
                "contributing": ex.fusion.contributing_count,
                "total": ex.fusion.total_count,
                "best_station": ex.fusion.best_station,
            },
            "stations": [
                {"station": s.station_code, "prob": s.probability,
                 "azimuth": s.azimuth_deg, "scores": s.scores, "summary": s.summary}
                for s in ex.station_explanations
            ],
        }
