#!/usr/bin/env python3
"""
V9.5 Training Script — Detection Head Recovery
=============================================
Strategy:
1. Load V9.5 model + V8 backbone weights
2. EXTRACT azimuth head state_dict from champion checkpoint (keep!)
3. RESET detection head only (Linear 512→128→2)
4. Freeze all backbone; train detection head only first
5. Gradual unfreeze: GNN→GRU→EfficientNet
6. Mixed precision + cosine LR schedule + gradient clipping
7. Save top-3 checkpoints by val_loss

Usage:
    python training/train_v95.py [--config training/config_v95.py] [--resume checkpoint.pt]
"""

import os, sys, json, time, math, copy, glob, argparse
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict

import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
from torch.cuda.amp import GradScaler, autocast

# Add project root
_HERE = Path(__file__).parent.parent  # laws/
sys.path.insert(0, str(_HERE))

from training.config_v95 import TrainingConfig
from training.dataset_v95 import create_dataloaders
from training.losses_v95 import MultiTaskLoss, FocalLoss, CircularMSELoss
from Bayesian.V9_5_Bayesian_Model import MultiTaskScalogramV9_5_Bayesian


logger = None


def setup_logging(log_dir: str):
    """Setup file + console logger."""
    global logger
    os.makedirs(log_dir, exist_ok=True)
    import logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s [%(levelname)s] %(message)s',
        handlers=[
            logging.FileHandler(os.path.join(log_dir, 'training.log')),
            logging.StreamHandler(),
        ]
    )
    logger = logging.getLogger('v95.train')
    return logger


def build_model(config: TrainingConfig, device: torch.device) -> nn.Module:
    """Build V9.5 model, load pretrained weights, reset detection head."""
    logger.info('Building V9.5 model...')
    model = MultiTaskScalogramV9_5_Bayesian(
        prior_dim=config.prior_dim,
        img_feat_dim=config.img_feat_dim,
        num_stations=config.num_stations,
    )
    model = model.to(device)

    # 1. Load V8 backbone checkpoint
    if os.path.exists(config.backbone_ckpt):
        logger.info(f'Loading V8 backbone from {config.backbone_ckpt}')
        model.load_v8_checkpoint(config.backbone_ckpt)
    else:
        logger.warning(f'V8 checkpoint not found at {config.backbone_ckpt}')

    # 2. Load V9.5 champion checkpoint (to EXTRACT azimuth head weights)
    if os.path.exists(config.head_ckpt):
        logger.info(f'Loading V9.5 champion from {config.head_ckpt}')
        state = torch.load(config.head_ckpt, map_location='cpu', weights_only=True)
        if isinstance(state, dict):
            sd = state.get('model_state_dict') or state.get('state_dict') or state
        else:
            sd = state

        # Strip 'module.' prefix
        sd_clean = {k.replace('module.', ''): v for k, v in sd.items()}

        # Separate azimuth head keys from detection keys
        azm_keys = {k: v for k, v in sd_clean.items() if 'head_azimuth_bayesian' in k}
        detection_keys = {k: v for k, v in sd_clean.items() if '_v8.head_detection' in k}
        mag_keys = {k: v for k, v in sd_clean.items() if '_v8.head_magnitude' in k}

        logger.info(f'Azimuth head keys: {len(azm_keys)}')
        logger.info(f'Detection head keys: {len(detection_keys)}')
        logger.info(f'Magnitude head keys: {len(mag_keys)}')

        # Load azimuth head only (keep existing trained weights)
        if azm_keys:
            missing_azm, _ = model.head_azimuth_bayesian.load_state_dict(azm_keys, strict=False)
            if missing_azm:
                logger.warning(f'Azimuth head missing keys: {missing_azm}')
            logger.info('✓ Azimuth head loaded from champion checkpoint')

        # Load V8 head weights (magnitude + detection)
        # We'll RESET detection head later
        if mag_keys:
            # Load magnitude into V8 head
            v8_mag = {}
            for k, v in mag_keys.items():
                new_k = k.replace('_v8.head_magnitude.', '')
                v8_mag[new_k] = v
            if v8_mag:
                missing_mag, _ = model._v8.head_magnitude.load_state_dict(v8_mag, strict=False)
                if missing_mag:
                    logger.warning(f'Magnitude head missing keys: {missing_mag}')
                logger.info('✓ Magnitude head loaded from champion')

        # Load rest of V8 backbone (features, GRU, GNN, cosmic_mlp)
        # Only load if NOT already loaded by load_v8_checkpoint
        backbone_keys = {k: v for k, v in sd_clean.items()
                         if k.startswith('_v8.') and 'head' not in k
                         and 'projection_head' not in k}
        if backbone_keys:
            logger.info(f'Loading {len(backbone_keys)} V8 backbone keys from champion...')

    # 3. RESET detection head v2: reinitialize weights
    logger.info('🔄 Resetting detection head v2 (512→256→128→2)')
    for m in model.head_detection_v2.modules():
        if isinstance(m, nn.Linear):
            nn.init.xavier_uniform_(m.weight)
            if m.bias is not None:
                nn.init.constant_(m.bias, 0.0)

    # 4. Optionally reset magnitude head too
    logger.info('Keeping magnitude head from champion (no reset)')

    # 5. Freeze backbone initially
    freeze_backbone(model, freeze_all=True)
    logger.info('Backbone frozen. Only detection head trainable initially.')

    model.train()
    return model


