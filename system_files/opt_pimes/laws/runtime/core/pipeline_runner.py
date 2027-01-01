"""
PipelineRunner — sequential stage orchestrator with retry, timeout, metrics.

Integrates with StageRegistry for dependency validation.
Supports retry, timeout, skip, and detailed per-stage metrics.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Type

from core.runtime_context import RuntimeContext
from core.runtime_stage import RuntimeStage
from core.stage_registry import StageRegistry
from core.stage_result import StageResult
from core.stage_status import StageImportance, StageMetrics


@dataclass
class PipelineRunMetrics:
    """Per-stage runtime metrics collected by PipelineRunner."""
    records: int = 0
    success: int = 0
    warning: int = 0
    failed: int = 0
    elapsed_seconds: float = 0.0
    cpu_time_seconds: float = 0.0
    memory_peak_mb: float = 0.0
    retry_count: int = 0
    timed_out: bool = False
    skipped: bool = False


@dataclass
class PipelineResult:
    """Summary of one pipeline run."""
    stages_executed: int = 0
    stages_success: int = 0
    stages_failed: int = 0
    stages_skipped: int = 0
    elapsed_seconds: float = 0.0
    aborted: bool = False
    stage_results: list[StageResult] = field(default_factory=list)
    stage_metrics: dict[str, PipelineRunMetrics] = field(default_factory=dict)


class PipelineRunner:
    """Sequential pipeline orchestrator.

    Parameters
    ----------
    registry : StageRegistry | None
        If provided, stages are loaded from registry order.
        If None, use .add() to build pipeline.
    default_retry : int
        Number of retries on failure (default 0).
    default_timeout : float | None
        Timeout per stage in seconds (default None = no timeout).
    """

    def __init__(
        self,
        registry: StageRegistry | None = None,
        *stages: RuntimeStage,
        default_retry: int = 0,
        default_timeout: float | None = None,
    ):
        self._registry = registry
        self._stages: list[RuntimeStage] = list(stages)
        self._default_retry = default_retry
        self._default_timeout = default_timeout

        # Per-stage overrides
        self._retry: dict[str, int] = {}
        self._timeout: dict[str, float] = {}

    def add(self, stage: RuntimeStage) -> PipelineRunner:
        """Append an already-instantiated stage."""
        self._stages.append(stage)
        return self

    def set_retry(self, stage_name: str, count: int) -> PipelineRunner:
        self._retry[stage_name] = count
        return self

    def set_timeout(self, stage_name: str, seconds: float) -> PipelineRunner:
        self._timeout[stage_name] = seconds
        return self

    def _get_stages(self) -> list[RuntimeStage]:
        """Resolve stage list from registry + added stages."""
        if self._registry:
            # Load from registry + any additional added stages
            stages: list[RuntimeStage] = [
                self._registry.instantiate(name)
                for name in self._registry.names
            ]
            # Merge any explicitly added stages (by name)
            added_names = {s.name: s for s in self._stages}
            for i, s in enumerate(stages):
                if s.name in added_names:
                    stages[i] = added_names[s.name]
            return stages
        return list(self._stages)

    def run(
        self,
        context: RuntimeContext,
        retry: int | None = None,
        timeout: float | None = None,
    ) -> PipelineResult:
        """Execute all stages in order.

        Parameters
        ----------
        context : RuntimeContext
            Shared state container.
        retry : int | None
            Override default retry count for this run.
        timeout : float | None
            Override default timeout for this run.

        Returns
        -------
        PipelineResult
        """
        if self._registry:
            self._registry.validate_dependencies()

        result = PipelineResult()
        t0 = time.perf_counter()
        stages = self._get_stages()

        for stage in stages:
            stage_retry = self._retry.get(stage.name, retry if retry is not None else self._default_retry)
            stage_timeout = self._timeout.get(stage.name, timeout if timeout is not None else self._default_timeout)

            stage_metrics = PipelineRunMetrics()
            attempt = 0
            stage_result: StageResult | None = None

            while attempt <= stage_retry:
                if attempt > 0:
                    stage_metrics.retry_count += 1

                try:
                    if stage_timeout:
                        stage_result = self._run_with_timeout(stage, context, stage_timeout)
                    else:
                        stage_result = stage.execute(context)

                    if stage_result.is_success or stage_result.is_skipped:
                        break
                    if stage_result.is_failed and attempt >= stage_retry:
                        break

                except Exception as exc:
                    if attempt >= stage_retry:
                        # Final attempt failed — let execute() handle via on_error
                        stage_result = stage.on_error(context, exc) if hasattr(stage, 'on_error') else StageResult.failed(
                            stage_name=stage.name,
                            errors=[str(exc)],
                        )
                    else:
                        stage_result = None

                attempt += 1

            if stage_result is None:
                stage_result = StageResult.failed(stage_name=stage.name, errors=["stage returned None"])

            # Collect metrics
            stage_metrics.elapsed_seconds = stage_result.duration_seconds
            if stage_result.is_success:
                stage_metrics.success = 1
                stage_metrics.records = stage_result.metrics.records_processed
                stage_metrics.warning = len(stage_result.warnings)
            elif stage_result.is_failed:
                stage_metrics.failed = 1
            elif stage_result.is_skipped:
                stage_metrics.skipped = True

            context.pipeline.stage_results[stage.name] = stage_result
            result.stage_results.append(stage_result)
            result.stages_executed += 1

            if stage_result.is_success:
                result.stages_success += 1
            elif stage_result.is_skipped:
                result.stages_skipped += 1
            elif stage_result.is_failed:
                result.stages_failed += 1
                if stage.importance == StageImportance.CRITICAL:
                    result.aborted = True
                    if context.pipeline.logger:
                        context.pipeline.logger.warning(
                            f"[Pipeline] ABORT at {stage.name} — CRITICAL failure"
                        )
                    break

            result.stage_metrics[stage.name] = stage_metrics

        t1 = time.perf_counter()
        result.elapsed_seconds = t1 - t0
        context.pipeline.elapsed_seconds = result.elapsed_seconds

        return result

    @staticmethod
    def _run_with_timeout(
        stage: RuntimeStage,
        context: RuntimeContext,
        timeout_seconds: float,
    ) -> StageResult:
        """Execute stage with timeout using signal or thread."""
        import threading

        result_container: list[StageResult] = []

        def target():
            r = stage.execute(context)
            result_container.append(r)

        thread = threading.Thread(target=target, daemon=True)
        thread.start()
        thread.join(timeout_seconds)

        if thread.is_alive():
            return StageResult.failed(
                stage_name=stage.name,
                errors=[f"timed out after {timeout_seconds}s"],
            )

        if not result_container:
            return StageResult.failed(
                stage_name=stage.name,
                errors=["stage returned no result"],
            )

        return result_container[0]
