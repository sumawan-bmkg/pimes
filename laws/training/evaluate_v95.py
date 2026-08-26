#!/usr/bin/env python3
"""
V9.5 Evaluation Script
=======================
Load best checkpoint, run on test split, compute all metrics.
Outputs: training/metrics_v95.json + diagnostic plots.

Usage:
    python training/evaluate_v95.py --checkpoint d:/opt/pimes/laws/checkpoints/retrained/best_epoch*.pt
"""

import os, sys, json, argparse
from pathlib import Path

import numpy as np
import torch
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from sklearn.metrics import (
    roc_auc_score, roc_curve, precision_recall_curve,
    confusion_matrix, classification_report
)

_HERE = Path(__file__).parent.parent
sys.path.insert(0, str(_HERE))

from training.config_v95 import TrainingConfig
from training.dataset_v95 import create_dataloaders
from training.losses_v95 import MultiTaskLoss
from Bayesian.V9_5_Bayesian_Model import MultiTaskScalogramV9_5_Bayesian


STATIONS = [
    'ALR', 'AMB', 'CLP', 'GTO', 'KPY', 'LPS', 'LUT', 'LWA', 'LWK',
    'MLB', 'PLU', 'ROT', 'SBG', 'SCN', 'SKB', 'SMI', 'SRG', 'SRO',
    'TNT', 'TRD', 'TRT', 'YOG',
]


def load_checkpoint(model, ckpt_path, device):
    """Load model weights from checkpoint."""
    state = torch.load(ckpt_path, map_location=device, weights_only=True)
    sd = state.get('model_state_dict') or state.get('state_dict') or state
    sd_clean = {k.replace('module.', ''): v for k, v in sd.items()}
    missing, unexpected = model.load_state_dict(sd_clean, strict=False)
    print(f'Loaded checkpoint: {ckpt_path}')
    print(f'  Missing: {len(missing)}, Unexpected: {len(unexpected)}')
    if missing:
        print(f'  Missing keys: {missing[:5]}')
    return model


def run_eval(model, loader, device):
    """Full evaluation pass. Returns all predictions and targets."""
    model.eval()
    all_det_logits = []
    all_mag_logits = []
    all_azm_pred = []
    all_y_event = []
    all_y_mag = []
    all_y_azm = []
    all_gate = []
    all_filenames = []
    all_is_labeled = []

    with torch.no_grad():
        for batch in loader:
            x_img = batch['x_img'].to(device)
            x_cosmic = batch['x_cosmic'].to(device)
            prior_vec = batch['prior_vec'].to(device)
            station_id = batch['station_id'].to(device)

            det_logits, mag_logits, azm_uv, gate_val = model(x_img, x_cosmic, prior_vec, station_id)

            all_det_logits.append(det_logits.cpu().numpy())
            all_mag_logits.append(mag_logits.cpu().numpy())
            all_azm_pred.append(azm_uv.cpu().numpy())
            all_y_event.append(batch['y_event'].numpy())
            all_y_mag.append(batch['y_mag'].numpy())
            all_y_azm.append(batch['y_azm'].numpy())
            all_filenames.extend(batch['filename'])
            all_is_labeled.extend(batch['is_labeled'])

    return {
        'det_logits': np.concatenate(all_det_logits),
        'mag_logits': np.concatenate(all_mag_logits),
        'azm_pred': np.concatenate(all_azm_pred),
        'y_event': np.concatenate(all_y_event),
        'y_mag': np.concatenate(all_y_mag),
        'y_azm': np.concatenate(all_y_azm),
        'filenames': all_filenames,
        'is_labeled': np.array(all_is_labeled),
    }


