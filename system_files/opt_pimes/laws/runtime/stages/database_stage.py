"""
DatabaseStage — wraps DBWriter as a RuntimeStage.

Reads:  context.inference.results
Writes: context.persistence.batch_id

Uses exact same DBWriter as legacy scheduler.
No scientific change.
"""
from __future__ import annotations

from core.base_stage import BaseRuntimeStage
from core.runtime_context import RuntimeContext
from core.stage_result import StageResult, LogEntry, StageMetrics
from core.stage_status import StageImportance
from core.stage_output import StageOutput
from dataclasses import dataclass

from db_writer import DBWriter

import service_config as cfg


class DatabaseStage(BaseRuntimeStage):
    """Write runtime results to PostgreSQL.

    OPTIONAL — pipeline continues if DB unavailable.
    """

    name: str = "Database"
    version: str = "1.0"
    importance: StageImportance = StageImportance.OPTIONAL

    def __init__(self, writer: DBWriter | None = None):
        super().__init__()
        self._writer = writer or DBWriter()

    def validate(self, context: RuntimeContext) -> None:
        if context.inference.results is None:
            raise ValueError("no inference results")

    def run(self, context: RuntimeContext) -> StageResult:
        results = context.inference.results or []
        model_version = cfg.MODEL_VERSION
        run_time = ""
        if context.pipeline.snapshot and context.pipeline.snapshot.run_time:
            run_time = context.pipeline.snapshot.run_time
        from datetime import datetime
        run_time = run_time or datetime.now().isoformat()
        log_entries: list[LogEntry] = []
        warnings: list[str] = []

        success_count = sum(1 for r in results if r.get("status") == "ok")
        missing_count = sum(1 for r in results if r.get("status") == "missing_data")
        failed_count = sum(1 for r in results if r.get("status") == "inference_error")

        payload = {
            "runtime": {
                "model": model_version,
                "date": run_time,
                "total": len(results),
                "success": success_count,
                "missing": missing_count,
                "failed": failed_count,
            },
            "results": results,
        }

        try:
            batch_id = self._writer.write_payload(payload)
            context.persistence.batch_id = batch_id
            log_entries.append(self.log_info(f"Database batch_id={batch_id}"))
        except Exception as e:
            warnings.append(f"Database write failed: {e}")
            log_entries.append(self.log_warning(f"Database write failed: {e}"))

        return StageResult.success(
            stage_name=self.name,
            importance=self.importance,
            warnings=warnings,
            log_entries=log_entries,
            metrics=StageMetrics(records_processed=len(results), records_success=success_count),
            output=DatabaseStageOutput(batch_id=context.persistence.batch_id or 0),
        )


@dataclass
class DatabaseStageOutput(StageOutput):
    batch_id: int = 0
