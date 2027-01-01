from pathlib import Path
import sys

ROOT = Path("/opt/pimes/laws/runtime")

sys.path.insert(0, str(ROOT))

from predictor import RuntimePredictor

print("=" * 70)
print("PRIOR LOADER TEST")
print("=" * 70)

predictor = RuntimePredictor(
    checkpoint_path="/opt/pimes/laws/checkpoints/v95_pimes_champion.pth",
    device="cpu",
)

station_id, prior = predictor.prepare_station_inputs("ALR")

print("station_id :", station_id)
print("prior shape:", prior.shape)
print("dtype      :", prior.dtype)

print()
print("PRIOR LOADER : PASS")
