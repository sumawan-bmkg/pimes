"""
StageReplay — replay pipeline from any stage using cached artifacts.

No recomputation. Loads artifacts from ArtifactRegistry/ArtifactStore.
"""
from __future__ import annotations

import time
from pathlib import Path
from typing import Any
from uuid import uuid4

from core.runtime_context import RuntimeContext


class StageReplay:
    """Replay pipeline from an arbitrary starting stage.

    Usage:
        replay = StageReplay(start_stage="Tensor")
        result = replay.run(ctx, stages=[TensorStage, InferenceStage, ...])
    """

    def __init__(self, start_stage: str = ""):
        self.start_stage = start_stage
        self._skip_stages: list[str] = []
        self._artifacts: dict[str, Any] = {}

    def load_artifacts(self, artifacts_dir: Path) -> None:
        """Load pre-computed artifacts from disk."""
        if not artifacts_dir.exists():
            return
        for f in sorted(artifacts_dir.glob("*.npz")):
            key = f.stem
            import numpy as np
            data = np.load(f, allow_pickle=True)
            self._artifacts[key] = dict(data)

    def set_skip_stages(self, stages: list[str]) -> None:
        """Stages to skip (previously executed)."""
        self._skip_stages = list(stages)

    def run(
        self,
        ctx: RuntimeContext,
        stages: list[Any],
        up_to_stage: str = "",
    ) -> dict:
        """Run stages, skipping pre-executed ones.

        Returns dict of stage_name → StageResult for all executed stages.
        """
        results: dict[str, Any] = {}
        start_reached = not self.start_stage
        stop_reached = False

        for stage in stages:
            name = stage.name if hasattr(stage, "name") else type(stage).__name__

            if name == self.start_stage:
                start_reached = True

            if not start_reached:
                results[name] = {"status": "SKIPPED"}
                continue

            if name in self._skip_stages:
                results[name] = {"status": "CACHED"}
                continue

            if name == up_to_stage:
                stop_reached = True

            t0 = time.perf_counter()
            try:
                sr = stage.execute(ctx)
                elapsed = (time.perf_counter() - t0) * 1000
                results[name] = {
                    "status": "OK" if sr.is_success else "FAIL",
                    "elapsed_ms": elapsed,
                    "errors": list(sr.errors) if sr.errors else [],
                }
            except Exception as e:
                elapsed = (time.perf_counter() - t0) * 1000
                results[name] = {
                    "status": "ERROR",
                    "elapsed_ms": elapsed,
                    "errors": [str(e)],
                }

            if stop_reached:
                break

        return results
