from pathlib import Path
import sys

ROOT = Path("/opt/pimes/laws/runtime")
sys.path.insert(0, str(ROOT))

import numpy as np

from validator import validate_tensor_shape


print("=" * 70)
print("VALIDATOR TEST")
print("=" * 70)

x = np.zeros(
    (3, 128, 1440),
    dtype=np.float32,
)

print(validate_tensor_shape(x))