def compute_detection_metrics(results):
    """Detection: AUC, precision-recall, F1, confusion matrix."""
    probs = np.exp(results['det_logits'] - np.max(results['det_logits'], axis=1, keepdims=True))
    probs = probs / probs.sum(axis=1, keepdims=True)
    det_probs = probs[:, 0]  # Model class 0 = event (inverted class mapping)
    det_preds = (det_probs > 0.5).astype(int)
    targets = results['y_event']

    # AUC
    try:
        auc = roc_auc_score(targets, det_probs)
    except ValueError:
        auc = 0.5

    # ROC curve
    fpr, tpr, thresholds_roc = roc_curve(targets, det_probs)

    # PR curve
    precision, recall, thresholds_pr = precision_recall_curve(targets, det_probs)

    # Confusion matrix at threshold=0.5
    cm = confusion_matrix(targets, det_preds)

    # F1 at various thresholds
    best_f1 = 0.0
    best_thresh = 0.5
    for t in np.arange(0.1, 0.9, 0.01):
        preds_t = (det_probs > t).astype(int)
        tp = ((preds_t == 1) & (targets == 1)).sum()
        fp = ((preds_t == 1) & (targets == 0)).sum()
        fn = ((preds_t == 0) & (targets == 1)).sum()
        f1 = 2 * tp / (2 * tp + fp + fn + 1e-8)
        if f1 > best_f1:
            best_f1 = f1
            best_thresh = t

    return {
        'det_auc': float(auc),
        'det_f1_best': float(best_f1),
        'det_best_threshold': float(best_thresh),
        'det_confusion_matrix': cm.tolist(),
        'det_roc_fpr': fpr.tolist(),
        'det_roc_tpr': tpr.tolist(),
        'det_pr_precision': precision.tolist(),
        'det_pr_recall': recall.tolist(),
    }


def compute_magnitude_metrics(results):
    """Magnitude: accuracy, per-class, confusion matrix."""
    mag_preds = np.argmax(results['mag_logits'], axis=1)
    targets = results['y_mag']
    labeled = results['is_labeled']

    if labeled.sum() == 0:
        return {'mag_accuracy': 0.0, 'mag_confusion_matrix': []}

    mag_preds_l = mag_preds[labeled]
    targets_l = targets[labeled]

    acc = (mag_preds_l == targets_l).mean()
    cm = confusion_matrix(targets_l, mag_preds_l, labels=range(5))

    return {
        'mag_accuracy': float(acc),
        'mag_confusion_matrix': cm.tolist(),
        'mag_report': classification_report(targets_l, mag_preds_l, zero_division=0, output_dict=False),
    }


def compute_azimuth_metrics(results):
    """Azimuth: MAE, median error, circular correlation, %within thresholds."""
    pred = results['azm_pred']    # (N, 2) sin/cos
    target = results['y_azm']    # (N, 2) sin/cos
    labeled = results['is_labeled']

    if labeled.sum() == 0:
        return {'azm_mae_deg': 0.0}

    pred_l = pred[labeled]
    target_l = target[labeled]

    # Angular error in degrees
    cos_sim = np.sum(pred_l * target_l, axis=1)
    cos_sim = np.clip(cos_sim, -1.0, 1.0)
    errors_rad = np.arccos(cos_sim)
    errors_deg = np.degrees(errors_rad)

    mae = errors_deg.mean()
    median_err = np.median(errors_deg)

    # % within thresholds
    within_30 = (errors_deg < 30).mean()
    within_60 = (errors_deg < 60).mean()
    within_90 = (errors_deg < 90).mean()

    # Circular correlation
    pred_azm = np.arctan2(pred_l[:, 0], pred_l[:, 1])
    target_azm = np.arctan2(target_l[:, 0], target_l[:, 1])
    if len(pred_azm) > 2:
        cos_diff = np.cos(pred_azm - target_azm)
        circ_corr = float(np.mean(cos_diff))
    else:
        circ_corr = 0.0

    return {
        'azm_mae_deg': float(mae),
        'azm_median_err_deg': float(median_err),
        'azm_within_30_deg': float(within_30),
        'azm_within_60_deg': float(within_60),
        'azm_within_90_deg': float(within_90),
        'azm_circular_corr': float(circ_corr),
        'azm_error_hist_bins': np.histogram(errors_deg, bins=18, range=(0, 180))[0].tolist(),
    }


