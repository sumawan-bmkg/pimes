"""
ArchiveStage — wraps archive_results as a RuntimeStage.

Reads:  context.inference.results
Writes: context.persistence.archive_path

Uses exact same archive_results function as legacy scheduler.
No scientific change.
"""
from __future__ import annotations

from pathlib import Path

from core.base_stage import BaseRuntimeStage
from core.runtime_context import RuntimeContext
from core.stage_result import StageResult, LogEntry, StageMetrics
from core.stage_status import StageImportance
from core.stage_output import StageOutput
from dataclasses import dataclass

from archive_writer import archive_results
from result_writer import save_results

import service_config as cfg


class ArchiveStage(BaseRuntimeStage):
    """Save runtime_results.json and archive a copy.

    OPTIONAL — pipeline continues even if archive fails.
    """

    name: str = "Archive"
    version: str = "1.0"
    importance: StageImportance = StageImportance.OPTIONAL

    def validate(self, context: RuntimeContext) -> None:
        if context.inference.results is None:
            raise ValueError("no inference results")

    def run(self, context: RuntimeContext) -> StageResult:
        results = context.inference.results or []
        now = None
        if context.pipeline.snapshot and context.pipeline.snapshot.run_time:
            now = context.pipeline.snapshot.run_time
        from datetime import datetime
        run_time = now or datetime.now().isoformat()
        log_entries: list[LogEntry] = []
        warnings: list[str] = []

        # 1. Save runtime_results.json
        output_file = Path(cfg.OUTPUT_DIRECTORY) / "runtime_results.json"
        try:
            save_results(
                results=results,
                output_path=output_file,
                model_name=cfg.MODEL_VERSION,
                run_date=run_time,
            )
            log_entries.append(self.log_info(f"JSON written: {output_file}"))
        except Exception as e:
            warnings.append(f"JSON write failed: {e}")
            log_entries.append(self.log_warning(f"JSON write failed: {e}"))

        # 2. Archive
        try:
            archive_path = archive_results(output_file)
            context.persistence.archive_path = archive_path
            log_entries.append(self.log_info(f"Archive written: {archive_path}"))
        except Exception as e:
            warnings.append(f"archive failed: {e}")
            log_entries.append(self.log_warning(f"archive failed: {e}"))

        return StageResult.success(
            stage_name=self.name,
            importance=self.importance,
            warnings=warnings,
            log_entries=log_entries,
            metrics=StageMetrics(records_processed=1, records_success=1 if not warnings else 0),
            output=ArchiveStageOutput(archive_path=str(context.persistence.archive_path) if context.persistence.archive_path else ""),
        )


@dataclass
class ArchiveStageOutput(StageOutput):
    archive_path: str = ""
