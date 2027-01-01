"""
test_kernel_debug.py — debug kernel.run() to find which stage aborts.
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(r'd:\opt\pimes\laws\runtime')))

import service_config as cfg
from core.runtime_kernel import RuntimeKernel
from core.runtime_context import RuntimeContext
from core.pipeline_runner import PipelineRunner
from core.stage_status import StageImportance

k = RuntimeKernel()
k.configuration = cfg.get_config()
k.initialize()

runner = k._build_runner()

# Same as kernel.run() but with debug
ctx = RuntimeContext()
ctx.pipeline.config = k.configuration
ctx.pipeline.logger = None

for stage in runner._stages:
    try:
        sr = stage.execute(ctx)
    except Exception as e:
        print(f'EXCEPTION in {type(stage).__name__}: {e}')
        sr = None

    if sr is None:
        print(f'{type(stage).__name__}: sr=None')
        break
    
    failed = sr.is_failed
    critical = stage.importance
    print(f'{type(stage).__name__}: succ={sr.is_success} fail={failed} skip={sr.is_skipped} crit={critical} errors={sr.errors[:1] if sr.errors else []}')
    
    if failed and critical == StageImportance.CRITICAL:
        print(f'>>> ABORT due to {type(stage).__name__} (CRITICAL+failed)')
        break
