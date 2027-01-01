"""
EvidenceScore — structured multi-domain scoring for evidence.

Package'd scores (physics, graph, temporal, quality, cosmic)
with automatic combined score computation.
"""
from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class EvidenceScore:
    """Structured multi-domain evidence scores.

    Each score in [0, 1]. Combined = product of domain scores.
    """
    physics: float = 1.0
    graph: float = 1.0
    temporal: float = 1.0
    quality: float = 1.0
    cosmic: float = 1.0
    uncertainty: float = 0.0

    @property
    def combined(self) -> float:
        """Weighted geometric mean without uncertainty."""
        scores = [s for s in (self.physics, self.graph, self.temporal, self.quality, self.cosmic) if s > 0]
        if not scores:
            return 0.0
        prod = 1.0
        for s in scores:
            prod *= s
        return prod ** (1.0 / len(scores))

    @property
    def effective(self) -> float:
        """Combined score penalized by uncertainty."""
        c = self.combined
        return max(0.0, c * (1.0 - self.uncertainty))

    def to_dict(self) -> dict:
        return {
            "physics": self.physics,
            "graph": self.graph,
            "temporal": self.temporal,
            "quality": self.quality,
            "cosmic": self.cosmic,
            "uncertainty": self.uncertainty,
            "combined": self.combined,
            "effective": self.effective,
        }
