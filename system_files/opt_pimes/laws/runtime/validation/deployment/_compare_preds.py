"""Compare prediction values across cold boots."""
import service_config as cfg
from core.runtime_kernel import RuntimeKernel
from core.runtime_context import RuntimeContext

all_probs = []
all_azs = []
for i in range(3):
    k = RuntimeKernel()
    k.configuration = cfg.get_config()
    k.configuration["validation"] = {"max_age_days": 366}
    k.configuration["year"] = 2026
    k.configuration["month"] = 6
    k.configuration["day"] = 11
    k.initialize()
    runner = k._build_runner()
    ctx = RuntimeContext()
    ctx.pipeline.config = k.configuration
    for stage in runner._stages:
        stage.execute(ctx)
    preds = getattr(ctx, "predictions", [])
    for p in preds:
        all_probs.append(float(getattr(p, "detection_prob", 0)))
        all_azs.append(float(getattr(p, "azimuth_deg", 0)))

print(f"Predictions per run: {len(all_probs) // 3}")
for i in range(0, len(all_probs), 2):
    if i + 1 < len(all_probs):
        delta_p = abs(all_probs[i] - all_probs[i+1])
        delta_a = abs(all_azs[i] - all_azs[i+1])
        print(f"  pair {i//2}: prob={all_probs[i]:.15f} vs {all_probs[i+1]:.15f} delta={delta_p:.2e}")
        print(f"          az={all_azs[i]:.15f} vs {all_azs[i+1]:.15f} delta={delta_a:.2e}")
