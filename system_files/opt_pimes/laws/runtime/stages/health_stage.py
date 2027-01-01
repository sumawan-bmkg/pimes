"""
HealthStage — checks system readiness before inference.

CRITICAL — pipeline aborts if health check fails.

Populates:
    ctx.health.report — full health dict
    ctx.health.checkpoint_ok
    ctx.health.device
    ctx.health.runtime_version
    ctx.health.model_version

Uses ctx.pipeline.config for paths (never imports service_config directly).
"""
from __future__ import annotations

import torch

from core.base_stage import BaseRuntimeStage
from core.runtime_context import RuntimeContext
from core.stage_output import HealthOutput
from core.stage_result import StageResult, LogEntry
from core.stage_status import StageImportance, StageMetrics
from health_check import run_health_check


class HealthStage(BaseRuntimeStage):
    """Verifies that the environment is ready for inference.

    CRITICAL — pipeline aborts if health check fails.
    """

    name: str = "Health"
    version: str = "1.0"
    importance: StageImportance = StageImportance.CRITICAL

    def validate(self, context: RuntimeContext) -> None:
        """Config must be loaded before health check."""
        if context.pipeline.config is None:
            raise ValueError("config not loaded")

    def run(self, context: RuntimeContext) -> StageResult:
        """Execute health check and populate context.health state."""
        cfg = context.pipeline.config or {}
        data = cfg.get("data", {})
        model = cfg.get("model", {})
        runtime = cfg.get("runtime", {})

        log_entries: list[LogEntry] = []
        warnings: list[str] = []
        errors: list[str] = []

        log_entries.append(self.log_info("running health check"))

        report = run_health_check(
            checkpoint_path=model.get("checkpoint", ""),
            stations_csv=data.get("stations_csv", ""),
            prior_directory=data.get("prior_directory", ""),
            output_directory=data.get("output_directory", ""),
        )
        context.health.report = report
        context.health.runtime_version = report.get("runtime_version", "")
        context.health.model_version = runtime.get("model_version", "")
        context.health.device = report.get("device", "cpu")
        context.health.checkpoint_ok = report.get("checkpoint_load", False)

        # Check each critical component
        if report.get("checkpoint_load"):
            log_entries.append(self.log_info("checkpoint loaded"))
        else:
            errors.append("checkpoint failed to load")
            log_entries.append(self.log_error("checkpoint failed to load"))

        if report.get("stations_csv_exists"):
            log_entries.append(self.log_info("stations csv found"))
        else:
            errors.append("stations csv missing")
            log_entries.append(self.log_error("stations csv missing"))

        if report.get("prior_directory_exists"):
            prior_count = report.get("prior_file_count", 0)
            log_entries.append(self.log_info(f"prior directory found, {prior_count} files"))
        else:
            warnings.append("prior directory missing")
            log_entries.append(self.log_warning("prior directory missing"))

        if report.get("output_directory_writable"):
            log_entries.append(self.log_info("output directory writable"))
        else:
            errors.append("output directory not writable")
            log_entries.append(self.log_error("output directory not writable"))

        # Device info
        device = report.get("device", "cpu")
        log_entries.append(self.log_info(f"using device: {device}"))

        if device == "cpu" and torch.cuda.is_available():
            warnings.append("CUDA available but not used")
            log_entries.append(self.log_warning("CUDA available but not used"))

        if errors:
            return StageResult.failed(
                stage_name=self.name,
                importance=self.importance,
                errors=errors,
                log_entries=log_entries,
                metrics=StageMetrics(warnings=len(warnings), errors=len(errors)),
                output=HealthOutput(
                    runtime_version=context.health.runtime_version,
                    model_version=context.health.model_version,
                    device=context.health.device,
                    checkpoint_ok=context.health.checkpoint_ok,
                    report=report,
                ),
            )

        return StageResult.success(
            stage_name=self.name,
            importance=self.importance,
            warnings=warnings,
            log_entries=log_entries,
            metrics=StageMetrics(
                records_processed=1,
                records_success=1,
                warnings=len(warnings),
            ),
            output=HealthOutput(
                runtime_version=context.health.runtime_version,
                model_version=context.health.model_version,
                device=context.health.device,
                checkpoint_ok=context.health.checkpoint_ok,
                report=report,
            ),
        )
