from pathlib import Path
import sys

ROOT = Path("/opt/pimes/laws/runtime")
sys.path.insert(0, str(ROOT))

from batch_runner import run_batch
from result_writer import save_results

results = run_batch(
    checkpoint_path="/opt/pimes/laws/checkpoints/v95_pimes_champion.pth",
    year=2025,
    month=1,
    day=1,
    data_root="/opt/pimes/laws/baseline_v1/regression_runtime",
)

outfile = save_results(
    results,
    "runtime_results.json",
    model_name="v95_pimes_champion.pth",
    run_date="2025-01-01",
)

print(outfile)
