"""
V9.5 Opsi A Config — Capacity Boost Retrain on 2026 Data
=========================================================
- Data: 2026 scalograms (2,904 files, H5 labels), exclude 5 blind stations
- pos_weight=10 kompensasi 98.35% positive rate
- Unfreeze lebih cepat: backbone 10, GRU 15, GNN 20
"""
import os
from training.config_v95 import TrainingConfig as _BaseConfig


class TrainingConfig(_BaseConfig):
    def __init__(self):
        super().__init__()
        # -- Paths --
        self.data_root = "D:/multi/scalogramv3/2026/scalogram"
        self.labels_path = ""   # use H5 labels
        self.use_h5_labels = True

        # -- Exclude 5 blind stations (fair blindtest) --
        self.exclude_stations = ('ALR', 'SCN', 'GTO', 'SRG', 'YOG')

        # -- Training hyperparams --
        self.batch_size = 4          # CPU RAM safe
        self.num_workers = 0         # Windows spawn + importlib config = pickle error; use main-process loading
        self.max_epochs = 30
        self.learning_rate = 1e-3
        self.backbone_lr = 1e-5

        # -- Loss weights --
        self.w_detection = 1.0
        self.w_magnitude = 0.5
        self.w_azimuth = 1.0
        self.w_gate = 0.3
        self.w_unsupervised = 0.1

        # -- Focal loss (compensate 98.35% positive rate) --
        self.focal_gamma = 2.0
        self.pos_weight = 1.0

        # -- Freeze schedule (fast: new data needs adaptation) --
        self.unfreeze_backbone_epoch = 10
        self.unfreeze_gru_epoch = 15
        self.unfreeze_gnn_epoch = 20

        # -- Imbalance strategy --
        self.use_balanced_sampler = True
        self.target_minority_ratio = 0.33   # >=33% negative per batch
        self.imbalance_loss_type = 'focal_ce'  # focal_ce: trains both outputs, matches softmax eval
        self.cb_beta = 0.9999               # unused when not class_balanced_focal

        # -- Checkpoint / log --
        self.save_dir = "D:/opt/pimes/laws/checkpoints/optA"
        self.log_dir = "D:/opt/pimes/laws/logs/training_optA"
        os.makedirs(self.save_dir, exist_ok=True)
        os.makedirs(self.log_dir, exist_ok=True)
