"""
BMKGFileReader — reads BMKG data files into RawStationData.

Delegates CSV parsing to CSVParser.
If BMKG changes format, add a new parser class here.
Stages and validators never touch file format.
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

from core.parser import CSVParser
from core.station_data import RawStationData


class BMKGFileReader:
    """Format-agnostic BMKG data reader.

    Usage:
        reader = BMKGFileReader()
        raw = reader.read(station_code, file_path)
    """

    H_KEYWORDS = {"H", "HX", "BH", "BX"}
    D_KEYWORDS = {"D", "DX", "BD", "BX"}
    Z_KEYWORDS = {"Z", "ZX", "BZ"}
    TS_KEYWORDS = {"TIME", "TIMESTAMP", "DATETIME", "DATE_TIME", "TIME_UTC", "T"}

    def __init__(self, parser: CSVParser | None = None):
        self._parser = parser or CSVParser()

    def read(self, station_code: str, path: Path) -> RawStationData | None:
        """Read file → RawStationData.  None on failure."""
        if not path.exists():
            return None

        result = self._parser.parse(path)
        if result is None:
            return None

        header, data_rows = result
        h_upper = [h.upper().strip() for h in header]
        h_idx = next((i for i, h in enumerate(h_upper) if h in self.H_KEYWORDS), -1)
        d_idx = next((i for i, h in enumerate(h_upper) if h in self.D_KEYWORDS), -1)
        z_idx = next((i for i, h in enumerate(h_upper) if h in self.Z_KEYWORDS), -1)
        ts_idx = next((i for i, h in enumerate(h_upper) if h in self.TS_KEYWORDS), 0)
        sampling_rate = self._detect_sampling_rate(h_upper)

        return RawStationData(
            station_code=station_code,
            file_path=path,
            file_size=path.stat().st_size,
            file_date=path.name[:8] if len(path.name) >= 8 else "",
            is_compressed=path.name.endswith(".gz"),
            header=header,
            rows=data_rows,
            row_count=len(data_rows),
            component_h=h_idx >= 0,
            component_d=d_idx >= 0,
            component_z=z_idx >= 0,
            h_index=h_idx,
            d_index=d_idx,
            z_index=z_idx,
            timestamp_index=ts_idx,
            sampling_rate_hz=sampling_rate,
        )

    def read_from_dir(
        self, station_code: str, station_dir: Path, today_str: str,
    ) -> RawStationData | None:
        path = self._find_file(station_dir, today_str)
        if path is None:
            return None
        return self.read(station_code, path)

    @staticmethod
    def _find_file(station_dir: Path, today_str: str) -> Path | None:
        if not station_dir.exists():
            return None
        for name in [f"{today_str}.csv", f"{today_str}.csv.gz"]:
            p = station_dir / name
            if p.exists():
                return p
        for pat in ["*.csv", "*.csv.gz"]:
            files = sorted(station_dir.glob(pat))
            if files:
                return files[-1]
        return None

    @staticmethod
    def _detect_sampling_rate(header_tokens: list[str]) -> float:
        for tok in header_tokens:
            tok = tok.replace(" ", "").lower()
            if "hz" in tok:
                try:
                    return float(tok.replace("hz", "").strip())
                except ValueError:
                    pass
        return 1.0