def plot_diagnostics(metrics: dict, save_dir: str):
    """Generate diagnostic plots."""
    os.makedirs(save_dir, exist_ok=True)

    # 1. ROC curve
    fig, ax = plt.subplots(figsize=(8, 6))
    fpr = metrics['det_roc_fpr']
    tpr = metrics['det_roc_tpr']
    ax.plot(fpr, tpr, label=f'AUC = {metrics["det_auc"]:.4f}', color='#2563EB', linewidth=2)
    ax.plot([0, 1], [0, 1], 'k--', alpha=0.3)
    ax.set_xlabel('False Positive Rate', fontsize=12)
    ax.set_ylabel('True Positive Rate', fontsize=12)
    ax.set_title('Detection ROC Curve', fontsize=14)
    ax.legend(fontsize=12)
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(save_dir, 'roc_curve.png'), dpi=150)
    plt.close(fig)

    # 2. PR curve
    fig, ax = plt.subplots(figsize=(8, 6))
    ax.plot(metrics['det_pr_recall'], metrics['det_pr_precision'], color='#2563EB', linewidth=2)
    ax.set_xlabel('Recall', fontsize=12)
    ax.set_ylabel('Precision', fontsize=12)
    ax.set_title('Detection Precision-Recall Curve', fontsize=14)
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(save_dir, 'pr_curve.png'), dpi=150)
    plt.close(fig)

    # 3. Azimuth error histogram
    fig, ax = plt.subplots(figsize=(8, 5))
    bins = np.arange(0, 180, 10)
    errors = metrics.get('azm_error_hist_bins', [])
    if errors:
        ax.bar(bins[:len(errors)], errors, width=8, color='#F59E0B', alpha=0.8)
    ax.set_xlabel('Azimuth Error (degrees)', fontsize=12)
    ax.set_ylabel('Count', fontsize=12)
    ax.set_title(f'Azimuth Error Distribution (MAE={metrics.get("azm_mae_deg", 0):.1f}°)', fontsize=14)
    ax.grid(True, alpha=0.3, axis='y')
    fig.tight_layout()
    fig.savefig(os.path.join(save_dir, 'azimuth_error_hist.png'), dpi=150)
    plt.close(fig)

    # 4. Confusion matrix heatmap
    cm = np.array(metrics.get('det_confusion_matrix', []))
    if cm.shape == (2, 2):
        fig, ax = plt.subplots(figsize=(6, 5))
        im = ax.imshow(cm, interpolation='nearest', cmap='Blues')
        ax.set_title('Detection Confusion Matrix', fontsize=14)
        ax.set_xlabel('Predicted', fontsize=12)
        ax.set_ylabel('True', fontsize=12)
        for i in range(2):
            for j in range(2):
                ax.text(j, i, str(cm[i, j]), ha='center', va='center', fontsize=14,
                       color='white' if cm[i, j] > cm.max()/2 else 'black')
        ax.set_xticks([0, 1])
        ax.set_yticks([0, 1])
        ax.set_xticklabels(['No Event', 'Event'])
        ax.set_yticklabels(['No Event', 'Event'])
        fig.colorbar(im, fraction=0.046, pad=0.04)
        fig.tight_layout()
        fig.savefig(os.path.join(save_dir, 'detection_confusion.png'), dpi=150)
        plt.close(fig)

    # 5. Magnitude confusion matrix
    mag_cm = np.array(metrics.get('mag_confusion_matrix', []))
    if mag_cm.shape == (5, 5):
        fig, ax = plt.subplots(figsize=(7, 6))
        im = ax.imshow(mag_cm, interpolation='nearest', cmap='Oranges')
        ax.set_title('Magnitude Confusion Matrix', fontsize=14)
        ax.set_xlabel('Predicted', fontsize=12)
        ax.set_ylabel('True', fontsize=12)
        for i in range(5):
            for j in range(5):
                ax.text(j, i, str(mag_cm[i, j]), ha='center', va='center', fontsize=10,
                       color='white' if mag_cm[i, j] > mag_cm.max()/2 else 'black')
        ax.set_xticks(range(5))
        ax.set_yticks(range(5))
        ax.set_xticklabels(['<4', '4-4.5', '4.5-5', '5-5.5', '5.5+'], fontsize=9)
        ax.set_yticklabels(['<4', '4-4.5', '4.5-5', '5-5.5', '5.5+'], fontsize=9)
        fig.colorbar(im, fraction=0.046, pad=0.04)
        fig.tight_layout()
        fig.savefig(os.path.join(save_dir, 'magnitude_confusion.png'), dpi=150)
        plt.close(fig)

    print(f'Plots saved to {save_dir}')


