from pathlib import Path


RUNTIME_VERSION = "1.0.0"
MODEL_VERSION = "V9.5"


def build_prediction_metadata(
    prediction,
    station,
    checkpoint,
    kp_norm,
    dst_norm,
    prediction_time_ms,
):
    """
    Build production-ready prediction metadata.

    Parameters
    ----------
    prediction : dict
        Raw prediction dictionary returned by RuntimePredictor.
    station : str
        Station code.
    checkpoint : str
        Full checkpoint path.
    kp_norm : float
        Normalized Kp index.
    dst_norm : float
        Normalized Dst index.
    prediction_time_ms : float
        Total runtime in milliseconds.

    Returns
    -------
    dict
        Production-ready prediction result.
    """

    return {
        "station": station,
        "prediction_time_ms": round(prediction_time_ms, 2),
        "checkpoint": Path(checkpoint).name,
        "model_version": MODEL_VERSION,
        "runtime_version": RUNTIME_VERSION,
        "kp": float(kp_norm),
        "dst": float(dst_norm),
        "prediction": prediction,
    }
