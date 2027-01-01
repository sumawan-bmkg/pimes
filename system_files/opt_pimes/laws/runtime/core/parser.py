"""
CSVParser — parses BMKG CSV files into rows + header.

Currently the only parser.  Future parsers for NetCDF/miniseed/binary
can be added here without changing BMKGFileReader.
"""
from __future__ import annotations

import csv
import gzip
from pathlib import Path
from typing import Any


class CSVParser:
    """Parse CSV or CSV.GZ files into header + rows."""

    def parse(self, path: Path) -> tuple[tuple[str, ...], tuple[tuple[str, ...], ...]] | None:
        """Parse file and return (header, data_rows).  None on failure."""
        try:
            if path.name.endswith(".gz"):
                f_ctx = gzip.open(path, "rt", encoding="utf-8", errors="replace")
            else:
                f_ctx = open(path, "r", newline="", encoding="utf-8", errors="replace")

            with f_ctx as f:
                reader = csv.reader(f)
                rows_raw = list(reader)

            if len(rows_raw) < 2:
                return None

            header = tuple(rows_raw[0])
            data_rows = tuple(tuple(r) for r in rows_raw[1:])
            return header, data_rows

        except Exception:
            return None
