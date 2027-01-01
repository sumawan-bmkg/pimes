"""
InferenceEngine — runs PIMES model inference with full lifecycle.

Lifecycle:
  preprocess() → predict() → postprocess() → calibrate()

Isolated scientific component.  No stage orchestration.
Takes ModelInput → returns PredictionResult.
"""
from __future__ import annotations

import math
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass(frozen=True)
class PredictionResult:
    """Immutable output from model inference for one station.

    Frozen — once inference completes, result must not change.
    """
    station_code: str = ""
    detection_prob: float = 0.0
    detection_class: int = 0
    azimuth_deg: float = 0.0
    azimuth_sin: float = 0.0
    azimuth_cos: float = 0.0
    gate_value: float = 0.0
    raw_logits: Any = None
    softmax: Any = None
    uncertainty: float = 0.0
    mc_dropout_std: float = 0.0
    temperature: float = 1.0
    feature_vector: Any = None
    embedding: Any = None
    station_embedding: Any = None
    latent_feature: Any = None
    attention_weights: Any = None
    graph_feature: Any = None
    temporal_feature: Any = None
    raw_output: Any = None
    inference_time_ms: float = 0.0
    preprocess_time_ms: float = 0.0
    postprocess_time_ms: float = 0.0
    model_version: str = ""
    device: str = "cpu"
    timestamp: str = ""

    def to_dict(self) -> dict:
        return {
            "station": self.station_code,
            "detection_prob": self.detection_prob,
            "detection_class": self.detection_class,
            "azimuth_deg": self.azimuth_deg,
            "azimuth_sin": self.azimuth_sin,
            "azimuth_cos": self.azimuth_cos,
            "gate_value": self.gate_value,
            "uncertainty": self.uncertainty,
            "inference_time_ms": self.inference_time_ms,
            "model_version": self.model_version,
            "device": self.device,
            "timestamp": self.timestamp,
        }


