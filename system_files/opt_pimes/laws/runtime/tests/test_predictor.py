from pathlib import Path
import sys

ROOT = Path("/opt/pimes/laws/runtime")

sys.path.insert(0, str(ROOT))

from predictor import RuntimePredictor

print("=" * 70)
print("PREDICTOR IMPORT TEST")
print("=" * 70)

predictor = RuntimePredictor(
    checkpoint_path="/opt/pimes/laws/checkpoints/v95_pimes_champion.pth",
    device="cpu",
)

print()
print(type(predictor))

print()
print(type(predictor.model))

print()
print("PREDICTOR : PASS")
