"""
Golden dataset builder — saves golden artifacts for regression testing.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np

from .legacy_extractor import ArtifactCollection


class GoldenBuilder:
    """Build permanent golden dataset from legacy pipeline outputs."""

    def __init__(self, golden_dir: str):
        self.golden_dir = Path(golden_dir)
        self.golden_dir.mkdir(parents=True, exist_ok=True)

    def save_artifact(
        self,
        station: str,
        date: str,
        scenario: str,
        legacy: ArtifactCollection,
        new: ArtifactCollection,
    ) -> str:
        """Save golden artifacts for one day."""
        day_dir = self.golden_dir / f"{station}_{date}_{scenario}"
        day_dir.mkdir(parents=True, exist_ok=True)

        # Save tensor
        if legacy.tensor is not None:
            np.save(day_dir / "tensor.npy", legacy.tensor)

        # Save prediction
        pred = {
            "detection_prob": legacy.detection_prob,
            "detection_class": legacy.detection_class,
            "azimuth_deg": legacy.azimuth_deg,
            "azimuth_sin": legacy.azimuth_sin,
            "azimuth_cos": legacy.azimuth_cos,
            "gate_value": legacy.gate_value,
        }
        with open(day_dir / "prediction.json", "w") as f:
            json.dump(pred, f, indent=2)

        # Save comparison
        cmp = {
            "station": station,
            "date": date,
            "scenario": scenario,
            "legacy": legacy.to_dict(),
            "tensor_shape": list(legacy.tensor_shape),
        }
        with open(day_dir / "runtime_snapshot.json", "w") as f:
            json.dump(cmp, f, indent=2, default=str)

        return str(day_dir)