class InferenceEngine:
    """Run PIMES model inference with lifecycle hooks.

    Lifecycle:
      preprocess()  → convert/sanitize input
      predict()     → model forward pass
      postprocess() → transform raw output
      calibrate()   → temperature scaling, uncertainty

    Usage:
        engine = InferenceEngine(model=loaded_model, device="cpu")
        result = engine.predict(model_input)
    """

    def __init__(
        self,
        model: Any = None,
        device: str = "cpu",
        model_version: str = "",
        temperature: float = 1.0,
    ):
        self._model = model
        self._device = device
        self._model_version = model_version
        self._temperature = temperature

    def predict(self, model_input: Any) -> PredictionResult:
        """Full inference pipeline: preprocess → predict → postprocess → calibrate."""
        t_total = time.perf_counter()

        # 1. Preprocess
        t0 = time.perf_counter()
        processed = self.preprocess(model_input)
        t_pre = time.perf_counter() - t0

        # 2. Predict
        t0 = time.perf_counter()
        raw = self._forward(processed)
        t_pred = time.perf_counter() - t0

        # 3. Postprocess
        t0 = time.perf_counter()
        parsed = self.postprocess(raw)
        t_post = time.perf_counter() - t0

        # 4. Calibrate
        t0 = time.perf_counter()
        calibrated = self.calibrate(parsed)
        t_cal = time.perf_counter() - t0

        station = getattr(model_input, "station_code", "") if hasattr(model_input, "station_code") else ""
        if hasattr(model_input, "station_code"):
            station = model_input.station_code
        else:
            station = ""

        elapsed = (time.perf_counter() - t_total) * 1000

        return PredictionResult(
            station_code=station,
            detection_prob=float(calibrated.get("prob", 0.0)),
            detection_class=int(calibrated.get("cls", 0)),
            azimuth_deg=float(calibrated.get("az_deg", 0.0)),
            azimuth_sin=float(calibrated.get("az_sin", 0.0)),
            azimuth_cos=float(calibrated.get("az_cos", 0.0)),
            gate_value=float(calibrated.get("gate", 0.0)),
            raw_logits=calibrated.get("logits"),
            softmax=calibrated.get("softmax"),
            uncertainty=float(calibrated.get("uncertainty", 0.0)),
            mc_dropout_std=float(calibrated.get("mc_std", 0.0)),
            temperature=self._temperature,
            feature_vector=calibrated.get("features"),
            embedding=calibrated.get("embedding"),
            inference_time_ms=elapsed,
            preprocess_time_ms=t_pre * 1000,
            postprocess_time_ms=t_post * 1000,
            model_version=self._model_version,
            device=self._device,
            timestamp=datetime.now(timezone.utc).isoformat(),
        )

    def preprocess(self, model_input: Any) -> Any:
        """Preprocess model input.  Override for custom logic."""
        return model_input

    def _forward(self, processed: Any) -> Any:
        """Real V9.5 model forward pass via V95PimesInference.predict().

        Input signal from InferenceInputBuilder carries tensor + cosmic.
        processed is a ModelInput with to_model_dict().

        ponytail: support batch inference.
        add when: batch > 1 confirmed stable for V9.5.
        """
        if self._model is None:
            return {"logits": None, "features": None, "embedding": None,
                    "prob": 0.0, "cls": 0, "az_sin": 0.0, "az_cos": 0.0, "gate": 0.0}

        import torch
        import sys
        from pathlib import Path
        _runtime = Path(__file__).resolve().parents[1]
        if str(_runtime) not in sys.path:
            sys.path.insert(0, str(_runtime))
        from torch_utils import prepare_cosmic_inputs
        from app.utils.prior_loader import get_prior_for_station

        model_dict = processed.to_model_dict()

        x_img = torch.from_numpy(model_dict["image"]).unsqueeze(0).float()
        x_cosmic = prepare_cosmic_inputs(
            kp_norm=float(model_dict["cosmic"][0]),
            dst_norm=float(model_dict["cosmic"][1]),
        )
        station_code = getattr(processed, "station_code", "")
        sid_int, prior_vec = get_prior_for_station(station_code, device=self._device)
        sid = torch.tensor([sid_int], dtype=torch.long)
        prior = prior_vec.unsqueeze(0).float()

        return self._model.predict(x_img, x_cosmic, sid, prior)

    def postprocess(self, raw: Any) -> dict:
        """Transform raw model output into unified structured dict.

        Handles both V95PimesInference output and legacy format.
        """
        if not isinstance(raw, dict):
            raw = {"raw": raw}
        # V95 returns: detection_prob, detection_class, azimuth_deg, azimuth_sin, azimuth_cos, gate_value
        # Legacy returns: prob, cls, az_sin, az_cos, gate, az_deg
        prob = float(raw.get("detection_prob", 0.0))
        cls = int(raw.get("detection_class", 0))
        az_sin = float(raw.get("azimuth_sin", 0.0))
        az_cos = float(raw.get("azimuth_cos", 0.0))
        az_deg = float(raw.get("azimuth_deg", 0.0))
        gate = float(raw.get("gate_value", 0.0))
        if not az_deg and (az_sin or az_cos):
            az_deg = math.degrees(math.atan2(az_sin, az_cos)) % 360
        return {
            "logits": raw.get("logits"),
            "features": raw.get("features"),
            "embedding": raw.get("embedding"),
            "prob": prob,
            "cls": cls,
            "az_sin": az_sin,
            "az_cos": az_cos,
            "gate": gate,
            "az_deg": az_deg % 360,
        }

    def calibrate(self, parsed: dict) -> dict:
        """Calibrate probabilities, apply temperature scaling."""
        prob = float(parsed.get("prob", 0.0))
        if self._temperature != 1.0:
            # ponytail: proper temperature scaling
            prob = prob ** (1.0 / self._temperature)
        parsed["prob"] = max(0.0, min(1.0, prob))
        return parsed

    @property
    def device(self) -> str:
        return self._device

    @property
    def model_version(self) -> str:
        return self._model_version
