"""
BMKG Runtime Synchronization Engine

Check availability of today's BMKG files before inference.
"""

from pathlib import Path
from datetime import datetime


class BMKGSync:

    def __init__(self, data_root):

        self.data_root = Path(data_root)

    def expected_filename(self, station, date):

        yy = str(date.year)[2:]

        mm = f"{date.month:02d}"

        dd = f"{date.day:02d}"

        return f"S{yy}{mm}{dd}.{station}"

    def check_station(self, station, date):

        folder = self.data_root / station

        filename = self.expected_filename(
            station,
            date,
        )

        raw = folder / filename

        gz = folder / f"{filename}.gz"

        if raw.exists():

            return {

                "station": station,

                "status": "ready",

                "path": raw,

            }

        if gz.exists():

            return {

                "station": station,

                "status": "compressed",

                "path": gz,

            }

        return {

            "station": station,

            "status": "missing",

            "path": None,

        }

    def scan(self, stations, date=None):

        if date is None:

            date = datetime.now()

        results = []

        for station in stations:

            results.append(

                self.check_station(

                    station,

                    date,

                )

            )

        return results
