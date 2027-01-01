from pathlib import Path
import sys
from pprint import pprint

ROOT = Path("/opt/pimes/laws/runtime")
sys.path.insert(0, str(ROOT))

from repository import RuntimeRepository

print("=" * 70)
print("REPOSITORY TEST")
print("=" * 70)

repo = RuntimeRepository()

print("\nLatest Batch")
pprint(repo.get_latest_batch())

print("\nStatistics")
pprint(repo.get_statistics())

print("\nLatest Results")
results = repo.get_latest_results()

print(type(results))
print(f"Rows : {len(results)}")

if results:
    pprint(results[0])

print("\nStation ALR")
pprint(repo.get_station_prediction("ALR"))

print("\nRepository PASSED")

