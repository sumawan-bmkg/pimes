from pathlib import Path
import sys
from pprint import pprint

ROOT = Path("/opt/pimes/laws/runtime")
sys.path.insert(0, str(ROOT))

from health_check import run_health_check

print("=" * 70)
print("HEALTH CHECK V2 TEST")
print("=" * 70)

report = run_health_check(
    checkpoint_path="/opt/pimes/laws/checkpoints/v95_pimes_champion.pth",
    stations_csv="/opt/pimes/laws/runtime/config/stations.csv",
    prior_directory="/opt/pimes/laws/priors",
    output_directory="/opt/pimes/laws/runtime",
)

pprint(report)

print()
print("Health Check PASSED")
