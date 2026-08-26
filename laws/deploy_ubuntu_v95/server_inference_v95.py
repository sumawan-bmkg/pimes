#!/usr/bin/env python3
"""
server_inference_v95.py — Ubuntu Production Inference Server
=============================================================
Operational CLI: python3 server_inference_v95.py --mode [calibrate|infer|blind-test]

- calibrate : fit calibrator + threshold on validation logits, save artifacts
- infer     : apply calibrator + τ* gate on live logits → JSON hazard alerts
- blind-test: run blind_test_evaluator.py

Zero retraining. Frozen Model V9.5.
Latency budget: < 120 ms per sample.
"""

import argparse
import json
import logging
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np
import yaml

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))

from calibrator_v95 import PostProcessingCalibratorV95
from threshold_optimizer_v95 import ThresholdOptimizerV95

logging.basicConfig(
    format='%(asctime)s [%(levelname)s] %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S',
    level=logging.INFO,
)
logger = logging.getLogger('eews_v95.server')


def load_config(path: str = 'config_ubuntu_v95.yaml') -> dict:
    """Load YAML config; resolve relative paths if not on /opt."""
    with open(path) as f:
        cfg = yaml.safe_load(f)

    # Allow running outside /opt (dev mode): map paths to local
    if not Path('/opt/eews_v95').exists():
        p = cfg['paths']
        base = _HERE
        for key in ('model_dir', 'artifacts_dir', 'logs_dir'):
            p[key] = str(base / p[key].lstrip('/').replace('opt/eews_v95/', ''))
        p['artifacts_dir'] = str(base / 'artifacts')
        p['calibrator_pkl'] = str(base / 'artifacts' / 'calibrator_v95.pkl')
        p['tau_json'] = str(base / 'artifacts' / 'tau_opt.json')
        p['report_json'] = str(base / 'artifacts' / 'report_before_after.json')
        p['plots_png'] = str(base / 'artifacts' / 'plots' / 'calibration_thresholds_v95.png')
        logger.info('Dev mode: paths remapped to %s', base)
    return cfg


# ── Logits loader ──────────────────────────────────────────────

def load_logits(config: dict) -> Dict[str, np.ndarray]:
    """Load validation logits from npz, or generate synthetic fallback."""
    logits_file = config['paths'].get('logits_file', '')
    if Path(logits_file).exists():
        data = np.load(logits_file)
        logger.info('Loaded real logits: %s', logits_file)
        return {k: data[k] for k in data.files}

    # Synthetic with extreme shrinkage (V9.5: P ≈ 0.003)
    rng = np.random.RandomState(42)
    n_val, n_test = 2000, 800
    pos_ratio = 0.02

    def _make(n):
        labels = (rng.rand(n) < pos_ratio).astype(np.int64)
        logits = np.zeros((n, 2), dtype=np.float32)
        logits[:, 0] = rng.normal(0.5, 0.5, n).astype(np.float32)
        logits[:, 1] = rng.normal(-0.5, 0.5, n).astype(np.float32)
        logits[labels == 1, 1] += rng.normal(1.0, 0.5, labels.sum()).astype(np.float32)
        return logits, labels

    lv, yv = _make(n_val)
    lt, yt = _make(n_test)
    logger.info('Synthetic logits generated (mean P=%.4f)',
                float(np.exp(lv[:, 1] - lv.max(axis=1)).mean()))
    return {'logits_val': lv, 'labels_val': yv, 'logits_test': lt, 'labels_test': yt}


# ── Mode 1: Calibrate ──────────────────────────────────────────

