"""Tests: scheduler uses PipelineRunner, no batch_runner dependency."""
from pathlib import Path

from core.runtime_kernel import RuntimeKernel
from core.event_bus import EventBus
from core.runtime_context import RuntimeContext
from core.runtime_snapshot import RuntimeSnapshot
from core.pipeline_runner import PipelineRunner

# Load scheduler source
scheduler_path = Path(r"d:\opt\pimes\laws\runtime\scheduler.py")
code = scheduler_path.read_text(encoding="utf-8")

# 1: No batch_runner module import
import_lines = [l.strip() for l in code.split("\n") if l.strip().startswith("import ") or l.strip().startswith("from ")]
batch_imports = [l for l in import_lines if "batch" in l and "batch_" in l and "BatchInference" not in l and "batch_results" not in l]
assert not batch_imports, f"scheduler.py still imports batch-related module: {batch_imports}"
print("1: No batch_runner import OK")

# 2: Uses PipelineRunner
assert "PipelineRunner" in code
assert "PipelineRunner()" in code
print("2: PipelineRunner import OK")

# 3: All stage imports present
for stage_name in ["HealthStage", "BatchInferencePipelineStage", "AlertStage", "FusionStage",
                    "ArchiveStage", "DatabaseStage", "MetricsStage"]:
    assert stage_name in code, f"Missing import: {stage_name}"
print("3: All stage imports OK")

# 4: runner.add() pattern
assert "runner.add(" in code
print("4: runner.add() pattern OK")

# 5: runner.run()
assert "runner.run(ctx)" in code
print("5: runner.run(ctx) OK")

# 6: Kernel + EventBus
assert "RuntimeKernel" in code
assert "EventBus" in code
print("6: Kernel + EventBus OK")

# 7: New stage modules import
from stages.alert_stage import AlertStage
from stages.archive_stage import ArchiveStage
from stages.database_stage import DatabaseStage
from stages.metrics_stage import MetricsStage
from stages.batch_inference_stage import BatchInferencePipelineStage
print("7: New stage imports OK")

# 8: PipelineRunner can hold all 7 stages
runner = PipelineRunner()
runner.add(HealthStage())
runner.add(BatchInferencePipelineStage())
runner.add(AlertStage())
runner.add(FusionStage())
runner.add(ArchiveStage())
runner.add(DatabaseStage())
runner.add(MetricsStage())
assert len(runner._stages) == 7
print("8: PipelineRunner 7 stages OK")

# 9: run_once signature
assert "def run_once(kernel:" in code
print("9: run_once signature OK")

# 10: No _run_batch helper
assert "_run_batch" not in code
print("10: No _run_batch OK")

print()
print("ALL PHASE 1B PIPELINE MIGRATION TESTS PASSED")
