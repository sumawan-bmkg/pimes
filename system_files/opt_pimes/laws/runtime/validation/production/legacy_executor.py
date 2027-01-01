"""
LegacyExecutor — runs ORIGINAL run_inference() and captures artifacts.
Entry point: inference.py:run_inference()
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

from .artifact_store import ArtifactStore, ArtifactRecord


class LegacyExecutor:
    """Call REAL legacy run_inference(), capture all intermediate artifacts.

    Requires: inference.py, generate_runtime_tensor.py, predictor.py
              + read_604rcsv_new_python (production only)
    """

    def __init__(self, store: ArtifactStore, data_root: str):
        self.store = store
        self.data_root = data_root
        self._ensure_path()

    def _ensure_path(self):
        _runtime = Path(__file__).resolve().parents[2]
        if str(_runtime) not in sys.path:
            sys.path.insert(0, str(_runtime))

    def execute(self, station: str, date_str: str, date_parts: tuple[int, int, int],
                kp_norm: float = 0.0, dst_norm: float = 0.0,
                checkpoint_path: str = "/opt/pimes/laws/checkpoints/v95_pimes_champion.pth") -> dict[str, str]:
        """Execute legacy run_inference, capture artifacts into store.

        Returns: {stage: uuid} mapping.
        """
        year, month, day = date_parts
        uuids: dict[str, str] = {}

        # Import legacy modules
        import inference as inf_module
        from generate_runtime_tensor import generate_runtime_tensor as orig_gen_func

        # Intercept generate_runtime_tensor to capture tensor artifact
        captured = {"tensor": None}

        def intercept_gen(*args, **kwargs):
            result = orig_gen_func(*args, **kwargs)
            captured["tensor"] = result
            return result

        import generate_runtime_tensor as gen_mod
        orig_gen_ref = gen_mod.generate_runtime_tensor
        gen_mod.generate_runtime_tensor = intercept_gen

        try:
            metadata = inf_module.run_inference(
                checkpoint_path=checkpoint_path,
                year=year,
                month=month,
                day=day,
                station_code=station,
                data_root=self.data_root,
                kp_norm=kp_norm,
                dst_norm=dst_norm,
            )
        finally:
            gen_mod.generate_runtime_tensor = orig_gen_ref

        # --- Capture artifacts ---

        # Tensor
        rec_tensor = self.store.put(
            pipeline="legacy", stage="tensor",
            station=station, datetime=date_str,
            data=captured.get("tensor"),
        )
        uuids["tensor"] = rec_tensor.uuid

        # Prediction
        pred = metadata.get("prediction", {})
        rec_pred = self.store.put(
            pipeline="legacy", stage="prediction",
            station=station, datetime=date_str,
            data=pred,
            parent_uuid=rec_tensor.uuid,
        )
        uuids["prediction"] = rec_pred.uuid

        # Metadata
        rec_meta = self.store.put(
            pipeline="legacy", stage="metadata",
            station=station, datetime=date_str,
            data=metadata,
            parent_uuid=rec_pred.uuid,
        )
        uuids["metadata"] = rec_meta.uuid

        return uuids


def _ensure_dir(p: Path) -> None:
    p.mkdir(parents=True, exist_ok=True)
