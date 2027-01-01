from pathlib import Path
import sys

ROOT = Path("/opt/pimes/laws/runtime")
sys.path.insert(0, str(ROOT))

from batch_runner import run_batch


from batch_runner import get_all_stations


print("=" * 70)
print("BATCH RUNNER TEST")
print("=" * 70)

results = run_batch(
    checkpoint_path="/opt/pimes/laws/checkpoints/v95_pimes_champion.pth",
    year=2025,
    month=1,
    day=1,
    data_root="/opt/pimes/laws/baseline_v1/regression_runtime",
)

print()
print("Total results :", len(results))
print()

print(results[0])
