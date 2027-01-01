"""
SignalPipeline — configurable preprocessing pipeline for ULF signals.

Orchestrates a sequence of SignalProcessors.
Processors can be registered, removed, reordered via config or API.

Features:
  - Immutable processor contract (returns new PreprocessedSignal)
  - Dependency graph (requires/provides) validates processor order
  - PipelineManifest for audit
  - PipelineStatistics for observability
"""
from __future__ import annotations

import time
import copy
from datetime import datetime, timezone
from typing import Any

from core.station_data import PreprocessedSignal
from core.signal_manifest import SignalManifest as PipelineManifest, ProcessorRecord
from core.pipeline_statistics import PipelineStatistics


class SignalProcessor:
    """Base class for signal processing steps.

    Immutable contract: process() must return a NEW PreprocessedSignal.
    Never mutate the input.

    Subclass and override process().
    Declare dependency ordering via requires/provides class attributes.
    """

    name: str = "BaseProcessor"
    version: str = "1.0"
    enabled: bool = True

    # Dependency graph
    requires: tuple[str, ...] = ()   # features needed before this runs
    provides: tuple[str, ...] = ()   # features this processor produces

    def process(self, signal: PreprocessedSignal) -> PreprocessedSignal:
        return signal

    def __repr__(self) -> str:
        return f"<{self.name} v{self.version} enabled={self.enabled}>"


class SignalPipeline:
    """Configurable sequential signal preprocessing pipeline.

    Features:
      - register/remove/insert
      - validate dependency order (requires/provides)
      - from_config() with YAML-style config
      - run() returns (signal, manifest, statistics)
    """

    def __init__(self):
        self._processors: list[SignalProcessor] = []

    def register(
        self,
        processor: SignalProcessor,
        *,
        after: str | None = None,
        before: str | None = None,
    ) -> SignalPipeline:
        """Register a processor.  Positional args place it in order."""
        if after:
            idx = self._find_index(after)
            self._processors.insert(idx + 1, processor)
        elif before:
            idx = self._find_index(before)
            self._processors.insert(idx, processor)
        else:
            self._processors.append(processor)
        return self

    def remove(self, name: str) -> SignalPipeline:
        self._processors = [p for p in self._processors if p.name != name]
        return self

    def insert_before(self, existing_name: str, processor: SignalProcessor) -> SignalPipeline:
        return self.register(processor, before=existing_name)

    def insert_after(self, existing_name: str, processor: SignalProcessor) -> SignalPipeline:
        return self.register(processor, after=existing_name)

    def validate_order(self) -> list[str]:
        """Validate that all requires/provides dependencies are satisfied.

        Returns list of error strings.  Empty = valid.
        """
        errors: list[str] = []
        provided: set[str] = set()

        for proc in self._processors:
            if not proc.enabled:
                continue
            for req in proc.requires:
                if req not in provided:
                    errors.append(
                        f"{proc.name} requires '{req}' but no prior "
                        f"processor provides it"
                    )
            for prov in proc.provides:
                provided.add(prov)

        return errors

    def run(self, signal: PreprocessedSignal) -> tuple[PreprocessedSignal, PipelineManifest, PipelineStatistics]:
        """Run all enabled processors.

        Returns (final_signal, manifest, statistics).
        """
        started = datetime.now(timezone.utc)
        t0 = time.perf_counter()

        manifest_records: list[ProcessorRecord] = []
        stats = PipelineStatistics(started_at=started.isoformat())
        result = signal

        for proc in self._processors:
            if not proc.enabled:
                manifest_records.append(ProcessorRecord(
                    name=proc.name, version=proc.version,
                    params=self._get_params(proc),
                    enabled=False,
                ))
                stats.skipped_processors += 1
                continue

            proc_start = time.perf_counter()
            try:
                result = proc.process(result)
                proc_elapsed = time.perf_counter() - proc_start
                manifest_records.append(ProcessorRecord(
                    name=proc.name, version=proc.version,
                    params=self._get_params(proc),
                    duration_seconds=proc_elapsed,
                    success=True,
                ))
                stats.processor_times[proc.name] = proc_elapsed
                stats.successful_processors += 1
            except Exception as e:
                proc_elapsed = time.perf_counter() - proc_start
                manifest_records.append(ProcessorRecord(
                    name=proc.name, version=proc.version,
                    params=self._get_params(proc),
                    duration_seconds=proc_elapsed,
                    success=False,
                    warning=str(e),
                ))
                stats.processor_times[proc.name] = proc_elapsed
                stats.failed_processors += 1
                stats.warnings.append(f"{proc.name}: {e}")

            stats.total_processors += 1

        t1 = time.perf_counter()
        finished = datetime.now(timezone.utc)

        manifest = PipelineManifest(
            processors=tuple(manifest_records),
            started_at=started.isoformat(),
            finished_at=finished.isoformat(),
            total_duration_seconds=t1 - t0,
            total_processors=stats.total_processors,
            successful_processors=stats.successful_processors,
            failed_processors=stats.failed_processors,
            warnings=tuple(stats.warnings),
            config_checksum=PipelineManifest.compute_checksum(
                [{"processor": r.name, "params": r.params} for r in manifest_records]
            ),
        )

        stats.total_duration_seconds = t1 - t0
        stats.finished_at = finished.isoformat()

        return result, manifest, stats

    @property
    def processors(self) -> list[SignalProcessor]:
        return list(self._processors)

    @property
    def names(self) -> list[str]:
        return [p.name for p in self._processors]

    @property
    def count(self) -> int:
        return len(self._processors)

    def _find_index(self, name: str) -> int:
        for i, p in enumerate(self._processors):
            if p.name == name:
                return i
        raise ValueError(f"processor '{name}' not found in pipeline")

    @staticmethod
    def _get_params(proc: SignalProcessor) -> dict:
        """Extract constructor params from processor (excludes name/version/enabled/requires/provides)."""
        skip = {"name", "version", "enabled", "requires", "provides"}
        params = {}
        for k, v in vars(proc).items():
            if not k.startswith("_") and k not in skip:
                params[k] = v
        return params

    # ------------------------------------------------------------------
    # Config-driven construction
    # ------------------------------------------------------------------

    @classmethod
    def from_config(cls, config: list[dict]) -> SignalPipeline:
        """Build pipeline from config list.

        Each entry: {"processor": "ClassName", "params": {...}}
        """
        pipeline = cls()
        for entry in config:
            proc_name = entry.get("processor", "")
            proc_cls = PROCESSOR_REGISTRY.get(proc_name)
            if proc_cls is None:
                raise ValueError(f"unknown processor: {proc_name}")
            params = entry.get("params", {})
            pipeline.register(proc_cls(**params))

        errors = pipeline.validate_order()
        if errors:
            raise ValueError(f"invalid pipeline order: {'; '.join(errors)}")

        return pipeline


# ====================================================================
# Processor registry
# ====================================================================

PROCESSOR_REGISTRY: dict[str, type[SignalProcessor]] = {}


def register_processor(cls: type[SignalProcessor]) -> type[SignalProcessor]:
    """Decorator to register a processor class."""
    PROCESSOR_REGISTRY[cls.name] = cls
    return cls
