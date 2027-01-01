"""
PIMES Runtime Archive Writer V3
"""

from datetime import datetime
from pathlib import Path
import json

import service_config as cfg


DEFAULT_ARCHIVE_DIR = (
    Path(cfg.OUTPUT_DIRECTORY)
    / "runtime_archive"
)


def _json_default(obj):
    """
    Convert unsupported Python objects into JSON.
    """

    if isinstance(obj, Path):
        return str(obj)

    if isinstance(obj, datetime):
        return obj.isoformat()

    return str(obj)


def archive_results(
    payload,
    archive_directory=None,
):
    """
    Archive runtime payload.
    """

    if archive_directory is None:
        archive_directory = DEFAULT_ARCHIVE_DIR

    archive_directory = Path(archive_directory)

    archive_directory.mkdir(
        parents=True,
        exist_ok=True,
    )

    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S"
    )

    output_file = (
        archive_directory
        / f"runtime_{timestamp}.json"
    )

    with output_file.open(
        "w",
        encoding="utf-8",
    ) as f:

        json.dump(
            payload,
            f,
            indent=2,
            default=_json_default,
            ensure_ascii=False,
        )

    return output_file


if __name__ == "__main__":

    example = {
        "runtime": {
            "model": "V9.5",
            "date": datetime.now(),
        },
        "path": Path("/tmp/example"),
        "results": [],
    }

    print(
        archive_results(example)
    )

