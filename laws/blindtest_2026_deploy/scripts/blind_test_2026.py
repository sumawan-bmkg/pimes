#!/usr/bin/env python3
"""
blind_test_2026.py — Out-of-Sample 2026 Blind-Test Evaluation Audit
===================================================================
Validates frozen + calibrated Model V9.5 on unseen 2026 HDF5 scalograms.

Protocol (station-level split — strict OOD):
  MODE fit : 19 stations → fit calibrator + τ* on REAL V9.5 logits
  MODE eval: 5 held-out stations (ALR, SCN, GTO, SRG, YOG) → blind test

  Baseline:    P = softmax(z), τ = 0.5
  Optimized:   calibrator_v95_2026.pkl → P_cal, gate at τ* (tau_opt_2026.json)

Usage:
    python blind_test_2026.py --mode fit   --limit 3   # smoke: fit on subset
    python blind_test_2026.py --mode eval              # full blind test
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

# ── Imports ──────────────────────────────────────────────────
_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))

from calibrator_v95 import PostProcessingCalibratorV95
from threshold_optimizer_v95 import ThresholdOptimizerV95

logging.basicConfig(
    format='%(asctime)s [%(levelname)s] %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S',
    level=logging.INFO,
)
logger = logging.getLogger('blind_test_2026')

# ── Paths (Windows workspace by default; env overrides for Ubuntu) ──
import os as _os
LAWS_ROOT = Path(_os.environ.get('LAWS_ROOT', 'D:/opt/pimes/laws'))
DATA_ROOT = _os.environ.get('DATA_ROOT', 'D:/multi/scalogramv3/2026/scalogram')
V95_CKPT = Path(_os.environ.get('V95_CKPT', LAWS_ROOT / 'checkpoints' / 'v95_pimes_champion.pth'))
PRIORS_DIR = Path(_os.environ.get('PRIORS_DIR', LAWS_ROOT / 'priors' / 'priors'))
MODEL_PY = Path(_os.environ.get('MODEL_PY', LAWS_ROOT / 'Bayesian' / 'V9_5_Bayesian_Model.py'))
ARTIFACTS = _HERE / 'artifacts'
ARTIFACTS.mkdir(parents=True, exist_ok=True)

CAL_PKL_2026 = ARTIFACTS / 'calibrator_v95_2026.pkl'
TAU_JSON_2026 = ARTIFACTS / 'tau_opt_2026.json'
RESULTS_JSON = ARTIFACTS / 'blind_test_2026_results.json'

# 24 stations in 2026; model embedding has 23 slots
STATION_CODES = [
    'ALR', 'AMB', 'CLP', 'GSI', 'GTO', 'JYP', 'KPY', 'LPS', 'LUT',
    'LWA', 'LWK', 'MLB', 'PLU', 'SBG', 'SCN', 'SKB', 'SMI', 'SRG',
    'SRO', 'TND', 'TNT', 'TRD', 'TRT', 'YOG',
]
STATION_TO_IDX = {s: i % 23 for i, s in enumerate(STATION_CODES)}

# Held-out blind-test stations (never used for calibration)
BLIND_STATIONS = ['ALR', 'SCN', 'GTO', 'SRG', 'YOG']


# ═══════════════════════════════════════════════════════════════
# Data Loading
# ═══════════════════════════════════════════════════════════════

def load_prior(station: str) -> np.ndarray:
    """Load 360-dim station prior; uniform fallback if missing."""
    for p in (PRIORS_DIR / f'prior_{station}.pt',
              PRIORS_DIR.parent / f'prior_{station}.pt'):
        if p.exists():
            try:
                import torch
                arr = np.asarray(torch.load(str(p), map_location='cpu',
                                             weights_only=True),
                                 dtype=np.float32).flatten()
                if arr.size == 360:
                    return arr
            except Exception as e:
                logger.warning('Prior load failed %s: %s', p, e)
    return np.ones(360, dtype=np.float32) / 360.0


def scan_2026_data(data_root: Path,
                   stations: Optional[List[str]] = None,
                   limit: Optional[int] = None) -> List[dict]:
    """Load samples. stations=None → all. limit = max per station."""
    files = sorted(data_root.glob('scalogram_*.h5'))
    samples: List[dict] = []
    counts: Dict[str, int] = {}
    n_pos = 0

    import h5py
    for fp in files:
        station = fp.name.split('_')[1] if '_' in fp.name else 'ALR'
        if stations is not None and station not in stations:
            continue
        if limit and counts.get(station, 0) >= limit:
            continue
        try:
            with h5py.File(fp, 'r') as f:
                d = f['daily']
                if station not in d:
                    continue
                g = d[station]
                img = np.array(g['tensors'], dtype=np.float32)
                cosmic = np.array(g['cosmic_features'], dtype=np.float32)
                y = int(np.array(g['label_event']).flatten()[0])
                if img.ndim == 4:
                    img = img[0]
                if cosmic.ndim == 2:
                    cosmic = cosmic[0]
                samples.append({
                    'file': fp.name, 'station': station,
                    'station_id': STATION_TO_IDX.get(station, 0),
                    'x_img': img, 'x_cosmic': cosmic,
                    'prior': load_prior(station), 'y_event': y,
                })
                counts[station] = counts.get(station, 0) + 1
                n_pos += y
        except Exception as e:
            logger.warning('Skip %s: %s', fp.name, e)

    logger.info('Loaded %d samples (%d pos, %.2f%%) from %d stations',
                len(samples), n_pos, 100 * n_pos / max(1, len(samples)),
                len(counts))
    return samples


# ═══════════════════════════════════════════════════════════════
# Frozen Model Inference
# ═══════════════════════════════════════════════════════════════

def build_model(device: str = 'cpu'):
    """Frozen V9.5 + champion checkpoint, eval mode."""
    import importlib.util
    import torch
    sys.path.insert(0, str(LAWS_ROOT))
    spec = importlib.util.spec_from_file_location('V9_5_Bayesian_Model', str(MODEL_PY))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    ModelClass = mod.MultiTaskScalogramV9_5_Bayesian

    model = ModelClass(prior_dim=360, img_feat_dim=512, num_stations=23)
    state = torch.load(str(V95_CKPT), map_location=device, weights_only=True)
    sd = state.get('model_state_dict') or state.get('state_dict') or state
    sd_clean = {k.replace('module.', ''): v for k, v in sd.items()}

    remap = {
        'gnn.gat1.a': 'gnn.gat1_a', 'gnn.gat2.a': 'gnn.gat2_a',
        'gnn.gat1.W': 'gnn.gat1_W', 'gnn.gat2.W': 'gnn.gat2_W',
        'gnn.gat1.norm': 'gnn.gat1_norm', 'gnn.gat2.norm': 'gnn.gat2_norm',
        'gnn.consensus.k_sensitivity': 'gnn.k_sensitivity',
    }
    sd_final = {}
    for k, v in sd_clean.items():
        nk = k
        for old, new in remap.items():
            nk = nk.replace(old, new)
        sd_final[nk] = v

    missing, unexpected = model.load_state_dict(sd_final, strict=False)
    if missing:
        logger.warning('Missing keys: %d (first 5: %s)', len(missing), missing[:5])
    if unexpected:
        logger.warning('Unexpected keys: %d', len(unexpected))

    for p in model.parameters():
        p.requires_grad = False
    model.eval()
    logger.info('V9.5 frozen model ready (%s)', V95_CKPT.name)
    return model


def run_inference(model, samples: List[dict], batch_size: int,
                  device: str) -> np.ndarray:
    """Forward all → detection logits (N, 2)."""
    import torch
    logits_all = []
    t0 = time.perf_counter()
    with torch.no_grad():
        for i in range(0, len(samples), batch_size):
            chunk = samples[i:i + batch_size]
            x_img = torch.from_numpy(np.stack([s['x_img'] for s in chunk])).to(device)
            x_cos = torch.from_numpy(np.stack([s['x_cosmic'] for s in chunk])).to(device)
            prior = torch.from_numpy(np.stack([s['prior'] for s in chunk])).to(device)
            stn = torch.tensor([s['station_id'] for s in chunk], dtype=torch.long, device=device)
            det, _, _, _ = model(x_img, x_cos, prior, stn)
            logits_all.append(det.detach().cpu().numpy())
            if (i // batch_size) % 25 == 0:
                logger.info('  Inference %d/%d', min(i + batch_size, len(samples)), len(samples))
    logits = np.concatenate(logits_all, axis=0)
    elapsed = time.perf_counter() - t0
    logger.info('Inference: %d samples in %.1fs (%.1f ms/sample)',
                len(samples), elapsed, 1000 * elapsed / max(1, len(samples)))
    return logits


# ═══════════════════════════════════════════════════════════════
# Metrics
# ═══════════════════════════════════════════════════════════════

def compute_metrics(labels: np.ndarray, probs: np.ndarray, tau: float) -> Dict:
    """Full metric set at threshold. Handles single-class gracefully."""
    from sklearn.metrics import roc_auc_score, confusion_matrix
    decisions = (probs >= tau).astype(int)
    cm = confusion_matrix(labels, decisions, labels=[0, 1])
    tn, fp, fn, tp = cm.ravel()

    precision = tp / (tp + fp + 1e-12)
    recall = tp / (tp + fn + 1e-12)
    specificity = tn / (tn + fp + 1e-12)
    far = fp / (fp + tn + 1e-12)
    f1 = 2 * precision * recall / (precision + recall + 1e-12)
    try:
        auroc = float(roc_auc_score(labels, probs))
    except ValueError:
        auroc = float('nan')   # single class — not meaningful

    return {
        'precision': round(float(precision), 4),
        'recall': round(float(recall), 4),
        'f1': round(float(f1), 4),
        'specificity': round(float(specificity), 4),
        'far': round(float(far), 4),
        'auroc': auroc,
        'brier': round(float(np.mean((probs - labels) ** 2)), 4),
        'ece': round(compute_ece(labels, probs), 4),
        'n_alerts': int(decisions.sum()),
        'tp': int(tp), 'fp': int(fp), 'fn': int(fn), 'tn': int(tn),
        'tau': tau,
    }


def compute_ece(labels: np.ndarray, probs: np.ndarray, n_bins: int = 10) -> float:
    """Expected Calibration Error."""
    ece = 0.0
    for i in range(n_bins):
        lo, hi = i / n_bins, (i + 1) / n_bins
        in_bin = (probs > lo) & (probs <= hi)
        if in_bin.sum() == 0:
            continue
        ece += (in_bin.sum() / len(labels)) * abs(
            labels[in_bin].mean() - probs[in_bin].mean())
    return float(ece)


# ═══════════════════════════════════════════════════════════════
# MODE fit — calibrate on real 2026 logits (train stations)
# ═══════════════════════════════════════════════════════════════

def mode_fit(args):
    """Fit calibrator + τ* on real V9.5 logits from TRAIN stations."""
    logger.info('=' * 60)
    logger.info('MODE fit — calibrator on REAL 2026 logits (train stations)')
    logger.info('=' * 60)

    train_stations = [s for s in STATION_CODES if s not in BLIND_STATIONS]
    logger.info('Train stations (%d): %s', len(train_stations), train_stations)

    samples = scan_2026_data(Path(args.data_root or DATA_ROOT), stations=train_stations,
                             limit=args.limit)
    if len(samples) < 20:
        logger.error('Too few train samples (%d) — abort', len(samples))
        sys.exit(1)

    model = build_model(args.device)
    logits = run_inference(model, samples, args.batch_size, args.device)
    labels = np.array([s['y_event'] for s in samples], dtype=np.int64)

    # Fit calibrator on REAL logits
    config = yaml.safe_load((_HERE / 'config_ubuntu_v95.yaml').read_text())
    calibrator = PostProcessingCalibratorV95(config)
    calibrator.fit(logits, labels)
    calibrator.save_artifact(CAL_PKL_2026)
    logger.info('Calibrator saved → %s (T*=%.4f, ECE %.4f→%.4f)',
                CAL_PKL_2026, calibrator.T,
                calibrator.fit_info['ece_before'], calibrator.fit_info['ece_after'])

    # Fit threshold on calibrated probabilities
    probs = calibrator.transform(logits)
    optimizer = ThresholdOptimizerV95(config)
    optimizer.fit(probs, labels)
    optimizer.save(ARTIFACTS)
    # rename to 2026-specific
    tgt = TAU_JSON_2026
    tgt.write_text((ARTIFACTS / 'tau_opt.json').read_text())
    logger.info('τ* fitted on real data: F1=%.6f, J=%.6f, active=%.6f',
                optimizer.tau_f1, optimizer.tau_youden, optimizer.tau)
    logger.info('Threshold saved → %s', tgt)


# ═══════════════════════════════════════════════════════════════
# MODE eval — blind test on held-out stations
# ═══════════════════════════════════════════════════════════════

def mode_eval(args):
    """Evaluate on held-out stations using fitted artifacts."""
    logger.info('=' * 60)
    logger.info('MODE eval — BLIND TEST on held-out stations')
    logger.info('=' * 60)

    if not CAL_PKL_2026.exists() or not TAU_JSON_2026.exists():
        logger.error('2026 artifacts missing. Run --mode fit first.')
        sys.exit(1)

    config = yaml.safe_load((_HERE / 'config_ubuntu_v95.yaml').read_text())
    calibrator = PostProcessingCalibratorV95.load_artifact(CAL_PKL_2026)
    optimizer = ThresholdOptimizerV95.load(TAU_JSON_2026, config)
    logger.info('Calibrator: %s | τ* = %.6f', calibrator.method, optimizer.tau)

    samples = scan_2026_data(Path(args.data_root or DATA_ROOT), stations=BLIND_STATIONS,
                             limit=args.limit)
    if not samples:
        logger.error('No blind-test samples')
        sys.exit(1)

    model = build_model(args.device)
    logits = run_inference(model, samples, args.batch_size, args.device)

    labels = np.array([s['y_event'] for s in samples], dtype=np.int64)
    stations = np.array([s['station'] for s in samples])

    probs_raw = calibrator._softmax(logits, T=1.0)[:, 1]
    probs_cal = calibrator.transform(logits)

    tau_raw, tau_cal = 0.5, optimizer.tau
    m_raw = compute_metrics(labels, probs_raw, tau_raw)
    m_cal = compute_metrics(labels, probs_cal, tau_cal)
    auroc_invariant = (np.isnan(m_raw['auroc']) and np.isnan(m_cal['auroc'])) or \
                      abs(m_raw['auroc'] - m_cal['auroc']) < 1e-6

    # ── CLI table ─────────────────────────────────────────────
    print()
    print('=' * 78)
    print('  V9.5 BLIND-TEST AUDIT — 2026 OUT-OF-SAMPLE (5 held-out stations)')
    print('=' * 78)
    print(f'  Samples: {len(samples)} | Stations: {len(np.unique(stations))} | '
          f'Positives: {labels.sum()} ({100 * labels.mean():.2f}%)')
    print(f'  Calibrator: {calibrator.method} (T*={calibrator.T:.4f}) | τ* = {tau_cal:.6f}')
    print()
    print(f'  {"Metric":<14}{"Uncal τ=0.5":>14}{"Calibrated τ*":>16}{"Delta":>12}')
    print('  ' + '-' * 56)
    for metric in ['precision', 'recall', 'f1', 'specificity', 'far', 'auroc', 'brier', 'ece']:
        b, a = m_raw[metric], m_cal[metric]
        b_s = f'{b:.4f}' if not np.isnan(b) else '  n/a'
        a_s = f'{a:.4f}' if not np.isnan(a) else '  n/a'
        d_s = f'{a - b:+.4f}' if not (np.isnan(b) or np.isnan(a)) else '  n/a'
        print(f'  {metric:<14}{b_s:>14}{a_s:>16}{d_s:>12}')
    print('  ' + '-' * 56)
    print(f'  {"n_alerts":<14}{m_raw["n_alerts"]:>14}{m_cal["n_alerts"]:>16}')
    print(f'  {"false_neg":<14}{m_raw["fn"]:>14}{m_cal["fn"]:>16}'
          f'{m_cal["fn"] - m_raw["fn"]:>+12}')
    print(f'  AUROC rank-order invariant: {auroc_invariant}')
    print('=' * 78)

    # ── Station breakdown ──────────────────────────────────────
    station_rows = {}
    print()
    print('  STATION BREAKDOWN (blind-test stations)')
    print(f'  {"Stn":<6}{"n":>5}{"pos":>5}{"R_raw":>8}{"R_cal":>8}'
          f'{"P_cal":>8}{"FAR_raw":>9}{"FAR_cal":>9}{"F1_cal":>8}')
    for stn in BLIND_STATIONS:
        mask = stations == stn
        if mask.sum() == 0:
            continue
        s_raw = compute_metrics(labels[mask], probs_raw[mask], tau_raw)
        s_cal = compute_metrics(labels[mask], probs_cal[mask], tau_cal)
        station_rows[stn] = {
            'n_samples': int(mask.sum()), 'n_pos': int(labels[mask].sum()),
            'uncalibrated': s_raw, 'calibrated': s_cal,
            'recall_gain': round(s_cal['recall'] - s_raw['recall'], 4),
            'far_delta': round(s_cal['far'] - s_raw['far'], 4),
        }
        print(f'  {stn:<6}{mask.sum():>5}{labels[mask].sum():>5}'
              f'{s_raw["recall"]:>8.3f}{s_cal["recall"]:>8.3f}'
              f'{s_cal["precision"]:>8.3f}'
              f'{s_raw["far"]:>9.3f}{s_cal["far"]:>9.3f}'
              f'{s_cal["f1"]:>8.3f}')
    print('=' * 78)

    # ── Persist JSON ───────────────────────────────────────────
    results = {
        'dataset': str(args.data_root),
        'protocol': 'station-level split: 19 train / 5 blind-test',
        'blind_stations': BLIND_STATIONS,
        'n_samples': len(samples),
        'n_positive': int(labels.sum()),
        'positive_rate': round(float(labels.mean()), 4),
        'calibrator': {'method': calibrator.method, 'T': calibrator.T},
        'tau_raw': tau_raw, 'tau_optimal': tau_cal,
        'auroc_invariant': auroc_invariant,
        'overall': {'uncalibrated': m_raw, 'calibrated': m_cal},
        'station_breakdown': station_rows,
        'model_checkpoint': str(V95_CKPT),
    }
    with open(RESULTS_JSON, 'w') as f:
        json.dump(results, f, indent=2, default=lambda o: bool(o) if hasattr(o, '__bool__') and type(o).__name__ != 'bool' else (None if (isinstance(o, float) and np.isnan(o)) else str(o)))
    logger.info('Results → %s', RESULTS_JSON)

    # ── Plot ───────────────────────────────────────────────────
    plot_3panel(labels, probs_raw, probs_cal, tau_raw, tau_cal,
                _HERE / 'plots' / 'blind_test_2026_evaluation.png',
                calibrator.method, calibrator.T)


# ═══════════════════════════════════════════════════════════════
# Plot
# ═══════════════════════════════════════════════════════════════

def plot_3panel(labels, probs_raw, probs_cal, tau_raw, tau_cal,
                save_path, method, T):
    """3-panel figure (300 DPI, white bg)."""
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from sklearn.metrics import roc_curve, precision_recall_curve, confusion_matrix

    save_path.parent.mkdir(parents=True, exist_ok=True)
    fig = plt.figure(figsize=(16, 5.2), facecolor='white')

    # ── Panel A: ROC + PR ──────────────────────────────────────
    ax = fig.add_subplot(1, 3, 1)
    for probs, color, ls, label in [
        (probs_raw, '#EF4444', '-', 'Uncalibrated'),
        (probs_cal, '#2563EB', '--', 'Calibrated'),
    ]:
        fpr, tpr, _ = roc_curve(labels, probs)
        ax.plot(fpr, tpr, color=color, linestyle=ls, linewidth=2,
                label=f'{label} ROC')
        prec, rec, _ = precision_recall_curve(labels, probs)
        ax.plot(rec, prec, color=color, linestyle=ls, linewidth=1,
                alpha=0.4, label=f'{label} PR')
    ax.plot([0, 1], [0, 1], 'k--', alpha=0.2)
    ax.set_xlabel('FPR / Recall')
    ax.set_ylabel('TPR / Precision')
    ax.set_title('A: ROC & PR — AUROC Invariance', fontweight='bold')
    ax.legend(fontsize=8, loc='lower right')
    ax.grid(True, alpha=0.2)

    # ── Panel B: Reliability ───────────────────────────────────
    ax = fig.add_subplot(1, 3, 2)
    for probs, color, label in [
        (probs_raw, '#EF4444', 'Uncalibrated'),
        (probs_cal, '#10B981', 'Calibrated'),
    ]:
        confs, accs = [], []
        for i in range(10):
            lo, hi = i / 10, (i + 1) / 10
            in_bin = (probs > lo) & (probs <= hi)
            if in_bin.sum() == 0:
                continue
            confs.append(probs[in_bin].mean())
            accs.append(labels[in_bin].mean())
        if confs:
            ax.plot(confs, accs, 'o-', color=color, label=label,
                    linewidth=2, markersize=6)
    ax.plot([0, 1], [0, 1], 'k--', alpha=0.4, label='Perfect')
    ax.set_xlabel('Mean predicted probability')
    ax.set_ylabel('Empirical frequency')
    ax.set_title('B: Reliability on 2026 OOD Data', fontweight='bold')
    ax.legend(fontsize=8)
    ax.grid(True, alpha=0.2)
    ax.set_xlim(-0.02, 1.02)
    ax.set_ylim(-0.02, 1.02)

    # ── Panel C: Confusion side-by-side ────────────────────────
    ax = fig.add_subplot(1, 3, 3)
    cm_raw = confusion_matrix(labels, (probs_raw >= tau_raw).astype(int), labels=[0, 1])
    cm_cal = confusion_matrix(labels, (probs_cal >= tau_cal).astype(int), labels=[0, 1])
    cm_all = np.block([[cm_raw, np.zeros_like(cm_raw)],
                       [np.zeros_like(cm_cal), cm_cal]])
    im = ax.imshow(cm_all, cmap='Blues', interpolation='nearest')
    ax.set_xticks([0, 1, 2, 3])
    ax.set_yticks([0, 1, 2, 3])
    ax.set_xticklabels(['TN', 'FP', 'TN', 'FP'], fontsize=9)
    ax.set_yticklabels(['FN', 'TP', 'FN', 'TP'], fontsize=9)
    ax.axvline(1.5, color='white', linewidth=3)
    ax.axhline(1.5, color='white', linewidth=3)
    for i in range(4):
        for j in range(4):
            ax.text(j, i, str(cm_all[i, j]), ha='center', va='center',
                    fontsize=12, color='white' if cm_all[i, j] > cm_all.max() / 2 else 'black')
    ax.set_title(f'C: Confusion — Uncal(τ={tau_raw}) | Cal(τ*={tau_cal:.4f})',
                 fontweight='bold')
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)

    fig.suptitle(f'V9.5 Blind-Test — 2026 OOD | {method} (T={T:.4f})',
                 fontsize=14, fontweight='bold', y=1.02)
    fig.tight_layout()
    fig.savefig(save_path, dpi=300, bbox_inches='tight', facecolor='white')
    plt.close(fig)
    logger.info('Plot → %s', save_path)


# ═══════════════════════════════════════════════════════════════

def main():
    parser = argparse.ArgumentParser(description='V9.5 Blind-Test 2026 Audit')
    parser.add_argument('--mode', required=True, choices=['fit', 'eval'])
    parser.add_argument('--data_root', default=None,
                        help='2026 data root (default: env DATA_ROOT or D:/multi/scalogramv3/2026/scalogram)')
    parser.add_argument('--limit', type=int, default=None,
                        help='Max files per station (smoke test)')
    parser.add_argument('--batch_size', type=int, default=8)
    parser.add_argument('--device', default='cpu')
    args = parser.parse_args()

    if args.mode == 'fit':
        mode_fit(args)
    else:
        mode_eval(args)


if __name__ == '__main__':
    main()
