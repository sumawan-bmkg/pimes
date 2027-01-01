#!/usr/bin/env python3
"""
E-blind-10 evaluation for V9.5.
===============================
Runs a checkpoint on the temporal holdout window 2025-07-01 .. 2026-07-19
(parsed from scalogram_STATION_YYYYMMDD.h5 filenames) and reports the
detection AUC — the plan gate metric.

Note: original 2026-07-13..22 window had 0 positives (AUC undefined).
Window moved to 2025-07-01..2026-07-19 which contains 14 positives.

Usage (on server):
    python training/eval_eblind10.py --checkpoint /opt/pimes/laws/checkpoints/retrained/best_epoch*.pt
    python training/eval_eblind10.py --checkpoint /opt/pimes/laws/checkpoints/v95_pimes_champion.pth
"""
import os, sys, re, json, argparse
from pathlib import Path
from datetime import date

import numpy as np
import torch

_HERE = Path(__file__).parent.parent
sys.path.insert(0, str(_HERE))

from training.config_v95 import TrainingConfig
from training.dataset_v95 import create_dataloaders
from training.evaluate_v95 import (
    load_checkpoint, run_eval, compute_detection_metrics,
)
from Bayesian.V9_5_Bayesian_Model import MultiTaskScalogramV9_5_Bayesian


# E-blind temporal holdout window (inclusive)
WINDOW_START = date(2025, 7, 1)
WINDOW_END = date(2026, 7, 19)


def filename_date(fn: str):
    """Extract date from scalogram_STATION_YYYYMMDD.h5."""
    m = re.search(r'(\d{4})(\d{2})(\d{2})', fn)
    if not m:
        return None
    try:
        return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


def filter_to_window(results):
    """Keep only samples within E-blind-10 window. Returns subset dict."""
    keep = []
    for i, fn in enumerate(results['filenames']):
        d = filename_date(fn)
        if d is not None and WINDOW_START <= d <= WINDOW_END:
            keep.append(i)
    idx = np.array(keep, dtype=int)
    sub = {}
    for k, v in results.items():
        if isinstance(v, np.ndarray):
            sub[k] = v[idx]
        else:  # list
            sub[k] = [v[i] for i in keep]
    return sub


def main():
    parser = argparse.ArgumentParser(description='V9.5 E-blind-10 evaluation')
    parser.add_argument('--checkpoint', type=str, required=True)
    parser.add_argument('--save_dir', type=str, default='/opt/pimes/laws/training/metrics_eblind10')
    args = parser.parse_args()

    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    config = TrainingConfig()

    model = MultiTaskScalogramV9_5_Bayesian(
        prior_dim=config.prior_dim,
        img_feat_dim=config.img_feat_dim,
        num_stations=config.num_stations,
    ).to(device)
    model = load_checkpoint(model, args.checkpoint, device)
    model.eval()

    _, _, test_loader, _ = create_dataloaders(config)
    if test_loader is None:
        print('ERROR: No test data (need labels)')
        return

    print(f'Running full eval ({len(test_loader.dataset)} samples)...')
    results = run_eval(model, test_loader, device)

    # Date stats
    all_dates = [filename_date(fn) for fn in results['filenames']]
    valid = [d for d in all_dates if d is not None]
    if valid:
        print(f'Data date range: {min(valid)} .. {max(valid)} ({len(valid)} samples with dates)')

    sub = filter_to_window(results)
    n = len(sub['filenames'])
    n_pos = int(sub['y_event'].sum())
    print(f'E-blind-10 window {WINDOW_START}..{WINDOW_END}: {n} samples, {n_pos} positives')

    if n == 0 or n_pos == 0:
        print('ERROR: No positives in window — AUC undefined')
        return

    metrics = compute_detection_metrics(sub)
    auc = metrics['det_auc']
    recall_at_fpr5 = metrics.get('det_recall_at_fpr5pct', 0.0)
    GATE_RECALL = 0.5  # user decision: recall@FPR=5% >= 0.5

    print('═' * 60)
    print('E-BLIND-10 EVALUATION')
    print('═' * 60)
    print(f'Checkpoint:     {args.checkpoint}')
    print(f'Window:         {WINDOW_START} .. {WINDOW_END}')
    print(f'Samples:        {n} ({n_pos} positives)')
    print(f'Detection AUC:  {auc:.4f}')
    print(f'Recall@FPR=5%:  {recall_at_fpr5:.4f}')
    print(f'F1 (best):      {metrics["det_f1_best"]:.4f}')
    print(f'Best thresh:    {metrics["det_best_threshold"]:.3f}')
    print('═' * 60)
    print(f'GATE (plan):    replace champion if recall@FPR=5% >= {GATE_RECALL}')

    os.makedirs(args.save_dir, exist_ok=True)
    out = {
        'checkpoint': args.checkpoint,
        'window_start': str(WINDOW_START),
        'window_end': str(WINDOW_END),
        'n_samples': n,
        'n_positives': int(n_pos),
        'det_auc': auc,
        'det_recall_at_fpr5pct': recall_at_fpr5,
        'det_f1_best': metrics['det_f1_best'],
        'det_best_threshold': metrics['det_best_threshold'],
        'gate_recall': GATE_RECALL,
        'passes_gate': recall_at_fpr5 >= GATE_RECALL,
    }
    path = os.path.join(args.save_dir, f'eblind10_{Path(args.checkpoint).stem}.json')
    with open(path, 'w') as f:
        json.dump(out, f, indent=2)
    print(f'Saved: {path}')


if __name__ == '__main__':
    main()
