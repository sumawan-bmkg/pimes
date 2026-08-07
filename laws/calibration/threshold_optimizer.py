#!/usr/bin/env python3
"""
ThresholdOptimizer — Optimal Decision Boundary Selection
=========================================================
Given calibrated probabilities P and ground truth y, finds τ* that
maximizes F1-score or Youden's J statistic.

Literature:
  - F1 sweep:  precision_recall_curve (sklearn)
  - Youden's J: J = Sensitivity + Specificity - 1 (Youden, 1950)

Usage:
    from threshold_optimizer import ThresholdOptimizer
    opt = ThresholdOptimizer(config)
    tau_f1, tau_j = opt.fit(probs_val, labels_val)
    decisions = opt.predict(probs_test)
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


class ThresholdOptimizer:
    """
    Find optimal decision threshold τ* on calibrated probabilities.

    Two strategies:
      1. F1-optimal:  τ* = argmax_τ F1(y, 1[P ≥ τ])
      2. Youden's J: τ* = argmax_τ [TPR(τ) + (1-FPR(τ)) - 1]
    """

    def __init__(self, config: dict):
        t_cfg = config.get('threshold', {})
        self.target_metric = t_cfg.get('target_metric', 'f1_score')
        self.default_tau = float(t_cfg.get('fallback', 0.002))
        self.search_min = float(t_cfg.get('search_min', 0.0001))
        self.search_max = float(t_cfg.get('search_max', 0.999))

        self.tau_f1: float = self.default_tau
        self.tau_youden: float = self.default_tau
        self.tau: float = self.default_tau   # active threshold

        self.is_fitted = False
        self.fit_info = {}

    def fit(
        self, probs_val: np.ndarray, labels_val: np.ndarray,
    ) -> Tuple[float, float]:
        """
        Compute optimal thresholds from validation set.

        Args:
            probs_val: (N,) calibrated probabilities P(class=1)
            labels_val: (N,) binary ground truth

        Returns:
            (tau_f1, tau_youden)
        """
        probs_val = np.asarray(probs_val, dtype=np.float64)
        labels_val = np.asarray(labels_val, dtype=np.int64)

        # ── F1-optimal sweep ─────────────────────────────────
        precisions_pr, recalls_pr, thresholds_pr = precision_recall_curve(
            labels_val, probs_val
        )
        # precision_recall_curve returns (precision[n+1], recall[n+1], thresholds[n])
        # Align: drop first element of precision/recall (no threshold for that)
        with np.errstate(divide='ignore', invalid='ignore'):
            f1_scores = 2 * precisions_pr[1:] * recalls_pr[1:] / (
                precisions_pr[1:] + recalls_pr[1:] + 1e-12
            )
        best_idx = int(np.nanargmax(f1_scores))
        self.tau_f1 = float(thresholds_pr[best_idx])
        best_f1 = float(f1_scores[best_idx])
        best_prec = float(precisions_pr[best_idx])
        best_rec = float(recalls_pr[best_idx])

        # ── Youden's J sweep ─────────────────────────────────
        fpr_roc, tpr_roc, thresholds_roc = roc_curve(labels_val, probs_val)
        j_scores = tpr_roc - fpr_roc
        best_j_idx = int(np.argmax(j_scores))
        self.tau_youden = float(thresholds_roc[best_j_idx])
        best_j = float(j_scores[best_j_idx])
        best_tpr = float(tpr_roc[best_j_idx])
        best_fpr = float(fpr_roc[best_j_idx])

        # ── Select active threshold ────────────────────────────
        if self.target_metric == 'f1_score':
            self.tau = self.tau_f1
        elif self.target_metric == 'youdens_j':
            self.tau = self.tau_youden
        else:
            self.tau = self.tau_f1

        self.is_fitted = True

        # Metrics at active threshold
        decisions = (probs_val >= self.tau).astype(np.int64)
        acc = float(accuracy_score(labels_val, decisions))
        prec = float(precision_score(labels_val, decisions, zero_division=0))
        rec = float(recall_score(labels_val, decisions, zero_division=0))
        f1 = float(f1_score(labels_val, decisions, zero_division=0))
        cm = confusion_matrix(labels_val, decisions).tolist()

        self.fit_info = {
            'n_val': len(labels_val),
            'n_pos': int(labels_val.sum()),
            'tau_f1': self.tau_f1,
            'tau_youden': self.tau_youden,
            'tau_active': self.tau,
            'target_metric': self.target_metric,
            'best_f1': best_f1,
            'best_f1_precision': best_prec,
            'best_f1_recall': best_rec,
            'best_youden_j': best_j,
            'youden_tpr': best_tpr,
            'youden_fpr': best_fpr,
            'metrics_at_tau': {
                'accuracy': acc,
                'precision': prec,
                'recall': rec,
                'f1': f1,
                'confusion_matrix': cm,
            },
        }

        logger.info(
            'Threshold fitted: τ(F1)=%.6f, τ(J)=%.6f, active=%.6f, '
            'F1=%.4f, P=%.4f, R=%.4f',
            self.tau_f1, self.tau_youden, self.tau,
            best_f1, best_prec, best_rec,
        )
        return (self.tau_f1, self.tau_youden)

    def predict(self, probs: np.ndarray) -> np.ndarray:
        """
        Apply threshold: binary decisions.
        Returns (N,) int {0, 1}.
        """
        return (np.asarray(probs) >= self.tau).astype(np.int64)

    def predict_with_confidence(self, probs: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """
        Returns (decisions, confidence_scores).
        Confidence = |P - τ| normalized to [0, 1].
        """
        probs = np.asarray(probs)
        decisions = (probs >= self.tau).astype(np.int64)
        # Confidence: distance from threshold, max 1
        dist = np.abs(probs - self.tau)
        confidence = np.clip(dist / max(self.tau, 1 - self.tau + 1e-8), 0, 1)
        return decisions, confidence

    # ── Visualization ──────────────────────────────────────────

    def plot_calibration_and_thresholds(
        self,
        probs_before: np.ndarray,
        probs_after: np.ndarray,
        labels: np.ndarray,
        save_path: Union[str, Path],
        n_bins: int = 10,
    ):
        """
        Generate 2-panel diagnostic plot:
          Panel A: Reliability diagram (pre vs post calibration)
          Panel B: F1 / Recall vs threshold τ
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

        # ── Panel A: Reliability Diagram ────────────────────────
        ax = axes[0]
        bin_boundaries = np.linspace(0, 1, n_bins + 1)

        def _reliability(probs, color, label):
            confs, accs = [], []
            for i in range(n_bins):
                lo, hi = bin_boundaries[i], bin_boundaries[i + 1]
                in_bin = (probs > lo) & (probs <= hi)
                if in_bin.sum() == 0:
                    continue
                confs.append(float(probs[in_bin].mean()))
                accs.append(float((labels[in_bin] == probs.argmax() if probs.ndim == 2
                                    else labels[in_bin] == (probs[in_bin] > 0.5)).mean()))
            if confs:
                ax.plot(confs, accs, 'o-', color=color, label=label, linewidth=2, markersize=6)

        # For 1D probs (class 1 probability)
        def _reliability_1d(probs, color, label):
            confs, accs = [], []
            for i in range(n_bins):
                lo, hi = bin_boundaries[i], bin_boundaries[i + 1]
                in_bin = (probs > lo) & (probs <= hi)
                if in_bin.sum() == 0:
                    continue
                confs.append(float(probs[in_bin].mean()))
                accs.append(float(labels[in_bin].mean()))
            if confs:
                ax.plot(confs, accs, 'o-', color=color, label=label, linewidth=2, markersize=6)

        _reliability_1d(probs_before, '#EF4444', 'Before calibration')
        _reliability_1d(probs_after,  '#10B981', 'After calibration')
        ax.plot([0, 1], [0, 1], 'k--', alpha=0.3, label='Perfectly calibrated')
        ax.set_xlabel('Mean predicted probability', fontsize=12)
        ax.set_ylabel('Empirical accuracy', fontsize=12)
        ax.set_title('Panel A: Reliability Diagram', fontsize=13, fontweight='bold')
        ax.legend(fontsize=10)
        ax.grid(True, alpha=0.2)
        ax.set_xlim(-0.02, 1.02)
        ax.set_ylim(-0.02, 1.02)

        # ── Panel B: F1 / Recall vs Threshold ───────────────────
        ax = axes[1]
        thresholds_sweep = np.linspace(0.001, 0.999, 500)
        f1_list, rec_list, prec_list = [], [], []
        for t in thresholds_sweep:
            dec = (probs_after >= t).astype(int)
            f1_list.append(float(f1_score(labels, dec, zero_division=0)))
            rec_list.append(float(recall_score(labels, dec, zero_division=0)))
            prec_list.append(float(precision_score(labels, dec, zero_division=0)))

        ax.plot(thresholds_sweep, f1_list,   label='F1-Score',  color='#2563EB', linewidth=2)
        ax.plot(thresholds_sweep, rec_list,   label='Recall',    color='#F59E0B', linewidth=2)
        ax.plot(thresholds_sweep, prec_list,  label='Precision', color='#8B5CF6', linewidth=2, linestyle='--')
        ax.axvline(self.tau_f1,    color='#2563EB', linestyle=':', alpha=0.7, label=f'τ*(F1)={self.tau_f1:.4f}')
        ax.axvline(self.tau_youden, color='#EF4444', linestyle=':', alpha=0.7, label=f'τ*(J)={self.tau_youden:.4f}')
        ax.set_xlabel('Threshold τ', fontsize=12)
        ax.set_ylabel('Score', fontsize=12)
        ax.set_title('Panel B: Threshold Sweep', fontsize=13, fontweight='bold')
        ax.legend(fontsize=9)
        ax.grid(True, alpha=0.2)
        ax.set_xlim(-0.02, 1.02)
        ax.set_ylim(-0.02, 1.05)

        fig.suptitle('V9.5 Post-Processing Calibration Diagnostics', fontsize=14, fontweight='bold')
        fig.tight_layout()
        fig.savefig(save_path, dpi=150, bbox_inches='tight')
        plt.close(fig)
        logger.info('Diagnostic plot saved: %s', save_path)

    # ── Persistence ────────────────────────────────────────────

    def save(self, artifacts_dir: Union[str, Path]):
        """Save tau_opt.json to artifacts directory."""
        artifacts_dir = Path(artifacts_dir)
        artifacts_dir.mkdir(parents=True, exist_ok=True)
        tau_path = artifacts_dir / 'tau_opt.json'
        with open(tau_path, 'w') as f:
            json.dump(self.fit_info, f, indent=2)
        logger.info('Threshold config saved: %s', tau_path)
        return tau_path

    @classmethod
    def load(cls, tau_path: Union[str, Path], config: dict) -> 'ThresholdOptimizer':
        """Load threshold optimizer from tau_opt.json."""
        with open(tau_path) as f:
            info = json.load(f)
        opt = cls(config)
        opt.tau = info.get('tau_active', opt.default_tau)
        opt.tau_f1 = info.get('tau_f1', opt.default_tau)
        opt.tau_youden = info.get('tau_youden', opt.default_tau)
        opt.fit_info = info
        opt.is_fitted = True
        return opt
