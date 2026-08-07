#!/usr/bin/env python3
"""
mine_quiescent_negatives.py — Quiescent Data Mining & Synthetic Augmentation
============================================================================
Solves the 60:1 negative-class starvation in the V9.5 training set.

Two sources of quiescent (negative) samples:
  1. Historical quiet-day mining from HDF5 scalogram archives, filtered by:
       - BMKG catalog: no seismic event within 300 km of station in 24 h
       - Space weather: Kp < 3.0 AND |Dst| < 30 nT
  2. Synthetic background injection: real quiet magnetometer noise + pink
     noise (1/f) injected into the ULF band (0.01-0.1 Hz).

Output: HDF5 file `artifacts/quiescent_pool_rebalanced.h5` targeting a
        Positive:Negative ratio of 10:1 (default).

Usage:
    python scripts/mine_quiescent_negatives.py
    python scripts/mine_quiescent_negatives.py --archive-root /data/archive \\
        --catalog /data/bmkg_catalog.csv --out artifacts/quiescent_pool_rebalanced.h5

Dependencies: numpy, scipy, h5py, pandas
"""

from __future__ import annotations

import argparse
import glob
import logging
import os
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np

try:
    import h5py
except ImportError as exc:  # pragma: no cover
    raise SystemExit("h5py required: pip install h5py") from exc

try:
    from scipy import signal as sp_signal
except ImportError as exc:  # pragma: no cover
    raise SystemExit("scipy required: pip install scipy") from exc

try:
    import pandas as pd
except ImportError as exc:  # pragma: no cover
    raise SystemExit("pandas required: pip install pandas") from exc

# ── Logging ────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("mine_quiescent")

# ── Constants ──────────────────────────────────────────────────────────
ULF_FMIN = 0.01      # Hz — lower ULF band edge
ULF_FMAX = 0.1       # Hz — upper ULF band edge
DEFAULT_SR = 1.0     # Hz — assumed sample rate for magnetometer channels
STATION_LIST = [
    "ALR", "AMB", "CLP", "GTO", "KPY", "LPS", "LUT", "LWA", "LWK",
    "MLB", "PLU", "ROT", "SBG", "SCN", "SKB", "SMI", "SRG", "SRO",
    "TNT", "TRD", "TRT", "YOG",
]


# ── Configuration ──────────────────────────────────────────────────────
@dataclass
class MiningConfig:
    """Configuration for the quiescent mining pipeline."""

    archive_root: Path = Path("/data/archive")
    bmkg_catalog: Optional[Path] = None
    out_path: Path = Path("artifacts/quiescent_pool_rebalanced.h5")
    radius_km: float = 300.0
    kp_max: float = 3.0
    dst_abs_max: float = 30.0
    target_pos_neg_ratio: float = 10.0
    synthetic_n_per_station: int = 400
    pink_noise_amp: float = 0.02
    seed: int = 42
    max_mined_per_station: int = 2000

    def __post_init__(self) -> None:
        self.archive_root = Path(self.archive_root)
        self.out_path = Path(self.out_path)


# ── Space weather filtering ────────────────────────────────────────────
def load_space_weather(csv_path: Optional[Path]) -> Dict[str, Tuple[float, float]]:
    """
    Load Kp/Dst index series from CSV.

    Expected columns: date (YYYY-MM-DD), kp, dst.
    Returns dict: {date_str: (kp, dst)}.
    """
    if csv_path is None or not Path(csv_path).exists():
        logger.warning("No space-weather CSV provided; skipping Kp/Dst filter")
        return {}
    df = pd.read_csv(csv_path)
    df["date"] = df["date"].astype(str).str[:10]
    out: Dict[str, Tuple[float, float]] = {}
    for _, row in df.iterrows():
        out[row["date"]] = (float(row["kp"]), float(row["dst"]))
    logger.info("Loaded %d space-weather days", len(out))
    return out


