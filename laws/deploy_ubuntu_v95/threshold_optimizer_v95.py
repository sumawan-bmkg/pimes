#!/usr/bin/env python3
"""
threshold_optimizer_v95.py — ThresholdOptimizerV95
===================================================
Optimal decision threshold selection for calibrated probabilities.

- F1-optimal sweep via precision_recall_curve
- Youden's J via roc_curve
- 2-panel publication plot (reliability + threshold sweep)
"""

import json
import logging
from pathlib import Path
from typing import Optional, Tuple, Union

import numpy as np
from sklearn.metrics import (
    roc_curve, precision_recall_curve, f1_score,
    accuracy_score, precision_score, recall_score, confusion_matrix,
)

logger = logging.getLogger(__name__)


class ThresholdOptimizerV95:
    """Find τ* maximizing F1 or Youden's J on calibrated probs."""

    def __init__(self, config: dict):
        t_cfg = config.get('threshold', {})
        self.target_metric = t_cfg.get('target_metric', 'f1_score')
        self.default_tau = float(t_cfg.get('tau_fallback', 0.002))

        self.tau_f1: float = self.default_tau
        self.tau_youden: float = self.default_tau
        self.tau: float = self.default_tau

        self.is_fitted = False
        self.fit_info = {}

    def fit(self, probs_val: np.ndarray, labels_val: np.ndarray) -> Tuple[float, float]:
        """Compute τ*(F1) and τ*(Youden J)."""
        probs_val = np.asarray(probs_val, dtype=np.float64)
        labels_val = np.asarray(labels_val, dtype=np.int64)

        # ── F1-optimal ─────────────────────────────────────────
        precisions_pr, recalls_pr, thresholds_pr = precision_recall_curve(
            labels_val, probs_val
        )
        # Align: thresholds[n] ↔ precision[1:], recall[1:]
        with np.errstate(divide='ignore', invalid='ignore'):
            f1_scores = 2 * precisions_pr[1:] * recalls_pr[1:] / (
                precisions_pr[1:] + recalls_pr[1:] + 1e-12
            )
        best_idx = int(np.nanargmax(f1_scores))
        self.tau_f1 = float(thresholds_pr[best_idx])
        best_f1 = float(f1_scores[best_idx])

        # ── Youden's J ─────────────────────────────────────────
        fpr_roc, tpr_roc, thresholds_roc = roc_curve(labels_val, probs_val)
        j_scores = tpr_roc - fpr_roc
        best_j_idx = int(np.argmax(j_scores))
        self.tau_youden = float(thresholds_roc[best_j_idx])

        # ── Active threshold ───────────────────────────────────
        self.tau = self.tau_f1 if self.target_metric == 'f1_score' else self.tau_youden
        self.is_fitted = True

        # Metrics at active τ
        decisions = (probs_val >= self.tau).astype(np.int64)
        self.fit_info = {
            'n_val': len(labels_val),
            'n_pos': int(labels_val.sum()),
            'tau_f1': self.tau_f1,
            'tau_youden': self.tau_youden,
            'tau_active': self.tau,
            'target_metric': self.target_metric,
            'best_f1': best_f1,
            'metrics_at_tau': {
                'accuracy': float(accuracy_score(labels_val, decisions)),
                'precision': float(precision_score(labels_val, decisions, zero_division=0)),
                'recall': float(recall_score(labels_val, decisions, zero_division=0)),
                'f1': float(f1_score(labels_val, decisions, zero_division=0)),
                'confusion_matrix': confusion_matrix(labels_val, decisions).tolist(),
            },
        }
        logger.info('τ(F1)=%.6f τ(J)=%.6f active=%.6f', self.tau_f1, self.tau_youden, self.tau)
        return self.tau_f1, self.tau_youden

    def predict(self, probs: np.ndarray) -> np.ndarray:
        """Binary decisions at active τ*."""
        return (np.asarray(probs) >= self.tau).astype(np.int64)

    def predict_with_confidence(self, probs: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """(decisions, confidence) where confidence ∈ [0,1]."""
        probs = np.asarray(probs)
        decisions = (probs >= self.tau).astype(np.int64)
        dist = np.abs(probs - self.tau)
        confidence = np.clip(dist / max(self.tau, 1 - self.tau + 1e-8), 0, 1)
        return decisions, confidence

    # ── Plot ───────────────────────────────────────────────────

    def plot_calibration_and_thresholds(
        self,
        probs_before: np.ndarray,
        probs_after: np.ndarray,
        labels: np.ndarray,
        save_path: Union[str, Path],
        n_bins: int = 10,
    ):
        """
        Publication-ready 2-panel plot:
          A: Reliability diagram (pre vs post)
          B: F1 / Precision / Recall vs threshold τ
        """
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt

        probs_before = np.asarray(probs_before, dtype=np.float64)
        probs_after = np.asarray(probs_after, dtype=np.float64)
        labels = np.asarray(labels, dtype=np.int64)

        save_path = Path(save_path)
        save_path.parent.mkdir(parents=True, exist_ok=True)

        fig, axes = plt.subplots(1, 2, figsize=(14, 5))

        # ── Panel A: Reliability ───────────────────────────────
        ax = axes[0]

        def _reliability_1d(probs, color, label):
            confs, accs = [], []
            for i in range(n_bins):
                lo, hi = i / n_bins, (i + 1) / n_bins
                in_bin = (probs > lo) & (probs <= hi)
                if in_bin.sum() == 0:
                    continue
                confs.append(float(probs[in_bin].mean()))
                accs.append(float(labels[in_bin].mean()))
            if confs:
                ax.plot(confs, accs, 'o-', color=color, label=label, linewidth=2, markersize=6)

        _reliability_1d(probs_before, '#EF4444', 'Before calibration')
        _reliability_1d(probs_after, '#10B981', 'After calibration')
        ax.plot([0, 1], [0, 1], 'k--', alpha=0.3, label='Perfectly calibrated')
        ax.set_xlabel('Mean predicted probability', fontsize=12)
        ax.set_ylabel('Empirical frequency', fontsize=12)
        ax.set_title('Panel A: Reliability Diagram', fontsize=13, fontweight='bold')
        ax.legend(fontsize=10)
        ax.grid(True, alpha=0.2)
        ax.set_xlim(-0.02, 1.02)
        ax.set_ylim(-0.02, 1.02)

        # ── Panel B: Threshold sweep ───────────────────────────
        ax = axes[1]
        sweep = np.linspace(0.001, 0.999, 500)
        f1_l, prec_l, rec_l = [], [], []
        for t in sweep:
            dec = (probs_after >= t).astype(int)
            f1_l.append(float(f1_score(labels, dec, zero_division=0)))
            rec_l.append(float(recall_score(labels, dec, zero_division=0)))
            prec_l.append(float(precision_score(labels, dec, zero_division=0)))

        ax.plot(sweep, f1_l, label='F1-Score', color='#2563EB', linewidth=2)
        ax.plot(sweep, rec_l, label='Recall', color='#F59E0B', linewidth=2)
        ax.plot(sweep, prec_l, label='Precision', color='#8B5CF6', linewidth=2, linestyle='--')
        ax.axvline(self.tau_f1, color='#2563EB', linestyle=':', alpha=0.7,
                   label=f'τ*(F1)={self.tau_f1:.4f}')
        ax.axvline(self.tau_youden, color='#EF4444', linestyle=':', alpha=0.7,
                   label=f'τ*(J)={self.tau_youden:.4f}')
        ax.set_xlabel('Threshold τ', fontsize=12)
        ax.set_ylabel('Score', fontsize=12)
        ax.set_title('Panel B: Threshold Sweep', fontsize=13, fontweight='bold')
        ax.legend(fontsize=9)
        ax.grid(True, alpha=0.2)
        ax.set_xlim(-0.02, 1.02)
        ax.set_ylim(-0.02, 1.05)

        fig.suptitle('V9.5 Post-Processing Calibration Diagnostics',
                     fontsize=14, fontweight='bold')
        fig.tight_layout()
        fig.savefig(save_path, dpi=150, bbox_inches='tight')
        plt.close(fig)
        logger.info('Plot saved: %s', save_path)

    # ── Persistence ────────────────────────────────────────────

    def save(self, artifacts_dir: Union[str, Path]):
        """Save tau_opt.json."""
        artifacts_dir = Path(artifacts_dir)
        artifacts_dir.mkdir(parents=True, exist_ok=True)
        path = artifacts_dir / 'tau_opt.json'
        with open(path, 'w') as f:
            json.dump(self.fit_info, f, indent=2)
        logger.info('Saved: %s', path)
        return path

    @classmethod
    def load(cls, tau_path: Union[str, Path], config: dict) -> 'ThresholdOptimizerV95':
        with open(tau_path) as f:
            info = json.load(f)
        opt = cls(config)
        opt.tau = info.get('tau_active', opt.default_tau)
        opt.tau_f1 = info.get('tau_f1', opt.default_tau)
        opt.tau_youden = info.get('tau_youden', opt.default_tau)
        opt.fit_info = info
        opt.is_fitted = True
        return opt
