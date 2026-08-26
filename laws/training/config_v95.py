"""
V9.5 Training Configuration — Detection Head Recovery
======================================================
Critical note: Only 2/230 H5 files have labels. label_catalog.py MUST run first.
"""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class TrainingConfig:
    # ── Paths ─────────────────────────────────────────────────────
    data_root: str = "d:/opt/pimes/laws/h5"
    priors_root: str = "d:/opt/pimes/laws/priors"
    labels_path: str = "d:/opt/pimes/laws/training/labels_catalog.csv"
    # fallback: use H5 labels where available
    use_h5_labels: bool = True

    # ── Train/val/test split ──────────────────────────────────────
    val_ratio: float = 0.15
    test_ratio: float = 0.15
    random_seed: int = 42
    # Split by time: train files before this date, val after
    # Only used if catalog has timestamps
    val_date_cutoff: str = "2026-06-01"
    test_date_cutoff: str = "2026-07-01"

    # ── Model ─────────────────────────────────────────────────────
    backbone_ckpt: str = "d:/opt/pimes/laws/checkpoints/v8_supcon_best.pth"
    head_ckpt: str = "d:/opt/pimes/laws/checkpoints/v95_pimes_champion.pth"
    num_stations: int = 23
    prior_dim: int = 360
    img_feat_dim: int = 512

    # ── Training hyperparams ──────────────────────────────────────
    batch_size: int = 8       # GPU memory constraint (3×128×1440 float16)
    max_epochs: int = 100
    learning_rate: float = 1e-3       # detection head LR
    backbone_lr: float = 1e-5         # backbone LR (frozen then gradual unfreeze)
    weight_decay: float = 1e-4

    # ── Loss weights ──────────────────────────────────────────────
    w_detection: float = 1.0
    w_magnitude: float = 0.5
    w_azimuth: float = 1.0
    w_gate: float = 0.3
    w_unsupervised: float = 0.1     # contrastive consistency for unlabeled data

    # ── Detection focal loss ──────────────────────────────────────
    focal_gamma: float = 2.0
    pos_weight: float = 5.0    # upweight positive class

    # ── Scheduler ─────────────────────────────────────────────────
    warmup_epochs: int = 5
    cosine_t_max: int = 100
    min_lr: float = 1e-6

    # ── Gradient ──────────────────────────────────────────────────
    grad_clip_norm: float = 1.0
    use_amp: bool = True

    # ── Checkpoint ────────────────────────────────────────────────
    save_dir: str = "d:/opt/pimes/laws/checkpoints/retrained"
    save_top_k: int = 3
    monitor_metric: str = "val_loss"
    monitor_mode: str = "min"

    # ── Freeze schedule (epoch when backbone section unfrozen) ────
    unfreeze_backbone_epoch: int = 20   # EfficientNet (features)
    unfreeze_gru_epoch: int = 30
    unfreeze_gnn_epoch: int = 40

    # ── Data ──────────────────────────────────────────────────────
    cache_tensors: bool = True          # RAM cache for small datasets
    max_cache_gb: float = 4.0
    num_workers: int = 2                # H5 loading is I/O bound

    # ── Augmentation ──────────────────────────────────────────────
    augment: bool = True
    time_shift_max: int = 50            # ±50 time steps
    amp_scale_range: tuple = (0.8, 1.2)
    noise_std: float = 0.01

    # ── Unsupervised (for unlabeled 228 files) ────────────────────
    unsupervised_batch_ratio: float = 0.5   # 50% of batch from unlabeled
    consistency_weight: float = 0.1

    # ── Logging ───────────────────────────────────────────────────
    log_dir: str = "d:/opt/pimes/laws/logs/training_v95"
    log_every_n_steps: int = 10
    eval_every_n_epochs: int = 1

    def __post_init__(self):
        import os
        os.makedirs(self.save_dir, exist_ok=True)
        os.makedirs(self.log_dir, exist_ok=True)
