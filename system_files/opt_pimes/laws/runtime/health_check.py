from pathlib import Path
import platform
import os

import torch


RUNTIME_VERSION = "1.0.0"


def run_health_check(
    checkpoint_path,
    stations_csv,
    prior_directory,
    output_directory,
):
    """
    Runtime Health Check V2

    Returns
    -------
    dict
    """

    report = {}

    # ----------------------------------------------------------
    # Runtime Version
    # ----------------------------------------------------------
    report["runtime_version"] = RUNTIME_VERSION

    # ----------------------------------------------------------
    # Python
    # ----------------------------------------------------------
    report["python_version"] = platform.python_version()

    # ----------------------------------------------------------
    # PyTorch
    # ----------------------------------------------------------
    report["torch_version"] = torch.__version__

    # ----------------------------------------------------------
    # Device
    # ----------------------------------------------------------
    report["device"] = (
        "cuda"
        if torch.cuda.is_available()
        else "cpu"
    )

    # ----------------------------------------------------------
    # Checkpoint
    # ----------------------------------------------------------
    checkpoint = Path(checkpoint_path)

    report["checkpoint_exists"] = checkpoint.exists()

    if checkpoint.exists():

        try:
            torch.load(
                checkpoint,
                map_location="cpu",
            )

            report["checkpoint_load"] = True

        except Exception:

            report["checkpoint_load"] = False

    else:

        report["checkpoint_load"] = False

    # ----------------------------------------------------------
    # Stations CSV
    # ----------------------------------------------------------
    stations = Path(stations_csv)

    report["stations_csv_exists"] = stations.exists()

    # ----------------------------------------------------------
    # Prior Directory
    # ----------------------------------------------------------
    prior_dir = Path(prior_directory)

    report["prior_directory_exists"] = prior_dir.exists()

    if prior_dir.exists():

        report["prior_file_count"] = len(
            list(prior_dir.glob("*"))
        )

    else:

        report["prior_file_count"] = 0

    # ----------------------------------------------------------
    # Output Directory
    # ----------------------------------------------------------
    outdir = Path(output_directory)

    report["output_directory_exists"] = outdir.exists()

    if outdir.exists():

        report["output_directory_writable"] = os.access(
            outdir,
            os.W_OK,
        )

    else:

        report["output_directory_writable"] = False

    return report


if __name__ == "__main__":

    from pprint import pprint

    report = run_health_check(
        checkpoint_path="/opt/pimes/laws/checkpoints/v95_pimes_champion.pth",
        stations_csv="/opt/pimes/laws/runtime/config/stations.csv",
        prior_directory="/opt/pimes/laws/priors",
        output_directory="/opt/pimes/laws/runtime",
    )

    pprint(report)
