from pprint import pprint

import service_config as cfg

from bmkg_sync import BMKGSync


print("=" * 70)
print("BMKG SYNC TEST")
print("=" * 70)

stations = []

with open(cfg.STATIONS_CSV) as f:

    next(f)

    for line in f:

        stations.append(

            line.split(",")[0].strip()

        )

sync = BMKGSync(cfg.DATA_ROOT)

result = sync.scan(stations)

pprint(result[:5])

print()

print("Stations :", len(result))

print()

print("BMKG Sync PASSED")