def load_bmkg_events(csv_path: Optional[Path]) -> List[Dict[str, float]]:
    """
    Load BMKG earthquake catalog.

    Expected columns: time (ISO), lat, lon, mag.
    Returns list of event dicts with UTC timestamp, lat, lon.
    """
    if csv_path is None or not Path(csv_path).exists():
        logger.warning("No BMKG catalog provided; treating all days as event-free")
        return []
    df = pd.read_csv(csv_path)
    events: List[Dict[str, float]] = []
    for _, row in df.iterrows():
        try:
            ts = pd.Timestamp(row["time"]).tz_localize("UTC")
        except (TypeError, ValueError):
            ts = pd.Timestamp(row["time"])
        events.append(
            {
                "ts": ts,
                "lat": float(row["lat"]),
                "lon": float(row["lon"]),
            }
        )
    logger.info("Loaded %d BMKG events", len(events))
    return events


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in km between two (lat, lon) points."""
    r_earth = 6371.0
    p1, p2 = np.radians(lat1), np.radians(lat2)
    dphi = np.radians(lat2 - lat1)
    dlmb = np.radians(lon2 - lon1)
    a = (
        np.sin(dphi / 2) ** 2
        + np.cos(p1) * np.cos(p2) * np.sin(dlmb / 2) ** 2
    )
    return float(2 * r_earth * np.arcsin(np.sqrt(a)))


def day_has_near_event(
    day: pd.Timestamp,
    station_lat: float,
    station_lon: float,
    events: List[Dict[str, float]],
    radius_km: float,
) -> bool:
    """True if any BMKG event occurred within radius_km of station on `day`."""
    day_start = day.normalize()
    day_end = day_start + pd.Timedelta(days=1)
    for ev in events:
        if not (day_start <= ev["ts"] < day_end):
            continue
        if haversine_km(station_lat, station_lon, ev["lat"], ev["lon"]) <= radius_km:
            return True
    return False


# ── Synthetic background injection ─────────────────────────────────────
def pink_noise(n_samples: int, alpha: float = 1.0, sr: float = 1.0) -> np.ndarray:
    """
    Generate pink (1/f^alpha) noise via spectral shaping of white noise.

    Args:
        n_samples: number of samples
        alpha: spectral slope exponent (1.0 = pink, 0.0 = white)
        sr: sample rate (Hz)

    Returns:
        Normalized noise array with zero mean, unit-ish std.
    """
    n = int(n_samples)
    freqs = np.fft.rfftfreq(n, d=1.0 / sr)
    freqs[0] = freqs[1]  # avoid divide-by-zero at DC
    spectrum = np.fft.rfft(np.random.randn(n))
    spectrum *= freqs ** (-alpha / 2.0)
    noise = np.fft.irfft(spectrum, n=n)
    noise -= noise.mean()
    std = noise.std()
    if std > 0:
        noise /= std
    return noise


def inject_ulf_pink_noise(
    background: np.ndarray, amp: float, sr: float = DEFAULT_SR
) -> np.ndarray:
    """
    Inject pink noise restricted to the ULF band (0.01-0.1 Hz) into a
    quiet magnetometer channel.

    Args:
        background: quiet channel trace (shape (n,))
        amp: peak amplitude of injected noise relative to background std
        sr: sample rate

    Returns:
        background + band-limited pink noise
    """
    n = len(background)
    noise_full = pink_noise(n, alpha=1.0, sr=sr) * amp * background.std()
    # Band-pass 0.01-0.1 Hz
    sos = sp_signal.butter(4, [ULF_FMIN, ULF_FMAX], btype="bandpass", fs=sr, output="sos")
    noise_ulf = sp_signal.sosfilt(sos, noise_full)
    return background + noise_ulf


# ── Historical quiet-day mining ────────────────────────────────────────
def scan_archive(
    cfg: MiningConfig,
    station: str,
    space_weather: Dict[str, Tuple[float, float]],
    events: List[Dict[str, float]],
    station_coords: Optional[Tuple[float, float]],
) -> List[Path]:
    """
    Scan HDF5 archive for quiet days at `station`.

    Returns list of file paths passing: no nearby event AND quiet space weather.
    """
    pattern = str(cfg.archive_root / f"**/scalogram_{station}_*.h5")
    files = sorted(glob.glob(pattern, recursive=True))
    quiet: List[Path] = []

    for fp in files:
        fn = Path(fp).name  # e.g. scalogram_ALR_20210115.h5
        try:
            date_str = fn.split("_")[2].split(".")[0]  # YYYYMMDD
            day = pd.Timestamp(date_str)
        except (IndexError, ValueError):
            continue

        date_iso = day.strftime("%Y-%m-%d")
        if space_weather:
            sw = space_weather.get(date_iso)
            if sw is None:
                continue
            kp, dst = sw
            if kp >= cfg.kp_max or abs(dst) >= cfg.dst_abs_max:
                continue

        if station_coords is not None and events:
            if day_has_near_event(day, *station_coords, events, cfg.radius_km):
                continue

        quiet.append(Path(fp))
        if len(quiet) >= cfg.max_mined_per_station:
            break

    return quiet


# ── HDF5 export ────────────────────────────────────────────────────────
def write_quiescent_pool(
    out_path: Path,
    mined: Dict[str, List[Tuple[str, np.ndarray]]],
    synthetic: Dict[str, List[np.ndarray]],
    n_pos_total: int,
    target_ratio: float,
) -> None:
    """
    Write balanced quiescent pool HDF5.

    Schema mirrors training H5 format:
        /daily/{station}/tensors      (3, 128, 1440) float32
        /daily/{station}/label_event  0
        /daily/{station}/source       b'mined' | b'synthetic'

    Mined samples take priority; synthetic fills remaining quota to reach
    target Positive:Negative ratio.
    """
    out_path.parent.mkdir(parents=True, exist_ok=True)

    # Compute quota: neg_needed = pos_total / target_ratio
    neg_needed = int(n_pos_total / target_ratio)
    logger.info("Target: %d negatives (pos=%d, ratio=1:%.1f)",
                neg_needed, n_pos_total, target_ratio)

    # Assemble: mined first, synthetic fills
    mined_flat: List[Tuple[str, np.ndarray, str]] = []
    for stn, items in mined.items():
        for fn, arr in items:
            mined_flat.append((stn, arr, "mined"))
    synthetic_flat: List[Tuple[str, np.ndarray, str]] = []
    for stn, arrs in synthetic.items():
        for arr in arrs:
            synthetic_flat.append((stn, arr, "synthetic"))

    pool = mined_flat
    remaining = neg_needed - len(pool)
    if remaining > 0:
        pool += synthetic_flat[:remaining]

    logger.info("Exporting %d negatives (mined=%d, synthetic=%d)",
                len(pool), len(mined_flat), min(remaining, len(synthetic_flat)))

    with h5py.File(out_path, "w") as f:
        daily = f.create_group("daily")
        for stn, arr, src in pool:
            if stn not in daily:
                daily.create_group(stn)
            g = daily[stn]
            n_existing = len(g.keys())
            key = f"sample_{n_existing:06d}"
            g.create_dataset(f"{key}/tensors", data=arr.astype(np.float32))
            g.create_dataset(f"{key}/label_event", data=np.int32(0))
            g.create_dataset(f"{key}/source", data=np.bytes_(src))
        f.attrs["target_ratio"] = float(target_ratio)
        f.attrs["n_pos_total"] = int(n_pos_total)
        f.attrs["n_neg_total"] = len(pool)
        f.attrs["mined"] = len(mined_flat)
        f.attrs["synthetic"] = len(pool) - len(mined_flat)
    logger.info("[Export] %s (%d negatives)", out_path, len(pool))


# ── Main ───────────────────────────────────────────────────────────────
def main() -> None:
    parser = argparse.ArgumentParser(description="Mine quiescent negative samples")
    parser.add_argument("--archive-root", type=Path, default=Path("/data/archive"))
    parser.add_argument("--catalog", type=Path, default=None, help="BMKG catalog CSV")
    parser.add_argument("--space-weather", type=Path, default=None, help="Kp/Dst CSV")
    parser.add_argument("--out", type=Path, default=Path("artifacts/quiescent_pool_rebalanced.h5"))
    parser.add_argument("--n-pos", type=int, default=2856, help="total positives (for ratio)")
    parser.add_argument("--ratio", type=float, default=10.0, help="pos:neg target ratio")
    parser.add_argument("--synthetic-per-station", type=int, default=400)
    parser.add_argument("--stations", type=str, default=",".join(STATION_LIST))
    parser.add_argument("--lat", type=float, default=-7.0, help="default station lat (deg)")
    parser.add_argument("--lon", type=float, default=110.0, help="default station lon (deg)")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    np.random.seed(args.seed)

    cfg = MiningConfig(
        archive_root=args.archive_root,
        bmkg_catalog=args.catalog,
        out_path=args.out,
        target_pos_neg_ratio=args.ratio,
        synthetic_n_per_station=args.synthetic_per_station,
        seed=args.seed,
    )
    stations = [s.strip() for s in args.stations.split(",") if s.strip()]

    space_weather = load_space_weather(args.space_weather)
    events = load_bmkg_events(args.catalog)
    station_coords = (args.lat, args.lon) if args.catalog else None

    mined: Dict[str, List[Tuple[str, np.ndarray]]] = {}
    synthetic: Dict[str, List[np.ndarray]] = {}

    logger.info("Scanning %d stations", len(stations))
    for stn in stations:
        quiet_files = scan_archive(cfg, stn, space_weather, events, station_coords)
        stn_mined: List[Tuple[str, np.ndarray]] = []
        for fp in quiet_files:
            try:
                with h5py.File(fp, "r") as f:
                    d = f["daily"]
                    if stn not in d:
                        continue
                    g = d[stn]
                    if "tensors" not in g:
                        continue
                    img = np.array(g["tensors"], dtype=np.float32)
                    if img.ndim == 4:
                        img = img[0]
                    stn_mined.append((fp.name, img))
            except Exception as exc:  # corrupt file
                logger.debug("Skipping %s: %s", fp, exc)
        mined[stn] = stn_mined
        logger.info("Station %s: %d quiet days mined", stn, len(stn_mined))

        # Synthetic background injection
        stn_synth: List[np.ndarray] = []
        if stn_mined:
            # Use first quiet sample as background template
            template = stn_mined[0][1][0] if stn_mined[0][1].ndim == 3 else stn_mined[0][1]
            for _ in range(cfg.synthetic_n_per_station):
                chans = []
                for c in range(template.shape[0]):
                    bg = template[c].copy()
                    chans.append(inject_ulf_pink_noise(bg, cfg.pink_noise_amp))
                stn_synth.append(np.stack(chans))
        synthetic[stn] = stn_synth
        logger.info("Station %s: %d synthetic negatives generated", stn, len(stn_synth))

    write_quiescent_pool(
        cfg.out_path, mined, synthetic,
        n_pos_total=args.n_pos, target_ratio=cfg.target_pos_neg_ratio,
    )
    logger.info("[DONE] Quiescent mining complete")


if __name__ == "__main__":
    main()