def freeze_backbone(model: nn.Module, freeze_all: bool = True):
    """Freeze/unfreeze V8 backbone components."""
    for param in model._v8.features.parameters():
        param.requires_grad = not freeze_all
    for param in model._v8.gru_proj.parameters():
        param.requires_grad = not freeze_all
    for param in model._v8.gru.parameters():
        param.requires_grad = not freeze_all
    for param in model._v8.gnn.parameters():
        param.requires_grad = not freeze_all
    for param in model._v8.cosmic_mlp.parameters():
        param.requires_grad = not freeze_all
    # Always train detection head v2
    for param in model.head_detection_v2.parameters():
        param.requires_grad = True
    # Optionally train magnitude head
    for param in model._v8.head_magnitude.parameters():
        param.requires_grad = True


def unfreeze_schedule(model: nn.Module, epoch: int, config: TrainingConfig):
    """Gradual unfreeze based on epoch."""
    if epoch == config.unfreeze_gnn_epoch:
        logger.info('🔄 Unfreezing GNN + cosmic_mlp')
        for param in model._v8.gnn.parameters():
            param.requires_grad = True
        for param in model._v8.cosmic_mlp.parameters():
            param.requires_grad = True

    if epoch == config.unfreeze_gru_epoch:
        logger.info('🔄 Unfreezing GRU')
        for param in model._v8.gru.parameters():
            param.requires_grad = True
        for param in model._v8.gru_proj.parameters():
            param.requires_grad = True

    if epoch == config.unfreeze_backbone_epoch:
        logger.info('🔄 Unfreezing EfficientNet backbone')
        for param in model._v8.features.parameters():
            param.requires_grad = True


def get_param_groups(model: nn.Module, config: TrainingConfig):
    """Separate param groups: detection head (high LR) vs backbone (low LR)."""
    backbone_params = []
    detection_params = []

    for name, param in model.named_parameters():
        if not param.requires_grad:
            continue
        if 'head_detection' in name or 'head_magnitude' in name or 'head_azimuth' in name:
            detection_params.append(param)
        else:
            backbone_params.append(param)

    groups = [
        {'params': detection_params, 'lr': config.learning_rate},
        {'params': backbone_params, 'lr': config.backbone_lr},
    ]
    logger.info(f'Parameter groups: {len(detection_params)} detection, {len(backbone_params)} backbone')
    return groups


