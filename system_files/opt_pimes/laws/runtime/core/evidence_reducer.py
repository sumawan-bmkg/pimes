"""
EvidenceReducer — filters low-quality evidence before fusion.

Configurable rules:
  - min_quality: drop evidence with score.quality < threshold
  - max_uncertainty: drop evidence with score.uncertainty > threshold
  - min_probability: drop evidence with detection_prob < threshold
"""
from __future__ import annotations

from typing import Any


class EvidenceReducer:
    """Filter evidence before fusion.

    Rules applied in order:
      1. Drop None
      2. Drop by quality
      3. Drop by uncertainty
      4. Drop by probability
      5. Keep top N (optional)
    """

    def __init__(
        self,
        min_quality: float = 0.0,
        max_uncertainty: float = 1.0,
        min_probability: float = 0.0,
        max_evidence: int = 0,
    ):
        self._min_quality = min_quality
        self._max_uncertainty = max_uncertainty
        self._min_probability = min_probability
        self._max_evidence = max_evidence

    def reduce(self, evidence_list: list) -> list:
        """Filter and return reduced evidence list."""
        filtered = [e for e in evidence_list if e is not None]
        filtered = [e for e in filtered if e.score.quality >= self._min_quality]
        filtered = [e for e in filtered if e.score.uncertainty <= self._max_uncertainty]
        filtered = [e for e in filtered if e.detection_prob >= self._min_probability]

        if self._max_evidence > 0 and len(filtered) > self._max_evidence:
            filtered.sort(key=lambda e: e.weight(), reverse=True)
            filtered = filtered[:self._max_evidence]

        return filtered
