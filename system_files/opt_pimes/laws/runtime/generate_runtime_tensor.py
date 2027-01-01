from pathlib import Path
import sys
import numpy as np

from config import (
    PROJECT_ROOT,
    INITIAL_ROOT,
    PREPROCESSING_ROOT,
)

ROOT = PROJECT_ROOT

sys.path.insert(0, str(INITIAL_ROOT))
sys.path.insert(0, str(PREPROCESSING_ROOT))
sys.path.insert(
    0,
    str(PREPROCESSING_ROOT / "tensor_generation")
)

from read_mdata import read_604rcsv_new_python
from signal_processing import GeomagneticSignalProcessor
from tensor_generator import V2TensorGenerator

def pool_signal(signal, pool_size=60):
    pad_len = (pool_size - len(signal) % pool_size) % pool_size
    padded = np.pad(signal, (0, pad_len), mode="edge")
    return padded.reshape(-1, pool_size).mean(axis=1)

def generate_runtime_tensor(
    year: int,
    month: int,
    day: int,
    station: str,
    data_root: str,
):
    """
    Generate a 3-channel CWT tensor from one day of geomagnetic data.

    Returns
    -------
    tensor : np.ndarray
        Shape (3, 128, 1440), dtype float32
    """

    processor = GeomagneticSignalProcessor(
        sampling_rate=1.0
    )

    generator = V2TensorGenerator()

    raw = read_604rcsv_new_python(
        year=year,
        month=month,
        day=day,
        stn=station,
        path=data_root,
    )

    processed = processor.process_components(
        raw["H"],
        raw["D"],
        raw["Z"],
        apply_pc3=True,
    )
    h_pool = pool_signal(processed["h_pc3"])
    d_pool = pool_signal(processed["d_pc3"])
    z_pool = pool_signal(processed["z_pc3"])
    h_cwt = generator.extract_cwt_tensor(h_pool)
    d_cwt = generator.extract_cwt_tensor(d_pool)
    z_cwt = generator.extract_cwt_tensor(z_pool)
    tensor = np.stack(
        [
            h_cwt,
            d_cwt,
            z_cwt,
        ],
        axis=0,
    ).astype(np.float32)

    if tensor.shape != (3, 128, 1440):
        raise RuntimeError(
            f"Unexpected tensor shape: {tensor.shape}"
        )

    if np.isnan(tensor).any():
        raise RuntimeError("Tensor contains NaN")

    if np.isinf(tensor).any():
        raise RuntimeError("Tensor contains Inf")
    return tensor


