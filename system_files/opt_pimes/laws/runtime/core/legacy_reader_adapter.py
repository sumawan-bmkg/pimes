"""
LegacyReaderAdapter — wraps read_604rcsv_new_python as stable RawStationData provider.

Zero-data-modification policy:
- Calls legacy reader EXACTLY as legacy runtime does.
- Converts only: numpy arrays → RawStationData rows (string repr for IEEE-754 exact float roundtrip).
- No filtering, no scaling, no reordering, no NaN replacement.
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import numpy as np

from core.station_data import RawStationData


class LegacyReaderAdapter:
    """Adapter that calls read_604rcsv_new_python and returns RawStationData.

    Usage:
        adapter = LegacyReaderAdapter()
        raw = adapter.read("ALR", 2026, 6, 11, "/opt/pimes/data/raw")
    """

    def __init__(self):
        self._reader_fn = None

    def _ensure_reader(self):
        """Lazy-import legacy reader exactly as generate_runtime_tensor does."""
        if self._reader_fn is not None:
            return
        # Match legacy import path from config.INITIAL_ROOT
        from config import INITIAL_ROOT
        if str(INITIAL_ROOT) not in sys.path:
            sys.path.insert(0, str(INITIAL_ROOT))
        from read_mdata import read_604rcsv_new_python
        self._reader_fn = read_604rcsv_new_python

    def read(
        self,
        station_code: str,
        year: int,
        month: int,
        day: int,
        data_root: str,
    ) -> RawStationData:
        """Call legacy reader, wrap result as RawStationData.

        Returns RawStationData with H/D/Z as repr-float strings in rows.
        This allows downstream stages (SignalPreprocessingStage) to
        float() → np.float64 with zero precision loss.
        """
        self._ensure_reader()

        # ── Call legacy reader EXACTLY as legacy runtime does ──
        result = self._reader_fn(year, month, day, station_code, data_root)

        # ── Extract arrays ──
        h_arr: np.ndarray = result["H"]   # float64, shape (n_records,)
        d_arr: np.ndarray = result["D"]   # float64
        z_arr: np.ndarray = result["Z"]   # float64
        times = result.get("Time", np.array([]))

        n_records = len(h_arr)

        # ── Build rows as (H, D, Z) string tuples — IEEE-754 exact via repr(hex) ──
        # float("nan") works; float(repr(np.float64(x))) may not.
        rows = []
        for i in range(n_records):
            h_str = str(h_arr[i]) if not np.isnan(h_arr[i]) else "nan"
            d_str = str(d_arr[i]) if not np.isnan(d_arr[i]) else "nan"
            z_str = str(z_arr[i]) if not np.isnan(z_arr[i]) else "nan"
            rows.append((h_str, d_str, z_str))

        # ── Determine file path (from legacy reader output) ──
        file_path_str = result.get("filename", f"{data_root}/{station_code}/S{year%100:02d}{month:02d}{day:02d}.{station_code}")
        file_path = Path(file_path_str)

        # ── Date string ──
        date_str = f"{year:04d}{month:02d}{day:02d}"

        # ── Build RawStationData ──
        raw = RawStationData(
            station_code=station_code.upper(),
            file_path=file_path,
            file_size=file_path.stat().st_size if file_path.exists() else 0,
            file_date=date_str,
            is_compressed=file_path.name.endswith(".gz"),
            file_exists=file_path.exists(),
            header=("H", "D", "Z"),
            rows=tuple(rows),
            row_count=n_records,
            component_h=True,
            component_d=True,
            component_z=True,
            h_index=0,
            d_index=1,
            z_index=2,
            timestamp_index=-1,  # no separate timestamp column
            sampling_rate_hz=1.0,
            timezone="UTC",
        )
        return raw
