"""
RuntimeKernelExecutor — calls RuntimeKernel.run() natively.
Entry point: RuntimeKernel.run() → PipelineRunner → 16 stages.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

from .artifact_store import ArtifactStore


class RuntimeKernelExecutor:
    """Call REAL RuntimeKernel.run() — exactly as production will.

    Requires: core.runtime_kernel, stages.*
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
        """Execute RuntimeKernel.run() and capture artifacts.

        Returns: {stage: uuid} mapping.
        """
        year, month, day = date_parts
        uuids: dict[str, str] = {}

        from core.runtime_kernel import RuntimeKernel

        kernel = RuntimeKernel(
            checkpoint_path=checkpoint_path,
            year=year,
            month=month,
            day=day,
            station_codes=[station],
            data_root=self.data_root,
            kp_norm=kp_norm,
            dst_norm=dst_norm,
            output_directory=str(Path(self.data_root).parent),
        )
        kernel.initialize()
        kernel.run()

        ctx = kernel.context

        # Tensor
        tensor_data = None
        if hasattr(ctx, "tensor_data") and ctx.tensor_data:
            tensor_data = ctx.tensor_data[0].tensor

        rec_tensor = self.store.put(
            pipeline="runtimekernel", stage="tensor",
            station=station, datetime=date_str,
            data=tensor_data,
        )
        uuids["tensor"] = rec_tensor.uuid

        # Prediction
        pred_data = {}
        if hasattr(ctx, "predictions") and ctx.predictions:
            p = ctx.predictions[0]
            pred_data = {
                "detection_prob": float(getattr(p, "detection_prob", getattr(p, "probability", 0.0))),
                "detection_class": int(getattr(p, "detection_class", 0)),
                "azimuth_deg": float(getattr(p, "azimuth_deg", 0.0)),
                "azimuth_sin": float(getattr(p, "azimuth_sin", 0.0)),
                "azimuth_cos": float(getattr(p, "azimuth_cos", 0.0)),
                "gate_value": float(getattr(p, "gate_value", 0.0)),
            }

        rec_pred = self.store.put(
            pipeline="runtimekernel", stage="prediction",
            station=station, datetime=date_str,
            data=pred_data,
            parent_uuid=rec_tensor.uuid,
        )
        uuids["prediction"] = rec_pred.uuid

        # Snapshot
        snapshot = None
        if hasattr(kernel, "snapshot") and kernel.snapshot:
            snapshot = kernel.snapshot.provenance if hasattr(kernel.snapshot, "provenance") else {}

        rec_snap = self.store.put(
            pipeline="runtimekernel", stage="snapshot",
            station=station, datetime=date_str,
            data=snapshot or {},
            parent_uuid=rec_pred.uuid,
        )
        uuids["snapshot"] = rec_snap.uuid

        return uuids
