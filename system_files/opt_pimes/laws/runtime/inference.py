import time

from generate_runtime_tensor import generate_runtime_tensor
from predictor import RuntimePredictor
from torch_utils import prepare_cosmic_inputs

from validator import RuntimeValidator
from runtime_logger import RuntimeLogger
from prediction_metadata import build_prediction_metadata


# ----------------------------------------------------------------------
# Predictor cache
# One RuntimePredictor instance per (checkpoint, device)
# ----------------------------------------------------------------------
_PREDICTOR_CACHE = {}


def _get_predictor(checkpoint_path, device="cpu"):
    """
    Return cached RuntimePredictor.
    """

    cache_key = (checkpoint_path, device)

    if cache_key not in _PREDICTOR_CACHE:
        _PREDICTOR_CACHE[cache_key] = RuntimePredictor(
            checkpoint_path=checkpoint_path,
            device=device,
        )

    return _PREDICTOR_CACHE[cache_key]


def run_inference(
    checkpoint_path,
    year,
    month,
    day,
    station_code,
    data_root,
    kp_norm=0.0,
    dst_norm=0.0,
):
    """
    Execute one complete runtime inference.
    """

    # ----------------------------------------------------------
    # Initialize
    # ----------------------------------------------------------
    total_start = time.perf_counter()

    logger = RuntimeLogger()

    predictor = _get_predictor(
        checkpoint_path=checkpoint_path,
        device="cpu",
    )

    # ----------------------------------------------------------
    # Generate runtime tensor
    # ----------------------------------------------------------
    tensor_start = time.perf_counter()

    tensor = generate_runtime_tensor(
        year=year,
        month=month,
        day=day,
        station=station_code,
        data_root=data_root,
    )

    tensor_elapsed = time.perf_counter() - tensor_start

    # ----------------------------------------------------------
    # Prepare cosmic input
    # ----------------------------------------------------------
    x_cosmic = prepare_cosmic_inputs(
        kp_norm=kp_norm,
        dst_norm=dst_norm,
    )

    # ----------------------------------------------------------
    # Validate runtime inputs
    # ----------------------------------------------------------
    RuntimeValidator.validate_tensor(tensor)
    RuntimeValidator.validate_cosmic(x_cosmic)

    # ----------------------------------------------------------
    # Model inference
    # ----------------------------------------------------------
    prediction_start = time.perf_counter()

    prediction = predictor.predict_station(
        tensor=tensor,
        station_code=station_code,
        x_cosmic=x_cosmic,
    )

    prediction_elapsed = (
        time.perf_counter() - prediction_start
    )

    # ----------------------------------------------------------
    # Total runtime
    # ----------------------------------------------------------
    total_elapsed = (
        time.perf_counter() - total_start
    )

    # ----------------------------------------------------------
    # Console timing
    # ----------------------------------------------------------
    print()

    print(
        f"Tensor generation : {tensor_elapsed:.3f} s"
    )

    print(
        f"Inference        : {prediction_elapsed:.3f} s"
    )

    print(
        f"Total            : {total_elapsed:.3f} s"
    )

    # ----------------------------------------------------------
    # Runtime logging
    # ----------------------------------------------------------
    logger.log_success(
        station=station_code,
        checkpoint=checkpoint_path,
        elapsed_ms=total_elapsed * 1000.0,
    )

    # ----------------------------------------------------------
    # Production-ready metadata
    # ----------------------------------------------------------
    return build_prediction_metadata(
        prediction=prediction,
        station=station_code,
        checkpoint=checkpoint_path,
        kp_norm=kp_norm,
        dst_norm=dst_norm,
        prediction_time_ms=total_elapsed * 1000.0,
    )
