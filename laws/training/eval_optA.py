#!/usr/bin/env python3
"""
OptA Evaluation — recall@FPR=5% gate metric
===========================================
Usage:
    python training/eval_optA.py --checkpoint checkpoints/optA/best_epoch28.pt
"""
import os, sys, json, argparse
from pathlib import Path
import importlib.util

import numpy as np
import torch
from sklearn.metrics import roc_auc_score, roc_curve, confusion_matrix, classification_report, average_precision_score

_HERE = Path(__file__).parent.parent
sys.path.insert(0, str(_HERE))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from training.dataset_v95 import ScalogramDataset, create_dataloaders
from Bayesian.V9_5_Bayesian_Model import MultiTaskScalogramV9_5_Bayesian


def load_config(config_path):
    spec = importlib.util.spec_from_file_location('user_config', config_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.TrainingConfig()


def load_checkpoint(model, ckpt_path, device):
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
    model.eval()
    all_det_logits, all_mag_logits, all_azm_pred = [], [], []
    all_y_event, all_y_mag, all_y_azm = [], [], []
    all_gate, all_filenames, all_is_labeled = [], [], []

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


def compute_ece(targets, probs, n_bins: int = 10):
    """Expected Calibration Error: mean |acc_bin - conf_bin| over bins."""
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n_total = len(targets)
    for i in range(n_bins):
        lo, hi = bins[i], bins[i + 1]
        m = (probs > lo) & (probs <= hi)
        if m.sum() == 0:
            continue
        conf = probs[m].mean()
        acc = targets[m].mean()
        ece += (m.sum() / n_total) * abs(acc - conf)
    return float(ece)


def compute_recall_at_fpr(targets, probs, fpr_target=0.05):
    """Compute recall at a given FPR threshold (gate metric)."""
    fpr, tpr, thresholds = roc_curve(targets, probs)
    # Find the threshold where FPR <= fpr_target
    mask = fpr <= fpr_target
    if mask.any():
        recall = tpr[mask][-1]  # highest recall at FPR <= target
        threshold = thresholds[mask][-1]
        return float(recall), float(threshold), float(fpr[mask][-1])
    return 0.0, 1.0, 0.0


def main():
    parser = argparse.ArgumentParser(description='OptA Evaluation')
    parser.add_argument('--checkpoint', type=str, required=True)
    parser.add_argument('--config', type=str, default='training/config_v95_optA.py')
    parser.add_argument('--split', type=str, default='test', choices=['val', 'test'])
    parser.add_argument('--save_dir', type=str, default='D:/opt/pimes/laws/training/metrics_optA')
    parser.add_argument('--blind-only', action='store_true',
                        help='Eval ONLY on blind stations (override exclude_stations, filter samples)')
    args = parser.parse_args()

    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    config = load_config(args.config)

    # Build model
    model = MultiTaskScalogramV9_5_Bayesian(
        prior_dim=config.prior_dim,
        img_feat_dim=config.img_feat_dim,
        num_stations=config.num_stations,
    ).to(device)
    model = load_checkpoint(model, args.checkpoint, device)
    model.eval()

    # Data — mirror train_v95.py create_dataloaders logic
    BLIND_STATIONS = ['ALR', 'SCN', 'GTO', 'SRG', 'YOG']
    exclude = () if args.blind_only else getattr(config, 'exclude_stations', ())
    test_ds = ScalogramDataset(
        config, split='test', labeled_only=True, transform=False,
        exclude_stations=exclude
    )
    if args.blind_only:
        test_ds.samples = [s for s in test_ds.samples if s[1] in BLIND_STATIONS]
        test_ds._n_labeled = sum(1 for s in test_ds.samples if s[4])
        test_ds._n_unlabeled = len(test_ds.samples) - test_ds._n_labeled
    if len(test_ds) == 0:
        print('ERROR: No test data. Check config.data_root and exclude_stations.')
        return

    loader = torch.utils.data.DataLoader(
        test_ds, batch_size=config.batch_size, shuffle=False,
        num_workers=config.num_workers,
        collate_fn=lambda batch: {k: torch.stack([b[k] for b in batch]) if isinstance(batch[0][k], torch.Tensor) else [b[k] for b in batch] for k in batch[0].keys()},
    )

    print(f'Running eval on {args.split} split ({len(test_ds)} samples)...')
    results = run_eval(model, loader, device)

    # Detection probs
    probs = np.exp(results['det_logits'] - np.max(results['det_logits'], axis=1, keepdims=True))
    probs = probs / probs.sum(axis=1, keepdims=True)
    # Model class 0 = event (inverted during focal_ce training with extreme imbalance)
    det_probs = probs[:, 0]
    targets = results['y_event']

    # === Gate Metric ===
    recall_5pct, thresh_5pct, actual_fpr_5pct = compute_recall_at_fpr(targets, det_probs, fpr_target=0.05)

    # === Standard Detection Metrics ===
    try:
        auc = roc_auc_score(targets, det_probs)
    except ValueError:
        auc = 0.5

    # PR-AUC (primary metric for imbalanced detection)
    try:
        pr_auc = average_precision_score(targets, det_probs)
    except ValueError:
        pr_auc = 0.0

    # ECE (calibration)
    ece = compute_ece(targets, det_probs)

    fpr_full, tpr_full, _ = roc_curve(targets, det_probs)

    # Confusion matrix at threshold=0.5
    det_preds_05 = (det_probs > 0.5).astype(int)
    cm = confusion_matrix(targets, det_preds_05)

    # Best F1
    best_f1, best_thresh = 0.0, 0.5
    for t in np.arange(0.1, 0.9, 0.01):
        preds_t = (det_probs > t).astype(int)
        tp = ((preds_t == 1) & (targets == 1)).sum()
        fp = ((preds_t == 1) & (targets == 0)).sum()
        fn = ((preds_t == 0) & (targets == 1)).sum()
        f1 = 2 * tp / (2 * tp + fp + fn + 1e-8)
        if f1 > best_f1:
            best_f1 = f1
            best_thresh = t

    # Magnitude accuracy
    mag_preds = np.argmax(results['mag_logits'], axis=1)
    labeled = results['is_labeled']
    if labeled.sum() > 0:
        mag_acc = (mag_preds[labeled] == results['y_mag'][labeled]).mean()
    else:
        mag_acc = 0.0

    # Azimuth MAE
    if labeled.sum() > 0:
        pred_l = results['azm_pred'][labeled]
        target_l = results['y_azm'][labeled]
        cos_sim = np.clip(np.sum(pred_l * target_l, axis=1), -1.0, 1.0)
        errors_deg = np.degrees(np.arccos(cos_sim))
        azm_mae = float(errors_deg.mean())
    else:
        azm_mae = 0.0

    # === Print ===
    gate_pass = "[PASS]" if recall_5pct >= 0.5 else "[FAIL]"
    print()
    print('=' * 60)
    print('OptA EVALUATION RESULTS')
    print('=' * 60)
    print(f'Checkpoint:           {args.checkpoint}')
    print(f'Test samples:         {len(test_ds)}')
    eval_stations = BLIND_STATIONS if args.blind_only else list(getattr(config, 'exclude_stations', ()))
    print(f'Stations evaluated:   {"BLIND: " + ",".join(eval_stations) if args.blind_only else "non-blind (excluded: " + ",".join(eval_stations) + ")"}')
    print('-' * 60)
    print(f'* GATE recall@FPR=5%: {recall_5pct:.4f} (threshold={thresh_5pct:.4f}) {gate_pass}')
    print(f'  (target: >= 0.5)')
    print('-' * 60)
    print(f'Detection AUC:        {auc:.4f}')
    print(f'Detection PR-AUC:     {pr_auc:.4f}  (primary for imbalance)')
    print(f'Expected Calib Err:   {ece:.4f}')
    print(f'Detection F1 (best):  {best_f1:.4f} (threshold={best_thresh:.3f})')
    print(f'Confusion matrix @0.5:')
    print(f'  {cm}')
    print(f'Magnitude accuracy:   {mag_acc:.4f}')
    print(f'Azimuth MAE:          {azm_mae:.1f}°')
    print('=' * 60)

    # Save metrics
    os.makedirs(args.save_dir, exist_ok=True)
    metrics = {
        'gate_recall_at_fpr5pct': recall_5pct,
        'gate_threshold': thresh_5pct,
        'gate_actual_fpr': actual_fpr_5pct,
        'gate_pass': recall_5pct >= 0.5,
        'det_auc': float(auc),
        'det_pr_auc': float(pr_auc),
        'det_ece': ece,
        'det_f1_best': float(best_f1),
        'det_best_threshold': float(best_thresh),
        'det_confusion_matrix': cm.tolist(),
        'mag_accuracy': float(mag_acc),
        'azm_mae_deg': azm_mae,
        'n_test_samples': len(test_ds),
        'excluded_stations': list(getattr(config, 'exclude_stations', ())),
    }
    metrics_path = os.path.join(args.save_dir, 'metrics_optA.json')
    with open(metrics_path, 'w') as f:
        json.dump(metrics, f, indent=2, default=str)
    print(f'Metrics saved to {metrics_path}')


if __name__ == '__main__':
    main()
