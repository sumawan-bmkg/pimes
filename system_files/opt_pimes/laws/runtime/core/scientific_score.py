"""
ScientificScore — weighted scoring across all pipeline stages.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


# Stage → weight mapping (must sum to 1.0)
STAGE_WEIGHTS: dict[str, float] = {
    "Health": 0.0,
    "BMKGSync": 0.0,
    "RawDataRead": 0.15,
    "Validation": 0.10,
    "Preprocessor": 0.20,   # PC3
    "Tensor": 0.20,
    "InferenceInput": 0.0,
    "Inference": 0.20,
    "PredictionMetadata": 0.0,
    "PredictionValidator": 0.0,
    "Evidence": 0.05,
    "Fusion": 0.10,
    "Alert": 0.0,
    "Archive": 0.0,
    "Database": 0.0,
    "Metrics": 0.0,
}


@dataclass
class StageScore:
    stage_name: str
    weight: float
    raw_score: float = 100.0
    status: str = "PASS"
    weighted_score: float = 0.0

    def __post_init__(self):
        self.weighted_score = self.raw_score * self.weight


@dataclass
class ScientificScore:
    """Aggregate weighted scientific score across stages."""
    stage_scores: list[StageScore] = field(default_factory=list)
    overall_score: float = 0.0
    verdict: str = "NOT EVALUATED"

    @classmethod
    def from_certificates(cls, certificates: list[Any]) -> ScientificScore:
        """Build score from list of StageCertificate objects."""
        scores = []
        for cert in certificates:
            name = cert.stage_name if hasattr(cert, "stage_name") else ""
            weight = STAGE_WEIGHTS.get(name, 0.0)
            raw = cert.scientific_score if hasattr(cert, "scientific_score") else 0.0
            status = cert.status if hasattr(cert, "status") else "ERROR"
            scores.append(StageScore(
                stage_name=name, weight=weight,
                raw_score=raw, status=status,
            ))
        return cls.build_from_stages(scores)

    @classmethod
    def build_from_stages(cls, scores: list[StageScore]) -> ScientificScore:
        total_weight = sum(s.weight for s in scores)
        if total_weight == 0:
            return cls(stage_scores=scores, overall_score=100.0, verdict="PASS (no weighted stages)")

        weighted_sum = sum(s.weighted_score for s in scores)
        overall = weighted_sum / total_weight if total_weight > 0 else 0.0

        # Check for any FAIL in weighted stages
        has_fail = any(
            s.status == "FAIL" and s.weight > 0
            for s in scores
        )

        verdict = "PASS" if not has_fail and overall >= 95.0 else "FAIL"

        return cls(
            stage_scores=scores,
            overall_score=round(overall, 6),
            verdict=verdict,
        )

    def to_markdown(self) -> str:
        lines = [
            "## Scientific Acceptance Score",
            "",
            "| Stage | Weight | Score | Weighted | Status |",
            "|-------|--------|-------|----------|--------|",
        ]
        for s in self.stage_scores:
            if s.weight > 0 or s.status != "SKIP":
                lines.append(
                    f"| {s.stage_name} | {s.weight:.0%} | {s.raw_score:.2f} | {s.weighted_score:.4f} | {s.status} |"
                )
        lines.extend([
            "",
            f"**Overall: {self.overall_score:.4f}%**",
            f"**Verdict: {self.verdict}**",
        ])
        return "\n".join(lines)
