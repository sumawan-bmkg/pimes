"""
RuntimeKernel — single entry point for the entire pipeline runtime.

Scheduler calls only::
    kernel = RuntimeKernel()
    kernel.run()

Kernel owns everything: registries, services, pipeline, context, snapshot.
No scheduler knowledge of individual stages.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from core.plugin_registry import PluginRegistry
from core.artifact_registry import ArtifactRegistry
from core.stage_registry import StageRegistry, StageInfo
from core.runtime_services import RuntimeServices
from core.runtime_context import RuntimeContext
from core.runtime_snapshot import RuntimeSnapshot
from core.pipeline_runner import PipelineRunner
from core.pipeline_manifest import PipelineManifest, DEFAULT_PIPELINE_ORDER
from core.stage_manifest import StageManifest
from core.event_bus import EventBus
from core.runtime_event import RuntimeEvent, EventType, EventScope

import stages.health_stage as health_mod
import stages.bmkg_sync_stage as sync_mod
import stages.raw_data_reader_stage as reader_mod
import stages.validation_stage as val_mod
import stages.signal_preprocessing_stage as sig_mod
import stages.tensor_stage as tensor_mod
import stages.inference_input_stage as inp_mod
import stages.inference_stage as inf_mod
import stages.prediction_metadata_stage as meta_mod
import stages.prediction_validator_stage as pv_mod
import stages.evidence_stage as ev_mod
import stages.fusion_stage as fusion_mod
import stages.alert_stage as alert_mod
import stages.archive_stage as arch_mod
import stages.database_stage as db_mod
import stages.metrics_stage as metrics_mod

import service_config as cfg


# ── Pipeline order comes from DEFAULT_PIPELINE_ORDER in pipeline_manifest ──

# Map stage name → module
STAGE_MODULE_MAP: dict[str, Any] = {
    "HealthStage": health_mod,
    "BMKGSyncStage": sync_mod,
    "RawDataReaderStage": reader_mod,
    "ValidationStage": val_mod,
    "SignalPreprocessingStage": sig_mod,
    "TensorStage": tensor_mod,
    "InferenceInputStage": inp_mod,
    "InferenceStage": inf_mod,
    "PredictionMetadataStage": meta_mod,
    "PredictionValidatorStage": pv_mod,
    "EvidenceStage": ev_mod,
    "FusionStage": fusion_mod,
    "AlertStage": alert_mod,
    "ArchiveStage": arch_mod,
    "DatabaseStage": db_mod,
    "MetricsStage": metrics_mod,
}


@dataclass
class RuntimeKernel:
    """Self-contained runtime root object.

    Scheduler usage::
        kernel = RuntimeKernel()
        kernel.initialize()
        kernel.run()              # one cycle
        kernel.shutdown()

    Or one-shot::
        kernel = RuntimeKernel()
        snapshot = kernel.run_once()
    """

    plugin_registry: PluginRegistry = field(default_factory=PluginRegistry)
    artifact_registry: ArtifactRegistry = field(default_factory=ArtifactRegistry)
    stage_registry: StageRegistry = field(default_factory=StageRegistry)
    services: RuntimeServices = field(default_factory=RuntimeServices)
    configuration: dict = field(default_factory=dict)
    event_bus: EventBus = field(default_factory=EventBus)

    def __post_init__(self):
        self.services.event_bus = self.event_bus

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def initialize(self) -> None:
        """Register default stages, plugins, artifacts."""
        self.services.initialize_all()
        self._register_default_plugins()
        self._register_default_artifacts()
        self._register_default_stages()

    def shutdown(self) -> None:
        """Shutdown all services."""
        self.services.shutdown_all()

    def health(self) -> dict:
        return self.services.health_all()

    # ------------------------------------------------------------------
    # Single cycle
    # ------------------------------------------------------------------

    def run(self, now: datetime | None = None) -> RuntimeSnapshot:
        """Execute one full pipeline cycle.

        Builds pipeline from StageRegistry, runs, collects manifests,
        builds RuntimeSnapshot.

        Returns RuntimeSnapshot (immutable).
        """
        now = now or datetime.now()

        self.event_bus.publish(
            RuntimeEvent.create(EventType.RUNTIME_STARTED, producer="kernel", scope=EventScope.GLOBAL)
        )

        # 1. Build pipeline from registry
        runner = self._build_runner()

        # 2. Execute pipeline
        ctx = RuntimeContext()
        ctx.pipeline.config = self.configuration
        ctx.pipeline.logger = None  # caller sets if needed
        pipeline_result = runner.run(ctx)

        if pipeline_result.aborted:
            raise RuntimeError("Pipeline aborted")

        # 3. Build PipelineManifest
        plugin_names = list(self.plugin_registry._plugins_by_type.keys()) if hasattr(self.plugin_registry, '_plugins_by_type') else []
        pipeline_manifest = PipelineManifest.create(
            stage_order=list(ctx.pipeline.stage_results.keys()),
            plugin_list=plugin_names,
            config=self.configuration,
            pipeline_version=cfg.RUNTIME_VERSION,
            scientific_version=cfg.MODEL_VERSION,
            checkpoint_path=cfg.CHECKPOINT_PATH,
        )

        # 4. Build StageManifests
        stage_manifests: list[dict] = []
        for stage_name, sr in ctx.pipeline.stage_results.items():
            sm = StageManifest.create(
                stage_name=stage_name,
                stage_version="1.0",
                duration_seconds=sr.duration_seconds,
                record_count=sr.metrics.records_processed,
                fail_count=sr.metrics.records_failed,
                device="cpu",
            )
            stage_manifests.append(sm.to_dict())

        # 5. Build RuntimeSnapshot
        snapshot = RuntimeSnapshot(
            runtime_version=cfg.RUNTIME_VERSION,
            model_version=cfg.MODEL_VERSION,
            run_time=now.isoformat(),
            elapsed_seconds=pipeline_result.elapsed_seconds,
            health_report=getattr(ctx.health, "report", None),
            pipeline_manifest=pipeline_manifest.to_dict(),
            stage_manifests=stage_manifests,
            batch_results=ctx.inference.results or [],
            fusion_result=ctx.fusion.result or None,
            alerts=ctx.alert.alerts,
            total_stations=ctx.inference.total_stations,
            successful_stations=ctx.inference.successful,
            missing_data_stations=ctx.inference.missing_data,
            failed_stations=ctx.inference.failed,
            total_alerts=ctx.alert.total_alerts,
        )
        ctx.pipeline.snapshot = snapshot

        self.event_bus.publish(
            RuntimeEvent.create(EventType.RUNTIME_FINISHED, producer="kernel", scope=EventScope.GLOBAL,
                                payload={"stations": ctx.inference.total_stations, "alerts": ctx.alert.total_alerts})
        )

        return snapshot

    def run_once(self, now: datetime | None = None) -> RuntimeSnapshot:
        """Alias for run()."""
        return self.run(now)

    # ------------------------------------------------------------------
    # Pipeline builder (from StageRegistry)
    # ------------------------------------------------------------------

    def _build_runner(self) -> PipelineRunner:
        """Build PipelineRunner from stage_registry using DEFAULT_PIPELINE_ORDER."""
        runner = PipelineRunner()
        for name in DEFAULT_PIPELINE_ORDER:
            info = self.stage_registry.get(name)
            if info is None:
                # Auto-register missing stage
                module = STAGE_MODULE_MAP.get(name)
                if module is None:
                    continue
                stage_class = getattr(module, name, None)
                if stage_class is None:
                    continue
                self.stage_registry.register(StageInfo(
                    name=name, stage_class=stage_class, priority=DEFAULT_PIPELINE_ORDER.index(name) * 10
                ))
                info = self.stage_registry.get(name)

            if info:
                runner.add(info.stage_class())
        return runner

    # ------------------------------------------------------------------
    # Default registrations
    # ------------------------------------------------------------------

    def register_stage(self, name: str, stage_class: type, priority: int = 100) -> None:
        """Register a stage class.  Called by plugins or config loader."""
        self.stage_registry.register(StageInfo(name=name, stage_class=stage_class, priority=priority))

    def _register_default_plugins(self) -> None:
        """Register built-in plugins."""
        from core.prediction_validators import ProbabilityValidator, AzimuthValidator, GateValidator, UncertaintyValidator, StationDuplicateValidator
        from core.decision_engine import AlertThresholdRule, WatchThresholdRule, NoDataRule, MinimumStationRule
        from core.fusion_strategy import MaxProbabilityFusion, WeightedAverageFusion

        for v in [ProbabilityValidator(), AzimuthValidator(), GateValidator(), UncertaintyValidator(), StationDuplicateValidator()]:
            try:
                self.plugin_registry.register(v)
            except TypeError:
                pass

        for r in [AlertThresholdRule(), WatchThresholdRule(), NoDataRule(), MinimumStationRule()]:
            try:
                self.plugin_registry.register(r)
            except TypeError:
                pass

        for s in [MaxProbabilityFusion(), WeightedAverageFusion()]:
            try:
                self.plugin_registry.register(s)
            except TypeError:
                pass

    def _register_default_artifacts(self) -> None:
        from core.artifact_registry import ArtifactInfo
        artifacts = [
            ArtifactInfo(name='RawStationData', artifact_type=object, tags=('input',), cacheable=False, persistable=False),
            ArtifactInfo(name='ValidatedStationData', artifact_type=object, tags=('intermediate',), cacheable=True),
            ArtifactInfo(name='PreprocessedSignal', artifact_type=object, tags=('intermediate',), cacheable=True),
            ArtifactInfo(name='TensorData', artifact_type=object, tags=('intermediate',), cacheable=True),
            ArtifactInfo(name='PredictionResult', artifact_type=object, tags=('output',), cacheable=True, persistable=True),
            ArtifactInfo(name='Evidence', artifact_type=object, tags=('output',), cacheable=True, persistable=True),
            ArtifactInfo(name='FusionResult', artifact_type=object, tags=('output',), persistable=True, cacheable=False),
            ArtifactInfo(name='AlertDecision', artifact_type=object, tags=('output', 'alert'), persistable=True, cacheable=False),
            ArtifactInfo(name='RuntimeSnapshot', artifact_type=object, tags=('output', 'metadata'), persistable=True, cacheable=False),
        ]
        for a in artifacts:
            self.artifact_registry.register(a)

    def _register_default_stages(self) -> None:
        """Register all stages from pipeline order."""
        for idx, name in enumerate(DEFAULT_PIPELINE_ORDER):
            module = STAGE_MODULE_MAP.get(name)
            if module is None:
                continue
            stage_class = getattr(module, name, None)
            if stage_class is None:
                continue
            self.stage_registry.register(StageInfo(
                name=name,
                stage_class=stage_class,
                priority=(idx + 1) * 10,
                depends_on=tuple(DEFAULT_PIPELINE_ORDER[:idx]),
            ))
