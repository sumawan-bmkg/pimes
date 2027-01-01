from pathlib import Path
import sys
import torch

CHECKPOINT = (
    "/opt/pimes/laws/checkpoints/"
    "v95_pimes_champion.pth"
)

ROOT = Path("/opt/pimes/laws/runtime")

sys.path.insert(0, str(ROOT))

from predictor import RuntimePredictor
from generate_runtime_tensor import generate_runtime_tensor
from torch_utils import prepare_cosmic_inputs

print("=" * 70)
print("RUNTIME INFERENCE TEST")
print("=" * 70)

tensor = generate_runtime_tensor(
    year=2025,
    month=1,
    day=1,
    station="ALR",
    data_root="/opt/pimes/laws/baseline_v1/regression_runtime",
)

print()
print("Tensor")
print("Shape :", tensor.shape)
print("dtype :", tensor.dtype)


x_cosmic = prepare_cosmic_inputs()

print()
print("Cosmic")
print(x_cosmic)
print(x_cosmic.shape)
print(x_cosmic.dtype)

print()

print("Loading predictor...")

predictor = RuntimePredictor(
    checkpoint_path=CHECKPOINT,
    device="cpu",
)

print("Predictor loaded")
print(type(predictor.model))

print()

print("Preparing station inputs...")

station_id, prior_vec = predictor.prepare_station_inputs(
    "ALR"
)

print("station_id")
print(station_id)
print(station_id.shape)
print(station_id.dtype)

print()

print("prior")
print(prior_vec.shape)
print(prior_vec.dtype)

print()

print("Running inference...")

result = predictor.predict(
    tensor=tensor,
    x_cosmic=x_cosmic,
    station_id=station_id,
    prior_vec=prior_vec,
)

print("Inference finished")
print(type(result))

print()

print("Result keys")
print(result.keys())

print()

for key, value in result.items():
    print(f"{key:20s} : {value}")



