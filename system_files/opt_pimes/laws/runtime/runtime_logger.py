from pathlib import Path
from datetime import datetime
import logging
from pathlib import Path

import service_config as cfg


LOG_DIR = Path(cfg.OUTPUT_DIRECTORY) / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)

LOG_FILE = LOG_DIR / "runtime.log"


LOGGER = logging.getLogger("pimes")

LOGGER.setLevel(logging.INFO)

LOGGER.handlers.clear()

formatter = logging.Formatter(
    "%(asctime)s | %(levelname)-8s | %(message)s"
)


file_handler = logging.FileHandler(
    LOG_FILE,
    encoding="utf-8",
)

file_handler.setFormatter(formatter)

console_handler = logging.StreamHandler()

console_handler.setFormatter(formatter)

LOGGER.addHandler(file_handler)
LOGGER.addHandler(console_handler)


def get_logger():

    return LOGGER


class RuntimeLogger:
    """
    Runtime logger for production inference.
    Creates one log file per day.
    """

    def __init__(self, log_dir="logs"):

        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)

        logfile = self.log_dir / (
            f"runtime_{datetime.now():%Y%m%d}.log"
        )

        self.logger = logging.getLogger("pimes_runtime")

        if not self.logger.handlers:

            self.logger.setLevel(logging.INFO)

            handler = logging.FileHandler(logfile)

            formatter = logging.Formatter(
                "%(asctime)s | %(levelname)s | %(message)s"
            )

            handler.setFormatter(formatter)

            self.logger.addHandler(handler)

    def log_success(
        self,
        station,
        checkpoint,
        elapsed_ms,
    ):

        self.logger.info(
            f"station={station} "
            f"status=ok "
            f"checkpoint={checkpoint} "
            f"elapsed_ms={elapsed_ms:.2f}"
        )

    def log_missing(
        self,
        station,
        checkpoint,
    ):

        self.logger.warning(
            f"station={station} "
            f"status=missing_data "
            f"checkpoint={checkpoint}"
        )

    def log_error(
        self,
        station,
        checkpoint,
        error,
    ):

        self.logger.error(
            f"station={station} "
            f"status=inference_error "
            f"checkpoint={checkpoint} "
            f"error={error}"
        )
