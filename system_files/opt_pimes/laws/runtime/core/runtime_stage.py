"""
RuntimeStage — abstract base class for all pipeline stages.

Every stage in the PIMES runtime pipeline subclasses RuntimeStage.

Contract
--------
1. Implement :meth:`run(context) -> StageResult`
2. Set :attr:`name`, :attr:`importance`
3. Use dependency injection for all external dependencies

Lifecycle hooks (called by execute() in order):
    prepare(context)        — allocate resources (tensor, connections)
    validate(context)       — pre-conditions met?
    before_execute(context) — logging, metrics start
    run(context)            — main business logic (abstract)
    after_execute(context)  — post-processing, metadata
    cleanup(context)        — release resources, close handles

Scheduler integration
---------------------
pipeline = [HealthStage(...), ...]
for stage in pipeline:
    ctx.stage_results[stage.name] = stage.execute(ctx)
    if result.is_failed and stage.importance == StageImportance.CRITICAL:
        break
"""

from __future__ import annotations

import traceback
from abc import ABC, abstractmethod
from datetime import datetime, timezone

from core.runtime_context import RuntimeContext
from core.stage_result import StageResult
from core.stage_status import StageImportance, StageMetrics, StageStatus


class RuntimeStage(ABC):
    """Abstract base class for all PIMES pipeline stages.

    Subclasses must implement :meth:`run`.

    Class attributes (override in subclass):

    name : str
    importance : StageImportance
    version : str
    """

    name: str = "Unnamed"
    version: str = "0.1"
    importance: StageImportance = StageImportance.OPTIONAL

    # ------------------------------------------------------------------
    # Lifecycle hooks (override as needed)
    # ------------------------------------------------------------------

    def prepare(self, context: RuntimeContext) -> None:
        """Allocate resources.  Override for tensor/connection setup."""
        pass

    def validate(self, context: RuntimeContext) -> None:
        """Pre-condition check.  Raise to abort stage."""
        pass

    def before_execute(self, context: RuntimeContext) -> None:
        """Pre-flight.  Override for logging/metrics start."""
        pass

    @abstractmethod
    def run(self, context: RuntimeContext) -> StageResult:
        """Main business logic.  MUST be implemented.

        Returns StageResult.success() or StageResult.failed().
        If this raises, execute() catches it and calls on_error().
        """
        ...

    def after_execute(self, context: RuntimeContext) -> None:
        """Post-flight.  Override for metadata/statistics."""
        pass

    def cleanup(self, context: RuntimeContext) -> None:
        """Release resources.  Override for close/dispose."""
        pass

    # ------------------------------------------------------------------
    # Error hook (override for custom recovery)
    # ------------------------------------------------------------------

    def on_error(self, context: RuntimeContext, exc: Exception) -> StageResult:
        """Custom error handler.

        Default implementation returns a failed StageResult with
        exception messages and traceback captured.
        """
        tb = "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))
        return StageResult.failed(
            stage_name=self.name,
            importance=self.importance,
            errors=[str(exc)],
            exception_messages=[str(exc)],
            tracebacks=[tb],
        )

    # ------------------------------------------------------------------
    # Orchestrator entry point — do NOT override
    # ------------------------------------------------------------------

    def execute(self, context: RuntimeContext) -> StageResult:
        """Lifecycle orchestrator.  Timing + error handling automatic.

        Hook order:
            prepare → validate → before_execute → run → after_execute
            → cleanup

        On exception at any point: cleanup + on_error().

        Returns StageResult with accurate UTC timing.
        """
        started_at = datetime.now(timezone.utc)
        t0 = started_at.timestamp()

        try:
            self.prepare(context)
            self.validate(context)
            self.before_execute(context)
            result = self.run(context)
            self.after_execute(context)

        except Exception as exc:
            result = self.on_error(context, exc)

        finally:
            self.cleanup(context)

        t1 = datetime.now(timezone.utc)
        elapsed = t1.timestamp() - t0

        # Stamp timing (always, even for failure)
        result.started_at = started_at
        result.finished_at = t1
        result.duration_seconds = elapsed

        # Also stamp stage_name if run() didn't set it
        if not result.stage_name:
            result.stage_name = self.name

        return result