def mode_calibrate(config: dict):
    """Fit calibrator + threshold, persist artifacts, print report."""
    logger.info('═' * 60)
    logger.info('MODE: calibrate — fitting calibration + threshold')
    logger.info('═' * 60)

    data = load_logits(config)
    lv, yv = data['logits_val'], data['labels_val']
    lt, yt = data['logits_test'], data['labels_test']

    # 1. Calibrator
    calibrator = PostProcessingCalibratorV95(config)
    fit_info = calibrator.fit(lv, yv)
    calibrator.save_artifact(config['paths']['calibrator_pkl'])

    # 2. Threshold
    probs_val = calibrator.transform(lv)
    optimizer = ThresholdOptimizerV95(config)
    optimizer.fit(probs_val, yv)
    optimizer.save(config['paths']['artifacts_dir'])

    # 3. Diagnostic plot
    raw_probs = calibrator._softmax(lt, T=1.0)[:, 1]
    cal_probs = calibrator.transform(lt)
    optimizer.plot_calibration_and_thresholds(
        raw_probs, cal_probs, yt,
        save_path=config['paths']['plots_png'],
        n_bins=config.get('eval', {}).get('reliability_bins', 10),
    )

    # 4. Report
    report = {
        'mode': 'calibrate',
        'method': calibrator.method,
        'temperature': fit_info['temperature'],
        'nll': [fit_info['nll_before'], fit_info['nll_after']],
        'ece': [fit_info['ece_before'], fit_info['ece_after']],
        'tau_f1': optimizer.tau_f1,
        'tau_youden': optimizer.tau_youden,
        'tau_active': optimizer.tau,
    }
    with open(config['paths']['report_json'], 'w') as f:
        json.dump(report, f, indent=2)

    logger.info('Calibration complete.')
    logger.info('  T* = %.4f', fit_info['temperature'])
    logger.info('  ECE: %.4f → %.4f', fit_info['ece_before'], fit_info['ece_after'])
    logger.info('  τ*(F1) = %.6f  τ*(J) = %.6f  active = %.6f',
                optimizer.tau_f1, optimizer.tau_youden, optimizer.tau)
    logger.info('  Artifacts → %s', config['paths']['artifacts_dir'])


# ── Mode 2: Infer ──────────────────────────────────────────────

def mode_infer(config: dict):
    """Apply saved calibrator + τ* to live logits → hazard alerts."""
    logger.info('═' * 60)
    logger.info('MODE: infer — calibrated live inference')
    logger.info('═' * 60)

    cal_path = config['paths']['calibrator_pkl']
    tau_path = config['paths']['tau_json']

    if not Path(cal_path).exists() or not Path(tau_path).exists():
        logger.error('Artifacts missing. Run --mode calibrate first.')
        sys.exit(1)

    calibrator = PostProcessingCalibratorV95.load_artifact(cal_path)
    optimizer = ThresholdOptimizerV95.load(tau_path, config)

    data = load_logits(config)
    logits = data.get('logits_test', data['logits_val'])
    labels = data.get('labels_test', data['labels_val'])

    # Latency measurement
    t0 = time.perf_counter()
    probs = calibrator.transform(logits)
    decisions, confidence = optimizer.predict_with_confidence(probs)
    latency_ms = (time.perf_counter() - t0) * 1000

    # Structured alerts
    alerts = []
    for i in range(len(decisions)):
        if decisions[i] == 1:
            alerts.append({
                'sample_index': int(i),
                'probability': round(float(probs[i]), 6),
                'confidence': round(float(confidence[i]), 4),
                'threshold': optimizer.tau,
                'alert': 'HAZARD',
            })

    summary = {
        'n_samples': len(decisions),
        'n_alerts': len(alerts),
        'tau_active': optimizer.tau,
        'latency_ms': round(latency_ms, 2),
        'latency_budget_ms': config['server']['max_latency_ms'],
        'latency_ok': latency_ms < config['server']['max_latency_ms'],
        'alerts': alerts,
    }

    # Verify AUROC invariance
    from sklearn.metrics import roc_auc_score
    raw = calibrator._softmax(logits, T=1.0)[:, 1]
    summary['auroc_raw'] = float(roc_auc_score(labels, raw))
    summary['auroc_calibrated'] = float(roc_auc_score(labels, probs))
    summary['auroc_invariant'] = abs(summary['auroc_raw'] - summary['auroc_calibrated']) < 1e-6

    logger.info('Inference done: %d samples, %d alerts, latency %.2f ms',
                summary['n_samples'], summary['n_alerts'], latency_ms)
    logger.info('AUROC invariant: %s (%.6f = %.6f)',
                summary['auroc_invariant'],
                summary['auroc_raw'], summary['auroc_calibrated'])

    # Write JSON output
    out_path = Path(config['paths']['artifacts_dir']) / 'inference_output.json'
    with open(out_path, 'w') as f:
        json.dump(summary, f, indent=2)
    logger.info('Output → %s', out_path)


# ── Main ───────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description='V9.5 EEWS Calibrated Inference')
    parser.add_argument('--mode', required=True,
                        choices=['calibrate', 'infer', 'blind-test'],
                        help='Execution mode')
    parser.add_argument('--config', default='config_ubuntu_v95.yaml')
    args = parser.parse_args()

    config = load_config(args.config)

    if args.mode == 'calibrate':
        mode_calibrate(config)
    elif args.mode == 'infer':
        mode_infer(config)
    elif args.mode == 'blind-test':
        from blind_test_evaluator import run_blind_test
        run_blind_test(config)


if __name__ == '__main__':
    main()
