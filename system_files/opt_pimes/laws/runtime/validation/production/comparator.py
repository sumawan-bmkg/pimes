"""
Comparator — compares legacy vs runtimekernel artifacts from store.
Generates PER_STAGE_DELTA.csv and ROOT_CAUSE_TREE.md.
"""
from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

from .artifact_store import ArtifactStore, ArtifactRecord
from .metrics import MetricResult, compare_array_pair, compare_scalar_pair


class PipelineComparator:
    """Compare two pipeline runs artifact by artifact."""

    def __init__(self, store: ArtifactStore, output_dir: str):
        self.store = store
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.metrics: list[dict] = []
        self.root_causes: list[dict] = []

    def compare_all(self) -> int:
        """Compare all matching artifacts. Returns fail count."""
        fail_count = 0
        stages = ["tensor", "prediction", "metadata", "snapshot"]

        for stage in stages:
            legacy_items = self.store.get_by_stage("legacy", stage)
            rk_items = self.store.get_by_stage("runtimekernel", stage)

            # Match by station+date
            for li in legacy_items:
                matching = [ri for ri in rk_items
                           if ri.station == li.station and ri.datetime == li.datetime]
                if not matching:
                    continue
                ri = matching[0]
                failed = self._compare_one(li, ri, stage)
                if failed:
                    fail_count += 1
                    self.root_causes.append({
                        "stage": stage,
                        "station": li.station,
                        "datetime": li.datetime,
                        "parent_uuid": li.parent_uuid,
                    })

        self._write_csv()
        self._write_root_cause()
        return fail_count

    def _compare_one(self, legacy: ArtifactRecord, rk: ArtifactRecord, stage: str) -> bool:
        """Compare two artifact records. Returns True if mismatch."""
        result: MetricResult
        failed = False

        if isinstance(legacy.data, (list, tuple)):
            legacy.data = legacy.data[0]
        import numpy as np
        if isinstance(legacy.data, np.ndarray) and isinstance(rk.data, np.ndarray):
            result = compare_array_pair(legacy.data, rk.data, name=stage)
        elif isinstance(legacy.data, dict) and isinstance(rk.data, dict):
            # Compare key by key
            all_keys = set(legacy.data.keys()) | set(rk.data.keys())
            for key in all_keys:
                lv = legacy.data.get(key)
                rv = rk.data.get(key)
                if isinstance(lv, (int, float)) and isinstance(rv, (int, float)):
                    sr = compare_scalar_pair(lv, rv, name=f"{stage}.{key}")
                    self._record_metric(stage, legacy.station, legacy.datetime, sr, key)
                    if not sr.passed:
                        failed = True
            return failed
        else:
            # Compare as repr
            result = MetricResult(name=stage, passed=str(legacy.data) == str(rk.data))

        self._record_metric(stage, legacy.station, legacy.datetime, result)
        if not result.passed:
            failed = True
        return failed

    def _record_metric(self, stage: str, station: str, dt: str,
                       result: MetricResult, detail_key: str = "") -> None:
        self.metrics.append({
            "stage": stage,
            "station": station,
            "date": dt,
            "detail": detail_key or result.name,
            "shape_match": result.shape_match,
            "dtype_match": result.dtype_match,
            "checksum_match": result.checksum_match,
            "rmse": result.rmse,
            "mae": result.mae,
            "max_diff": result.max_diff,
            "mean_diff": result.mean_diff,
            "pearson": result.pearson,
            "cosine_sim": result.cosine_sim,
            "passed": result.passed,
        })

    def _write_csv(self) -> None:
        path = self.output_dir / "PER_STAGE_DELTA.csv"
        if not self.metrics:
            path.write_text("stage,station,date,detail,shape_match,dtype_match,checksum_match,rmse,mae,max_diff,mean_diff,pearson,cosine_sim,passed\n")
            return
        keys = self.metrics[0].keys()
        with open(path, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=keys)
            w.writeheader()
            w.writerows(self.metrics)

    def _write_root_cause(self) -> None:
        path = self.output_dir / "ROOT_CAUSE_TREE.md"
        lines = ["# Root Cause Tree", "",
                 "| Stage | Station | Date | Parent UUID |",
                 "|-------|---------|------|-------------|"]
        for rc in self.root_causes:
            lines.append(f"| {rc['stage']} | {rc['station']} | {rc['datetime']} | {rc['parent_uuid']} |")
        if not self.root_causes:
            lines.append("| No mismatches found | | | |")
        path.write_text("\n".join(lines))
