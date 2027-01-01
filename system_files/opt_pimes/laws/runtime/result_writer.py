import json
from pathlib import Path


def save_results(
    results,
    output_path,
    model_name,
    run_date,
):

    output_path = Path(output_path)

    success = sum(
        r["status"] == "ok"
        for r in results
    )

    missing = sum(
        r["status"] == "missing_data"
        for r in results
    )

    failed = sum(
        r["status"] == "inference_error"
        for r in results
    )

    payload = {
        "runtime": {
            "model": model_name,
            "date": run_date,
            "total": len(results),
            "success": success,
            "missing": missing,
            "failed": failed,
        },
        "results": results,
    }

    with output_path.open(
        "w",
        encoding="utf-8",
    ) as f:

        json.dump(
            payload,
            f,
            indent=2,
        )

    return output_path
