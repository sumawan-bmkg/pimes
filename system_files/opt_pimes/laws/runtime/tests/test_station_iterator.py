from pathlib import Path
import sys

ROOT = Path("/opt/pimes/laws/runtime")
sys.path.insert(0, str(ROOT))

from station_iterator import load_station_list

print("=" * 70)
print("STATION ITERATOR TEST")
print("=" * 70)

stations = load_station_list()

print()

print("Total :", len(stations))

print()

for s in stations:
    print(s)