def main():
    parser = argparse.ArgumentParser(description='V9.5 Evaluation')
    parser.add_argument('--checkpoint', type=str, required=True)
    parser.add_argument('--config', type=str, default='training/config_v95.py')
    parser.add_argument('--split', type=str, default='test',
                        choices=['val', 'test'])
    parser.add_argument('--save_dir', type=str, default='d:/opt/pimes/laws/training/metrics')
    args = parser.parse_args()

    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    config = TrainingConfig()

    # Build model
    from Bayesian.V9_5_Bayesian_Model import MultiTaskScalogramV9_5_Bayesian
    model = MultiTaskScalogramV9_5_Bayesian(
        prior_dim=config.prior_dim,
        img_feat_dim=config.img_feat_dim,
        num_stations=config.num_stations,
    ).to(device)
    model = load_checkpoint(model, args.checkpoint, device)
    model.eval()

    # Data
    _, _, test_loader, _ = create_dataloaders(config)
    if args.split == 'val':
        _, val_loader, _, _ = create_dataloaders(config)
        loader = val_loader
    else:
        loader = test_loader

    if loader is None:
        print('ERROR: No test data available (need labels)')
        return

    print(f'Running evaluation on {args.split} split ({len(loader.dataset)} samples)...')
    results = run_eval(model, loader, device)

    # Compute metrics
    det_metrics = compute_detection_metrics(results)
    mag_metrics = compute_magnitude_metrics(results)
    azm_metrics = compute_azimuth_metrics(results)

    all_metrics = {**det_metrics, **mag_metrics, **azm_metrics}

    # Print summary
    print('═' * 60)
    print('V9.5 EVALUATION RESULTS')
    print('═' * 60)
    print(f'Detection AUC:       {all_metrics.get("det_auc", 0):.4f}')
    print(f'Detection F1 (best): {all_metrics.get("det_f1_best", 0):.4f}')
    print(f'Best threshold:      {all_metrics.get("det_best_threshold", 0):.3f}')
    print(f'Magnitude accuracy:  {all_metrics.get("mag_accuracy", 0):.4f}')
    print(f'Azimuth MAE:         {all_metrics.get("azm_mae_deg", 0):.1f}°')
    print(f'Azimuth median:      {all_metrics.get("azm_median_err_deg", 0):.1f}°')
    print(f'Within 30°:          {all_metrics.get("azm_within_30_deg", 0):.1%}')
    print(f'Within 60°:          {all_metrics.get("azm_within_60_deg", 0):.1%}')
    print(f'Within 90°:          {all_metrics.get("azm_within_90_deg", 0):.1%}')
    print('═' * 60)

    # Save metrics JSON
    os.makedirs(args.save_dir, exist_ok=True)
    metrics_path = os.path.join(args.save_dir, 'metrics_v95.json')
    # Remove non-serializable large arrays for JSON
    serializable = {}
    for k, v in all_metrics.items():
        if isinstance(v, list) and len(v) > 100:
            # Truncate large arrays (ROC curves etc)
            serializable[k] = v[:10] + ['...']
        else:
            serializable[k] = v
    with open(metrics_path, 'w') as f:
        json.dump(serializable, f, indent=2, default=str)
    print(f'Metrics saved to {metrics_path}')

    # Plots
    plot_diagnostics(all_metrics, args.save_dir)


if __name__ == '__main__':
    main()