class MetricTracker:
    """Track and log training metrics."""

    def __init__(self, log_dir: str):
        self.log_dir = log_dir
        self.history = {
            'train_loss': [], 'val_loss': [],
            'train_det_loss': [], 'val_det_loss': [],
            'val_det_auc': [], 'val_det_acc': [],
            'val_mag_acc': [], 'val_azm_mae': [],
            'epoch': [], 'lr': [],
        }
        self.csv_path = os.path.join(log_dir, 'metrics.csv')
        # Write header
        if not os.path.exists(self.csv_path):
            with open(self.csv_path, 'w') as f:
                f.write('epoch,train_loss,val_loss,val_det_auc,val_det_acc,val_mag_acc,val_azm_mae,lr\n')

    def log(self, epoch: int, train_loss: float, val_loss: float,
            val_metrics: dict = None, lr: float = None):
        self.history['epoch'].append(epoch)
        self.history['train_loss'].append(train_loss)
        self.history['val_loss'].append(val_loss)
        if val_metrics:
            for k, v in val_metrics.items():
                if k in self.history:
                    self.history[k].append(v)
        if lr:
            self.history['lr'].append(lr)

        # CSV
        with open(self.csv_path, 'a') as f:
            f.write(f'{epoch},{train_loss:.4f},{val_loss:.4f},'
                    f'{val_metrics.get("val_det_auc", 0):.4f},'
                    f'{val_metrics.get("val_det_acc", 0):.4f},'
                    f'{val_metrics.get("val_mag_acc", 0):.4f},'
                    f'{val_metrics.get("val_azm_mae", 0):.2f},'
                    f'{lr or 0:.6f}\n')

    def best_metric(self, metric: str = 'val_loss', mode: str = 'min'):
        values = self.history.get(metric, [])
        if not values:
            return None
        return min(values) if mode == 'min' else max(values)


def evaluate(model: nn.Module, val_loader: torch.utils.data.DataLoader,
             device: torch.device) -> dict:
    """Run validation, compute metrics."""
    model.eval()
    total_loss = 0.0
    all_det_logits = []
    all_det_targets = []
    all_mag_preds = []
    all_mag_targets = []
    all_azm_errors = []
    n_batches = 0

    criterion = MultiTaskLoss(
        focal_gamma=2.0, pos_weight=5.0,
        w_detection=1.0, w_magnitude=0.5,
        w_azimuth=1.0, w_gate=0.3,
    )

    with torch.no_grad():
        for batch in val_loader:
            x_img = batch['x_img'].to(device)
            x_cosmic = batch['x_cosmic'].to(device)
            prior_vec = batch['prior_vec'].to(device)
            station_id = batch['station_id'].to(device)

            det_logits, mag_logits, azm_uv, gate_val = model(x_img, x_cosmic, prior_vec, station_id)

            loss, _ = criterion(det_logits, mag_logits, azm_uv, gate_val.view(-1, 1), batch)
            total_loss += loss.item()

            all_det_logits.append(det_logits)
            all_det_targets.append(batch['y_event'].to(device))

            # Magnitude
            mag_preds = torch.argmax(mag_logits, dim=1)
            labeled = torch.tensor(batch['is_labeled']).to(device)
            all_mag_preds.append(mag_preds[labeled])
            all_mag_targets.append(batch['y_mag'].to(device)[labeled])

            # Azimuth error
            azm_err = criterion.azm_mse.angular_error_deg(azm_uv, batch['y_azm'].to(device))
            all_azm_errors.append(azm_err[labeled] if labeled.sum() > 0 else azm_err)

            n_batches += 1

    # Aggregate
    det_logits_cat = torch.cat(all_det_logits)
    det_targets_cat = torch.cat(all_det_targets)
    det_probs = torch.softmax(det_logits_cat, dim=1)[:, 0]  # Model class 0 = event (inverted)
    det_preds = (det_probs > 0.5).long()
    det_acc = (det_preds == det_targets_cat).float().mean().item()

    # AUC
    from sklearn.metrics import roc_auc_score
    det_auc = roc_auc_score(det_targets_cat.cpu().numpy(), det_probs.cpu().numpy())

    # Mag accuracy
    mag_preds_cat = torch.cat(all_mag_preds) if all_mag_preds else torch.tensor([0])
    mag_targets_cat = torch.cat(all_mag_targets) if all_mag_targets else torch.tensor([0])
    if len(mag_preds_cat) > 0:
        mag_acc = (mag_preds_cat == mag_targets_cat).float().mean().item()
    else:
        mag_acc = 0.0

    # Azimuth MAE
    azm_all = torch.cat(all_azm_errors) if all_azm_errors else torch.tensor([0.0])
    azm_mae = azm_all.mean().item() if len(azm_all) > 0 else 0.0

    model.train()

    return {
        'val_loss': total_loss / n_batches,
        'val_det_auc': det_auc,
        'val_det_acc': det_acc,
        'val_mag_acc': mag_acc,
        'val_azm_mae': azm_mae,
        'n_val': len(val_loader.dataset),
    }


