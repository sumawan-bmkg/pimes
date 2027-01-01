from pathlib import Path
import sys

ROOT = Path("/opt/pimes/laws/runtime")
sys.path.insert(0, str(ROOT))

from db_writer import DBWriter

print("=" * 70)
print("DB WRITER TEST")
print("=" * 70)

writer = DBWriter()

payload = {
    "runtime": {
        "model": "V9.5",
        "date": "2026-07-08T13:30:00",
        "total": 1,
        "success": 1,
        "missing": 0,
        "failed": 0,
    },
    "results": [
        {
            "station": "ALR",
            "status": "ok",
            "prediction": {
                "detection_prob": 0.91,
                "detection_class": 1,
                "azimuth_deg": 45.0,
                "azimuth_sin": 0.707,
                "azimuth_cos": 0.707,
                "gate_value": 0.95,
            },
        }
    ],
}

batch_id = writer.write_payload(payload)

print(f"Inserted batch_id = {batch_id}")
print()
print("DB Writer PASSED")

