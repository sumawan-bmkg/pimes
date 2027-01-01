"""
Synthetic data generator — mimics BMKG 1Hz magnetometer signals.
"""
import numpy as np
from pathlib import Path


def generate_synthetic_day(
    seed: int = 42,
    n_samples: int = 86400,
    station_code: str = "ALR",
    scenario: str = "normal",
) -> dict:
    """Generate 1 day of synthetic magnetometer data (H, D, Z).

    Args:
        seed: random seed
        n_samples: 86400 for 1Hz 1-day data
        station_code: station identifier
        scenario: normal, storm, precursor, earthquake

    Returns:
        dict with keys: station, year, month, day, H, D, Z
    """
    rng = np.random.RandomState(seed)
    t = np.linspace(0, 86400, n_samples)

    # Base diurnal variation
    h_base = 32000 + 10 * np.sin(2 * np.pi * t / 86400)
    d_base = 2000 + 2 * np.cos(2 * np.pi * t / 43200)
    z_base = 38000 + 5 * np.sin(2 * np.pi * t / 36000)

    if scenario == "storm":
        # Magnetic storm: sudden + sustained depression
        storm = -50 * np.exp(-((t - 36000) ** 2) / (2 * 3600**2))
        h_base += storm
        d_base += storm * 0.3

    if scenario == "precursor":
        # ULF precursor: elevated Pc3 band power 2-6h before EQ
        precursor = 20 * np.exp(-((t - 72000) ** 2) / (2 * 1800**2))
        z_base += precursor * 0.5
        # Add Pc3-like oscillations
        pc3_burst = 3 * np.sin(2 * np.pi * t / 15) * np.exp(-((t - 72000) ** 2) / (2 * 1800**2))
        h_base += pc3_burst

    if scenario == "earthquake":
        # Co-seismic signal: short burst
        burst = 15 * np.sin(2 * np.pi * t / 5) * np.exp(-((t - 72000) ** 2) / (2 * 120**2))
        h_base += burst
        z_base += burst * 0.8

    # Add realistic noise
    h_noise = 0.5 * rng.randn(n_samples)
    d_noise = 0.2 * rng.randn(n_samples)
    z_noise = 0.3 * rng.randn(n_samples)

    return {
        "station": station_code,
        "year": 2025,
        "month": 1,
        "day": seed % 28 + 1,
        "H": (h_base + h_noise).astype(np.float64),
        "D": (d_base + d_noise).astype(np.float64),
        "Z": (z_base + z_noise).astype(np.float64),
    }


def generate_balanced_dataset(
    days_per_class: int = 3,
    stations: list[str] | None = None,
) -> list[dict]:
    """Generate balanced synthetic dataset across scenarios."""
    stations = stations or ["ALR", "PLU", "LWA"]
    classes = ["normal", "storm", "precursor", "earthquake"]
    dataset = []
    for cls in classes:
        for i in range(days_per_class):
            for stn in stations:
                data = generate_synthetic_day(
                    seed=hash(f"{cls}_{i}_{stn}") % 2**31,
                    station_code=stn,
                    scenario=cls,
                )
                data["scenario"] = cls
                dataset.append(data)
    return dataset
