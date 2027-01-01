from pathlib import Path
import sys
from datetime import datetime

ROOT = Path("/opt/pimes/laws/runtime")
sys.path.insert(0, str(ROOT))

from archive_writer import archive_results

print("=" * 70)
print("ARCHIVE WRITER TEST")
print("=" * 70)

payload = {
    "runtime": {
        "model": "V9.5",
        "date": datetime.now().isoformat(),
        "total": 1,
        "success": 1,
        "missing": 0,
        "failed": 0,
    },
    "results": [],
}

path = archive_results(
    payload=payload,
    archive_directory="/opt/pimes/laws/runtime/runtime_archive",
)

print(path)
print()
print("Archive writer PASSED")

