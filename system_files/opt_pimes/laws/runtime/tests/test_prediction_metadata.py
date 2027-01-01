from pathlib import Path
import sys

ROOT = Path("/opt/pimes/laws/runtime")
sys.path.insert(0, str(ROOT))

from prediction_metadata import build_prediction_metadata


print("=" * 70)
print("PREDICTION METADATA TEST")
print("=" * 70)

prediction = {
    "detection_prob": 0.91,
    "detection_class": 1,
    "azimuth_deg": 45.0,
    "azimuth_sin": 0.707,
    "azimuth_cos": 0.707,
    "gate_value": 0.95,
}

result = build_prediction_metadata(
    prediction=prediction,
    station="ALR",
    checkpoint="/opt/pimes/laws/checkpoints/v95_pimes_champion.pth",
    kp_norm=0.0,
    dst_norm=0.0,
    prediction_time_ms=123.456,
)

print(result)
print()
print("Metadata builder PASSED")
