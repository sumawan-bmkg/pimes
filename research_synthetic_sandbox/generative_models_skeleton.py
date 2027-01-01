"""Three-tier conditional generative model skeleton (ISOLATED SANDBOX).

Tier 1 (Runnable Baseline): Physics-based residual ULF H/D/Z generator with Z/H polarization ratio prior.
Tier 2 (Architecture Spec): Conditional 1D/2D Diffusion on CWT scalograms for rare large-magnitude tails.
Tier 3 (Architecture Spec): Conditional TimeSeries GAN + spectral/wavelet loss (mode-collapse caution).

STRICT ISOLATION: No DB connection, no production imports, no quorum override.
"""
from __future__ import annotations

from dataclasses import dataclass
import numpy as np


@dataclass(frozen=True)
class SyntheticULFConfig:
    n_samples: int = 256
    dt_sec: float = 1.0
    ulf_band_hz: tuple[float, float] = (0.01, 0.10)
    zh_prior_precursor: float = 1.25
    zh_prior_background: float = 0.45
    seed: int = 42


def generate_physics_residual_ulf(
    n_events: int,
    magnitude: np.ndarray,
    kp: np.ndarray,
    dst: np.ndarray,
    cfg: SyntheticULFConfig = SyntheticULFConfig(),
) -> dict[str, np.ndarray]:
    """Tier 1 baseline: synthesize 3-component (H, D, Z) ULF residual signals with explicit Z/H prior.

    NOTE: Purely synthetic unit-research data. NEVER write into `pocc` production tables.
    """
    rng = np.random.default_rng(cfg.seed)
    t = np.arange(cfg.n_samples, dtype=float) * cfg.dt_sec
    h_arr = np.zeros((n_events, cfg.n_samples), dtype=float)
    d_arr = np.zeros((n_events, cfg.n_samples), dtype=float)
    z_arr = np.zeros((n_events, cfg.n_samples), dtype=float)
    labels = np.zeros(n_events, dtype=int)

    for i in range(n_events):
        is_rare = magnitude[i] >= 5.5
        labels[i] = int(is_rare)
        f0 = rng.uniform(cfg.ulf_band_hz[0], cfg.ulf_band_hz[1])
        az = rng.uniform(0.0, 2.0 * np.pi)
        storm_amp = 1.0 + 0.25 * max(0.0, kp[i] / 9.0) + 0.20 * max(0.0, abs(min(dst[i], 0.0)) / 250.0)
        base_env = np.exp(-0.5 * ((t - cfg.n_samples * 0.5) / (cfg.n_samples * 0.22)) ** 2)
        wave = base_env * np.sin(2.0 * np.pi * f0 * t + rng.uniform(0, 2.0 * np.pi))

        amp_h = (1.0 + (0.6 if is_rare else 0.0)) * storm_amp
        zh_ratio = cfg.zh_prior_precursor if is_rare else cfg.zh_prior_background

        # Residual colored noise
        noise = rng.normal(0.0, 0.18 * storm_amp, size=(3, cfg.n_samples))
        h_arr[i] = amp_h * np.cos(az) * wave + noise[0]
        d_arr[i] = amp_h * np.sin(az) * wave + noise[1]
        z_arr[i] = amp_h * zh_ratio * wave + noise[2]

    return {"H": h_arr, "D": d_arr, "Z": z_arr, "label_rare": labels, "time_s": t}


class ConditionalDiffusionCWTStub:
    """Tier 2 Spec: Conditional Diffusion over (n_freqs, n_times, 3) CWT scalograms.

    Condition vector c = [magnitude_norm, kp_norm, dst_norm, ddst_dt_norm, regime_id].
    Requires calibrated 1 Hz H/D/Z waveforms and populated `geomagnetic_space_weather_daily`
    before full training [BELUM TERVERIFIKASI / PERLU TINDAKAN MANUAL].
    """
    condition_keys = ("magnitude_norm", "kp_norm", "dst_norm", "ddst_dt_norm", "regime_id")
    target_shape = "(B, 3, F_cwt, T)"
    status = "SPEC_ONLY_BLOCKED_ON_1HZ_AND_GEOMAG_DATA"


class ConditionalTimeSeriesGANStub:
    """Tier 3 Spec: Fast benchmark Conditional GAN with spectral + wavelet consistency loss.

    Known risk: mode collapse on rare large-magnitude classes (must validate via MMD,
    Wasserstein distance, Z/H polarization prior, and TSTR on cluster-aware splits).
    """
    losses = ("adversarial_wgan_gp", "stft_spectral_l1", "cwt_wavelet_l1", "zh_ratio_prior")
    status = "SPEC_ONLY_BLOCKED_ON_1HZ_AND_GEOMAG_DATA"
