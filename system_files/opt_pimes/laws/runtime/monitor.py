from datetime import datetime

from repository import RuntimeRepository
from health_check import run_health_check

import service_config as cfg


class RuntimeMonitor:

    def __init__(self):

        self.repo = RuntimeRepository()

    def summary(self):

        latest = self.repo.get_latest_batch()

        stats = self.repo.get_statistics()

        health = run_health_check(
            checkpoint_path=cfg.CHECKPOINT_PATH,
            stations_csv=cfg.STATIONS_CSV,
            prior_directory=cfg.PRIOR_DIRECTORY,
            output_directory=cfg.OUTPUT_DIRECTORY,
        )

        return {

            "timestamp": datetime.utcnow().isoformat(),

            "health": health,

            "statistics": stats,

            "latest_batch": latest,
        }