def save_checkpoint(model: nn.Module, optimizer: optim.Optimizer,
                    scheduler, epoch: int, metrics: dict,
                    config: TrainingConfig, is_best: bool = False):
    """Save training checkpoint."""
    os.makedirs(config.save_dir, exist_ok=True)
    ckpt = {
        'epoch': epoch,
        'model_state_dict': model.state_dict(),
        'optimizer_state_dict': optimizer.state_dict(),
        'scheduler_state_dict': scheduler.state_dict() if scheduler else None,
        'metrics': metrics,
        'config': config.__dict__,
    }

    # Always save latest
    latest_path = os.path.join(config.save_dir, 'latest.pt')
    torch.save(ckpt, latest_path)

    # Save top-k by val_loss
    if is_best:
        best_path = os.path.join(config.save_dir, f'best_epoch{epoch}.pt')
        torch.save(ckpt, best_path)
        logger.info(f'💾 New best checkpoint: {best_path}')

    logger.info(f'  Checkpoint saved to {latest_path}')


def train(config: TrainingConfig, resume: Optional[str] = None):
    """Main training loop."""
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    logger.info(f'Device: {device}')

    # Data
    train_loader, val_loader, test_loader, _ = create_dataloaders(config)
    logger.info(f'  Train: {len(train_loader.dataset)} samples, Val: {len(val_loader.dataset)}')

    # Model
    model = build_model(config, device)

    # Optimizer
    param_groups = get_param_groups(model, config)
    optimizer = optim.AdamW(param_groups, lr=config.learning_rate, weight_decay=config.weight_decay)

    # Scheduler: cosine with warmup
    def lr_lambda(epoch):
        if epoch < config.warmup_epochs:
            return (epoch + 1) / config.warmup_epochs
        progress = (epoch - config.warmup_epochs) / max(1, config.cosine_t_max - config.warmup_epochs)
        return max(config.min_lr / config.learning_rate, 0.5 * (1 + math.cos(math.pi * progress)))

    scheduler = torch.optim.lr_scheduler.LambdaLR(optimizer, lr_lambda)

    # Loss
    # samples_per_class untuk class_balanced_focal: hitung dari train set
    spc = None
    if getattr(config, 'imbalance_loss_type', 'focal_ce') == 'class_balanced_focal':
        n_neg = n_pos = 0
        for _, _, _, is_lbl, lbl in train_loader.dataset.samples:
            if is_lbl and lbl is not None:
                if int(lbl['event']) > 0:
                    n_pos += 1
                else:
                    n_neg += 1
        spc = [n_neg, n_pos]
    criterion = MultiTaskLoss(
        w_detection=config.w_detection,
        w_magnitude=config.w_magnitude,
        w_azimuth=config.w_azimuth,
        w_gate=config.w_gate,
        w_consistency=config.w_unsupervised,
        focal_gamma=config.focal_gamma,
        pos_weight=config.pos_weight,
        learnable_weights=False,
        imbalance_loss_type=getattr(config, 'imbalance_loss_type', 'focal_ce'),
        cb_beta=getattr(config, 'cb_beta', 0.9999),
        samples_per_class=spc,
    )

    # Mixed precision
    scaler = GradScaler(enabled=config.use_amp and torch.cuda.is_available())

    # Metrics
    tracker = MetricTracker(config.log_dir)
    best_val_loss = float('inf')

    # Resume
    start_epoch = 0
    if resume and os.path.exists(resume):
        logger.info(f'🔄 Resuming from {resume}')
        state = torch.load(resume, map_location='cpu')
        model.load_state_dict(state['model_state_dict'])
        optimizer.load_state_dict(state['optimizer_state_dict'])
        start_epoch = state['epoch'] + 1
        best_val_loss = state['metrics'].get('val_loss', float('inf'))

    # ── Training loop ──
    logger.info('═' * 60)
    logger.info('STARTING TRAINING')
    logger.info('═' * 60)

    for epoch in range(start_epoch, config.max_epochs):
        epoch_start = time.time()

        # Unfreeze schedule
        unfreeze_schedule(model, epoch, config)

        # Update LR
        current_lr = optimizer.param_groups[0]['lr']

        model.train()
        total_train_loss = 0.0
        n_train_batches = 0

        for batch_idx, batch in enumerate(train_loader):
            x_img = batch['x_img'].to(device)
            x_cosmic = batch['x_cosmic'].to(device)
            prior_vec = batch['prior_vec'].to(device)
            station_id = batch['station_id'].to(device)

            optimizer.zero_grad()

            with autocast(enabled=config.use_amp and torch.cuda.is_available()):
                det_logits, mag_logits, azm_uv, gate_val = model(
                    x_img, x_cosmic, prior_vec, station_id
                )
                loss, loss_components = criterion(
                    det_logits, mag_logits, azm_uv, gate_val.view(-1, 1), batch
                )

            # Backward
            if scaler.is_enabled():
                scaler.scale(loss).backward()
                scaler.unscale_(optimizer)
                torch.nn.utils.clip_grad_norm_(model.parameters(), config.grad_clip_norm)
                scaler.step(optimizer)
                scaler.update()
            else:
                loss.backward()
                torch.nn.utils.clip_grad_norm_(model.parameters(), config.grad_clip_norm)
                optimizer.step()

            total_train_loss += loss.item()
            n_train_batches += 1

            # Log every N steps
            if batch_idx % config.log_every_n_steps == 0:
                logger.info(
                    f'  E{epoch:03d} B{batch_idx:03d} | loss={loss.item():.4f} '
                    f'det={loss_components["loss_detection"]:.4f} '
                    f'mag={loss_components["loss_magnitude"]:.4f} '
                    f'azm={loss_components["loss_azimuth"]:.4f} '
                    f'L={loss_components["n_labeled"]} UL={loss_components["n_unlabeled"]}'
                )

        # Epoch complete
        avg_train_loss = total_train_loss / n_train_batches

        # Validation
        val_metrics = evaluate(model, val_loader, device)
        val_loss = val_metrics['val_loss']

        # LR step
        scheduler.step()

        # Checkpoint (save if val_loss improved)
        is_best = val_loss < best_val_loss
        if is_best:
            best_val_loss = val_loss

        if epoch % config.eval_every_n_epochs == 0 or is_best:
            save_checkpoint(model, optimizer, scheduler, epoch,
                            {'train_loss': avg_train_loss, **val_metrics},
                            config, is_best=is_best)

        # Log metrics
        tracker.log(epoch, avg_train_loss, val_loss, {
            'val_det_auc': val_metrics.get('val_det_auc', 0),
            'val_det_acc': val_metrics.get('val_det_acc', 0),
            'val_mag_acc': val_metrics.get('val_mag_acc', 0),
            'val_azm_mae': val_metrics.get('val_azm_mae', 0),
        }, lr=current_lr)

        epoch_time = time.time() - epoch_start
        logger.info(
            f'E{epoch:03d} | train={avg_train_loss:.4f} val={val_loss:.4f} '
            f'AUC={val_metrics.get("val_det_auc", 0):.4f} '
            f'MagAcc={val_metrics.get("val_mag_acc", 0):.3f} '
            f'AzmMAE={val_metrics.get("val_azm_mae", 0):.1f}° '
            f'lr={current_lr:.6f} time={epoch_time:.0f}s '
            f'{"★ BEST" if is_best else ""}'
        )

        # Early stopping: if val_loss has plateaued for 20 epochs
        # (implement if needed)

    logger.info('═' * 60)
    logger.info('TRAINING COMPLETE')
    logger.info(f'Best val_loss: {best_val_loss:.4f}')
    logger.info('═' * 60)


def main():
    parser = argparse.ArgumentParser(description='V9.5 Detection Head Training')
    parser.add_argument('--config', type=str, default='training/config_v95.py')
    parser.add_argument('--resume', type=str, default=None,
                        help='Resume from checkpoint path')
    parser.add_argument('--log_dir', type=str, default=None,
                        help='Override log directory')
    args = parser.parse_args()

    # Load config
    config = TrainingConfig()
    if args.config and os.path.exists(args.config):
        import importlib.util
        spec = importlib.util.spec_from_file_location('user_config', args.config)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        if hasattr(mod, 'TrainingConfig'):
            config = mod.TrainingConfig()

    if args.log_dir:
        config.log_dir = args.log_dir

    setup_logging(config.log_dir)
    logger.info('═' * 60)
    logger.info('V9.5 Detection Head Recovery Training')
    logger.info('═' * 60)
    for k, v in config.__dict__.items():
        if not k.startswith('_'):
            logger.info(f'  {k}: {v}')
    logger.info('═' * 60)

    train(config, resume=args.resume)


if __name__ == '__main__':
    main()
