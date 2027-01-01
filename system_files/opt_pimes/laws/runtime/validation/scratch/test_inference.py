"""
Debug InferenceStage only — check what fails.
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(r'd:\opt\pimes\laws\runtime')))

import service_config as cfg
from core.runtime_kernel import RuntimeKernel
from core.runtime_context import RuntimeContext

k = RuntimeKernel()
k.configuration = cfg.get_config()
k.configuration['year'] = 2026
k.configuration['month'] = 6
k.configuration['day'] = 11
k.initialize()

runner = k._build_runner()
ctx = RuntimeContext()
ctx.pipeline.config = k.configuration

# Run stages up to InferenceStage
for stage in runner._stages:
    name = type(stage).__name__
    sr = stage.execute(ctx)
    if sr.is_failed:
        print(f'{name}: FAILED - {sr.errors[:2] if sr.errors else "unknown"}')
        break
    if name == 'InferenceStage':
        print(f'{name}: success={sr.is_success} failed={sr.is_failed}')
        preds = getattr(ctx, 'predictions', [])
        print(f'  predictions count: {len(preds)}')
        if preds:
            p0 = preds[0]
            print(f'  first: {p0.station_code} prob={p0.detection_prob:.4f}')
        td = getattr(ctx, 'tensor_data', [])
        print(f'  tensor_data count: {len(td)}')
        if td:
            t0 = td[0]
            tensor = getattr(t0, 'tensor', None)
            print(f'  tensor[0]: station={getattr(t0,"station_code","?")}')
            if tensor is not None:
                print(f'    type={type(tensor).__name__}', end=' ')
                if hasattr(tensor, 'shape'):
                    print(f'shape={tensor.shape} dtype={tensor.dtype}', end='')
                print()
        
        # Check inference stage internals
        print(f'  stage has _builder: {hasattr(stage, "_builder")}')
        print(f'  stage has _engine: {hasattr(stage, "_engine")}')
        
        # Manually test one tensor
        if td:
            from core.inference_input_builder import InferenceInputBuilder, CosmicParams
            builder = getattr(stage, '_builder', None) or InferenceInputBuilder()
            engine = getattr(stage, '_engine', None)
            print(f'  engine: {type(engine).__name__ if engine else "None"}')
            print(f'  builder: {type(builder).__name__}')
            
            try:
                mi = builder.build(tensor=td[0], station_code=td[0].station_code, cosmic=CosmicParams())
                print(f'  build OK: image type={type(mi.image).__name__}')
                if engine:
                    result = engine.predict(mi)
                    print(f'  predict OK: prob={result.detection_prob:.4f}')
            except Exception as e:
                print(f'  manual test FAILED: {type(e).__name__}: {e}')
                import traceback
                traceback.print_exc()
        break
