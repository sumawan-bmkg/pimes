"""Smoke test config: 1 epoch, data 2026 (19 non-blind stations), code path sama."""
import os
from training.config_v95_optA import TrainingConfig as _OptA


class TrainingConfig(_OptA):
    def __init__(self):
        super().__init__()
        self.max_epochs = 1
        self.num_workers = 0   # avoid Windows pickle error with importlib config
        self.log_dir = "D:/opt/pimes/laws/logs/smoke_optA"
        self.save_dir = "D:/opt/pimes/laws/checkpoints/smoke_optA"
        os.makedirs(self.log_dir, exist_ok=True)
        os.makedirs(self.save_dir, exist_ok=True)
