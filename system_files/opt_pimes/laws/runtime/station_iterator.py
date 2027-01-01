from pathlib import Path
import csv


CONFIG_DIR = Path(__file__).resolve().parent / "config"
STATION_FILE = CONFIG_DIR / "stations.csv"


def load_station_list():
    """
    Load station list from CSV.

    Returns
    -------
    list[str]
    """

    stations = []

    with open(STATION_FILE, newline="") as f:

        reader = csv.DictReader(f)

        for row in reader:

            station = row["station"].strip()

            if station:
                stations.append(station)

    return stations

