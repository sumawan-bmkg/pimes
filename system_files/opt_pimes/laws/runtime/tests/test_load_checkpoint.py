from pathlib import Path
import sys

ROOT = Path("/opt/pimes/laws/runtime")

sys.path.insert(0, str(ROOT))

from load_model import load_model

print("=" * 70)
print("LOAD CHECKPOINT TEST")
print("=" * 70)

checkpoint = "/opt/pimes/laws/checkpoints/v95_pimes_champion.pth"

model = load_model(
    checkpoint_path=checkpoint,
    device="cpu",
)

print()
print("MODEL TYPE")
print(type(model))

print()
print("LOAD CHECKPOINT : PASS")
