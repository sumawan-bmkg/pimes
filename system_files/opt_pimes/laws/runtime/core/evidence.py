"""
Evidence — quality-weighted inference result with EvidenceScore,
Provenance, and traceable UUIDs.

Evidence is immutable (frozen).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from core.evidence_score import EvidenceScore
from core.provenance import Provenance


@dataclass(frozen=True)
class Evidence:
    """Quality-weighted inference evidence with traceability."""

    # Tracing
    uuid: str = ""
    provenance: Provenance = field(default_factory=Provenance)
    station_code: str = ""
    created_at: str = ""

    # Core prediction
    detection_prob: float = 0.0
    azimuth_deg: float = 0.0

    # Domain scores (structured)
    score: EvidenceScore = field(default_factory=EvidenceScore)

    # Embedding
    embedding: Any = None

    # Station info
    latitude: float = 0.0
    longitude: float = 0.0
    distance_to_epicenter_km: float = 0.0

    def weight(self) -> float:
        """Combined weight for fusion."""
        return self.detection_prob * self.score.effective

    def effective_probability(self) -> float:
        """Quality-weighted probability."""
        return self.detection_prob * self.score.combined

    @staticmethod
    def create(
        station_code: str = "",
        detection_prob: float = 0.0,
        azimuth_deg: float = 0.0,
        score: EvidenceScore | None = None,
        embedding: Any = None,
        provenance: Provenance | None = None,
        latitude: float = 0.0,
        longitude: float = 0.0,
    ) -> Evidence:
        """Factory: create with auto-generated uuid and timestamp."""
        return Evidence(
            uuid=str(uuid4()),
            provenance=provenance or Provenance.create(station_code=station_code),
            station_code=station_code,
            created_at=datetime.now(timezone.utc).isoformat(),
            detection_prob=detection_prob,
            azimuth_deg=azimuth_deg,
            score=score or EvidenceScore(),
            embedding=embedding,
            latitude=latitude,
            longitude=longitude,
        )


class EvidenceBuilder:
    """Build Evidence from PredictionResult + station metadata."""

    def __init__(self, default_quality: float = 1.0, default_cosmic: float = 1.0):
        self._default_quality = default_quality
        self._default_cosmic = default_cosmic

    def build(
        self,
        prediction: Any,
        station_prior: Any = None,
        batch_uuid: str = "",
    ) -> Evidence:
        """Build Evidence from one PredictionResult."""
        station = getattr(prediction, "station_code", "")
        prob = getattr(prediction, "detection_prob", 0.0)
        az = getattr(prediction, "azimuth_deg", 0.0)
        emb = getattr(prediction, "embedding", None)
        pred_uuid = getattr(prediction, "uuid", "") or str(uuid4())

        score = self._compute_scores(prediction, station_prior)

        lat = getattr(station_prior, "latitude", 0.0) if station_prior else 0.0
        lon = getattr(station_prior, "longitude", 0.0) if station_prior else 0.0

        prov = Provenance.create(
            station_code=station,
            parent_uuid=pred_uuid,
            batch_uuid=batch_uuid,
        )

        return Evidence.create(
            station_code=station,
            detection_prob=prob,
            azimuth_deg=az,
            score=score,
            embedding=emb,
            provenance=prov,
            latitude=lat,
            longitude=lon,
        )

    def build_multi(
        self,
        predictions: list,
        station_priors: dict[str, Any] | None = None,
        batch_uuid: str = "",
    ) -> list[Evidence]:
        """Build Evidence list from multiple predictions."""
        priors = station_priors or {}
        return [
            self.build(p, priors.get(getattr(p, "station_code", "")), batch_uuid)
            for p in predictions
        ]

    def _compute_scores(self, pred: Any, prior: Any) -> EvidenceScore:
        q = self._default_quality
        if prior:
            q *= (1.0 - getattr(prior, "noise_score", 0.0) * 0.5)
            q *= min(1.0, getattr(prior, "station_sensitivity", 1.0))
        q = max(0.1, min(1.0, q))
        return EvidenceScore(
            physics=1.0, graph=1.0, temporal=1.0,
            quality=q, cosmic=self._default_cosmic,
            uncertainty=getattr(pred, "uncertainty", 0.0),
        )
