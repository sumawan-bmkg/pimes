from pathlib import Path
import sys

ROOT = Path("/opt/pimes/laws/runtime")

sys.path.insert(0, str(ROOT))

from torch_utils import prepare_cosmic_inputs

print("=" * 70)
print("COSMIC INPUT TEST")
print("=" * 70)

x = prepare_cosmic_inputs()

print(x)

print(x.shape)

print(x.dtype)

print()

print("COSMIC INPUT : PASS")
