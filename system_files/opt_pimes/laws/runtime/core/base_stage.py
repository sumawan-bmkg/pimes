"""
BaseRuntimeStage — concrete template for all scheduler stages.

Provides:
    - Automatic logger via self.logger (from context.pipeline.logger)
    - Auto-naming from class name
    - Default run() returning success
    - Convenience log_*() methods that write to both logger AND
      return LogEntry for inclusion in StageResult.log_entries
"""
from __future__ import annotations

from core.runtime_stage import RuntimeStage
from core.stage_result import StageResult, LogEntry
from core.runtime_context import RuntimeContext
from core.stage_status import StageImportance


class BaseRuntimeStage(RuntimeStage):
    """Concrete base for standard scheduler stages.

    Subclass and override :meth:`run(context)`.

    Use ``self.log_info()``, ``self.log_warning()``, ``self.log_error()``
    to write to both logger AND generate a LogEntry.

    Store LogEntry objects returned by log_*() calls and pass them to
    StageResult.success/failed via the ``log_entries`` parameter.
    """

    name: str = ""
    importance: StageImportance = StageImportance.OPTIONAL

    def __init_subclass__(cls, **kwargs):
        """Auto-name from class name if name not overridden."""
        super().__init_subclass__(**kwargs)
        if cls.name == "" or cls.name == "Unnamed":
            cls.name = cls.__name__.replace("Stage", "")

    def run(self, context: RuntimeContext) -> StageResult:
        """Override in subclass."""
        return StageResult.success(self.name, importance=self.importance)

    # ------------------------------------------------------------------
    # Logger — captured from context.pipeline.logger during execute()
    # ------------------------------------------------------------------

    @property
    def logger(self):
        return getattr(self, '_logger', None)

    def before_execute(self, context: RuntimeContext) -> None:
        """Capture logger from context."""
        self._logger = context.pipeline.logger

    # ------------------------------------------------------------------
    # Convenience log helpers — write to BOTH logger AND return LogEntry
    # ------------------------------------------------------------------

    def log_info(self, message: str) -> LogEntry:
        if self.logger:
            self.logger.info(f"[{self.name}] {message}")
        return LogEntry.info(f"[{self.name}] {message}")

    def log_warning(self, message: str) -> LogEntry:
        if self.logger:
            self.logger.warning(f"[{self.name}] {message}")
        return LogEntry.warning(f"[{self.name}] {message}")

    def log_error(self, message: str) -> LogEntry:
        if self.logger:
            self.logger.error(f"[{self.name}] {message}")
        return LogEntry.error(f"[{self.name}] {message}")
