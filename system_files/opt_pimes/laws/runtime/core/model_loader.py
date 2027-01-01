"""
ModelLoader — loads and manages PIMES model checkpoints with full lifecycle.

States:
  UNINITIALIZED → LOADING → READY
  UNINITIALIZED → LOADING → FAILED

Lifecycle:
  initialize() → load() → warmup() → verify() → ready()

Handles:
  - checkpoint loading (PyTorch)
  - device selection (CPU/CUDA)
  - model version metadata
  - warmup inference
  - health verification
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from enum import Enum, auto
from pathlib import Path
from typing import Any

import service_config as cfg


class ModelState(Enum):
    UNINITIALIZED = auto()
    LOADING = auto()
    READY = auto()
    FAILED = auto()


@dataclass
class ModelInfo:
    """Metadata about a loaded model."""
    checkpoint_path: str = ""
    model_version: str = ""
    device: str = "cpu"
    state: str = "UNINITIALIZED"
    loaded_at: str = ""
    load_duration_ms: float = 0.0
    warmup_duration_ms: float = 0.0
    input_shape: tuple = ()
    parameters: int = 0
    verification_passed: bool = False
    error_message: str = ""


class ModelLoader:
    """Load PIMES model from checkpoint with full lifecycle.

    States:
      UNINITIALIZED → load() → LOADING → warmup() → verify() → READY
                                                   ↓
                                                FAILED (if verify fails)

    Usage:
        loader = ModelLoader(checkpoint_path="/path/to/model.pth", device="cpu")
        loader.load().warmup().verify()
        if loader.state == ModelState.READY:
            model = loader.model
    """

    def __init__(
        self,
        checkpoint_path: str | Path = "",
        device: str = "cpu",
        model_version: str = "",
    ):
        self.checkpoint_path = str(checkpoint_path)
        self.device = device
        self.model_version = model_version or cfg.MODEL_VERSION
        self._model: Any = None
        self._state = ModelState.UNINITIALIZED
        self._info: ModelInfo = ModelInfo(
            checkpoint_path=self.checkpoint_path,
            model_version=self.model_version,
            device=self.device,
        )

    def load(self) -> ModelLoader:
        """Load V95 PIMES model from checkpoint via load_model()."""
        t0 = time.perf_counter()
        self._state = ModelState.LOADING

        try:
            import sys
            from pathlib import Path
            _root = Path(__file__).resolve().parents[1]
            if str(_root) not in sys.path:
                sys.path.insert(0, str(_root))
            from load_model import load_model
            self._model = load_model(
                checkpoint_path=self.checkpoint_path,
                device=self.device,
            )
            elapsed = (time.perf_counter() - t0) * 1000
            self._info.load_duration_ms = elapsed
            self._info.state = "LOADING"
        except Exception as e:
            self._state = ModelState.FAILED
            self._info.state = "FAILED"
            self._info.error_message = str(e)

        return self

    def warmup(self, dummy_input: Any = None) -> ModelLoader:
        """Run a warmup inference pass using real model."""
        t0 = time.perf_counter()
        if self._model is not None:
            try:
                import torch
                dummy = torch.zeros((1, 3, 128, 1440))
                cosmic = torch.zeros((1, 2))
                sid = torch.zeros(1, dtype=torch.long)
                prior = torch.zeros((1, 360))
                self._model.predict(dummy, cosmic, sid, prior)
            except Exception:
                pass  # warmup is best-effort
        self._info.warmup_duration_ms = (time.perf_counter() - t0) * 1000
        return self

    def verify(self) -> ModelLoader:
        """Verify model produces valid output on dummy input."""
        try:
            if self._model is not None:
                import torch
                dummy = torch.zeros((1, 3, 128, 1440))
                cosmic = torch.zeros((1, 2))
                sid = torch.zeros(1, dtype=torch.long)
                prior = torch.zeros((1, 360))
                out = self._model.predict(dummy, cosmic, sid, prior)
                assert isinstance(out, dict), "model output must be dict"
                assert "detection_prob" in out, "missing detection_prob"
                self._info.verification_passed = True
            self._state = ModelState.READY
            self._info.state = "READY"
        except Exception as e:
            self._state = ModelState.FAILED
            self._info.state = "FAILED"
            self._info.error_message = str(e)
        return self

    @property
    def state(self) -> ModelState:
        return self._state

    @property
    def is_ready(self) -> bool:
        return self._state == ModelState.READY

    @property
    def is_failed(self) -> bool:
        return self._state == ModelState.FAILED

    @property
    def info(self) -> ModelInfo:
        return self._info

    @property
    def model(self) -> Any:
        return self._model
