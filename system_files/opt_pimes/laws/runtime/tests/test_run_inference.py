from pathlib import Path
import sys

ROOT = Path("/opt/pimes/laws/runtime")
sys.path.insert(0, str(ROOT))

from inference import run_inference


CHECKPOINT = (
    "/opt/pimes/laws/checkpoints/"
    "v95_pimes_champion.pth"
)


print("=" * 70)
print("RUN_INFERENCE INTEGRATION TEST")
print("=" * 70)

result = run_inference(
    checkpoint_path=CHECKPOINT,
    year=2025,
    month=1,
    day=1,
    station_code="ALR",
    data_root="/opt/pimes/laws/baseline_v1/regression_runtime",
)

print()
print("Prediction")

for key, value in result.items():
    print(f"{key:20s} : {value}")

print()
print("Integration test PASSED")
