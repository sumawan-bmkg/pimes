#!/usr/bin/env python3
"""
calibrator_v95.py — PostProcessingCalibratorV95
================================================
Post-processing probability calibration for frozen Model V9.5.
ZERO RETRAINING: model weights are never modified.

Methods:
  1. Temperature Scaling — Guo et al. (2017), P = softmax(z / T)
  2. Platt Scaling       — Platt (1999), 1D logistic regression
  3. Isotonic Regression — Zadrozny & Elkan (2002)
  4. Hybrid              — T-scaling → residual Platt

API:
    cal = PostProcessingCalibratorV95(config)
    cal.fit(logits_val, labels_val)
    probs = cal.transform(logits)
    cal.save_artifact(path)
"""

import json
import logging
from pathlib import Path
from typing import Optional, Union

import numpy as np
import torch
import torch.nn.functional as F
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression

logger = logging.getLogger(__name__)


class PostProcessingCalibratorV95:
    """Frozen-model calibrator. All methods operate on logits only."""

    def __init__(self, config: dict, method: Optional[str] = None):
        self.config = config
        self.method = method or config.get('method', 'hybrid')

        temp_cfg = config.get('temperature', {})
        self.T = float(temp_cfg.get('initial', 0.25))
        self.T_bounds = tuple(temp_cfg.get('bounds', [0.05, 0.8]))

        self._platt_model: Optional[LogisticRegression] = None
        self._isotonic_model: Optional[IsotonicRegression] = None

        self.is_fitted = False
        self.fit_info = {
            'method': self.method,
            'temperature': self.T,
            'n_val': 0,
            'nll_before': None,
            'nll_after': None,
            'ece_before': None,
            'ece_after': None,
        }

        valid = {'temperature_scaling', 'platt', 'isotonic', 'hybrid'}
        if self.method not in valid:
            raise ValueError(f"Unknown method '{self.method}'. Choose {sorted(valid)}")

    # ── Public API ─────────────────────────────────────────────

    def fit(self, logits_val: np.ndarray, labels_val: np.ndarray) -> dict:
        """Fit calibration on validation set."""
        logits_val, labels_val = self._normalize_inputs(logits_val, labels_val)
        self.fit_info['n_val'] = len(labels_val)

        raw_probs = self._softmax(logits_val, T=1.0)
        self.fit_info['nll_before'] = self._nll(raw_probs, labels_val)
        self.fit_info['ece_before'] = self._ece(raw_probs, labels_val)

        if self.method in ('temperature_scaling', 'hybrid'):
            self.T = self.fit_temperature(logits_val, labels_val)

        # Single-class guard: Platt/isotonic need both classes.
        # Fall back to temperature-only scaling (still monotone, valid).
        n_classes = len(np.unique(labels_val))
        if n_classes < 2:
            logger.warning(
                'Validation set has %d class(es) — Platt/isotonic skipped, '
                'temperature-only calibration used (T=%.4f)',
                n_classes, self.T,
            )
            self.method = 'temperature_scaling'
        elif self.method == 'platt':
            self._fit_platt(logits_val, labels_val)
        elif self.method == 'isotonic':
            self._fit_isotonic(logits_val, labels_val)
        elif self.method == 'hybrid':
            t_probs = self._softmax(logits_val, T=self.T)[:, 1]
            self._fit_platt_1d(t_probs, labels_val)

        self.is_fitted = True

        cal_probs = self.transform(logits_val)
        self.fit_info['nll_after'] = self._nll(cal_probs, labels_val)
        self.fit_info['ece_after'] = self._ece(cal_probs, labels_val)
        self.fit_info['temperature'] = self.T

        logger.info(
            'Fitted [%s]: NLL %.4f→%.4f ECE %.4f→%.4f T=%.4f',
            self.method,
            self.fit_info['nll_before'], self.fit_info['nll_after'],
            self.fit_info['ece_before'], self.fit_info['ece_after'],
            self.T,
        )
        return dict(self.fit_info)

    def transform(self, logits: np.ndarray) -> np.ndarray:
        """Apply fitted calibration. Returns P(class=1) in [0,1]."""
        if not self.is_fitted:
            raise RuntimeError('Not fitted. Call fit() first.')

        logits = np.asarray(logits, dtype=np.float32)
        if logits.ndim == 1:
            logits = np.stack([-logits, logits], axis=1)
        self._check_shapes(logits)

        if self.method == 'temperature_scaling':
            return self._softmax(logits, T=self.T)[:, 1]

        if self.method == 'platt':
            return self._platt_model.predict_proba(logits)[:, 1]

        if self.method == 'isotonic':
            base = self._softmax(logits, T=self.T)[:, 1]
            return self._isotonic_model.predict(base)

        if self.method == 'hybrid':
            base = self._softmax(logits, T=self.T)[:, 1]
            return self._platt_model.predict_proba(base.reshape(-1, 1))[:, 1]

        raise ValueError(f'Unknown method: {self.method}')

    # ── Temperature Scaling (Guo et al., 2017) ──────────────────

    def fit_temperature(
        self, logits_val: np.ndarray, labels_val: np.ndarray,
        init_T: Optional[float] = None,
    ) -> float:
        """Grid search + L-BFGS refinement for optimal T*."""
        init_T = init_T or self.T
        T_low, T_high = self.T_bounds

        logits_t = torch.from_numpy(logits_val)
        labels_t = torch.from_numpy(labels_val)

        def nll_at(T: float) -> float:
            probs = F.softmax(logits_t / T, dim=1)
            return float(F.nll_loss(torch.log(probs.clamp_min(1e-12)), labels_t))

        # Grid search init
        grid = np.linspace(T_low, T_high, 101)
        best_T = float(grid[int(np.argmin([nll_at(float(t)) for t in grid]))])

        # L-BFGS refinement
        T_param = torch.tensor(best_T, requires_grad=True, dtype=torch.float32)
        optimizer = torch.optim.LBFGS(
            [T_param], lr=0.1, max_iter=200, line_search_fn='strong_wolfe'
        )

        def closure():
            optimizer.zero_grad()
            probs = F.softmax(logits_t / T_param, dim=1)
            loss = F.nll_loss(torch.log(probs.clamp_min(1e-12)), labels_t)
            loss.backward()
            return loss

        optimizer.step(closure)
        self.T = float(T_param.detach().clamp(T_low, T_high))
        logger.info('Temperature T* = %.4f (bounds [%.2f, %.2f])', self.T, T_low, T_high)
        return self.T

    # ── Platt (1999) ───────────────────────────────────────────

    def _fit_platt(self, logits_val: np.ndarray, labels_val: np.ndarray):
        C = self.config.get('platt', {}).get('C', 1e5)
        self._platt_model = LogisticRegression(C=C, solver='lbfgs', max_iter=10000)
        self._platt_model.fit(logits_val, labels_val)
        logger.info('Platt fitted (C=%.0e)', C)

    def _fit_platt_1d(self, t_probs: np.ndarray, labels_val: np.ndarray):
        if len(np.unique(labels_val)) < 2:
            raise ValueError('Platt needs both classes in labels')
        C = self.config.get('platt', {}).get('C', 1e5)
        self._platt_model = LogisticRegression(C=C, solver='lbfgs', max_iter=10000)
        self._platt_model.fit(t_probs.reshape(-1, 1), labels_val)
        logger.info('Hybrid residual (Platt-on-T-probs) fitted')

    # ── Isotonic (Zadrozny & Elkan, 2002) ──────────────────────

    def _fit_isotonic(self, logits_val: np.ndarray, labels_val: np.ndarray):
        min_samples = self.config.get('isotonic', {}).get('min_samples', 500)
        if len(labels_val) < min_samples:
            logger.warning('n=%d < min_samples=%d → fallback T-scaling', len(labels_val), min_samples)
            self.method = 'temperature_scaling'
            return
        base = self._softmax(logits_val, T=self.T)[:, 1]
        self._isotonic_model = IsotonicRegression(out_of_bounds='clip')
        self._isotonic_model.fit(base, labels_val)
        logger.info('Isotonic fitted on %d samples', len(labels_val))

    # ── Utilities ──────────────────────────────────────────────

    @staticmethod
    def _normalize_inputs(logits, labels):
        logits = np.asarray(logits, dtype=np.float32)
        labels = np.asarray(labels, dtype=np.int64)
        if logits.ndim == 1:
            logits = np.stack([-logits, logits], axis=1)
        if logits.ndim != 2 or logits.shape[1] != 2:
            raise ValueError(f'Expected logits (N,2), got {logits.shape}')
        if len(labels) != len(logits):
            raise ValueError(f'Labels {len(labels)} != logits {len(logits)}')
        return logits, labels

    @staticmethod
    def _check_shapes(logits):
        if logits.ndim != 2 or logits.shape[1] != 2:
            raise ValueError(f'Expected logits (N,2), got {logits.shape}')

    @staticmethod
    def _softmax(logits: np.ndarray, T: float = 1.0) -> np.ndarray:
        z = np.asarray(logits, dtype=np.float64) / T
        z = z - z.max(axis=1, keepdims=True)
        exp = np.exp(z)
        return exp / exp.sum(axis=1, keepdims=True)

    @staticmethod
    def _nll(probs: np.ndarray, labels: np.ndarray) -> float:
        if probs.ndim == 1:
            probs = np.stack([1 - probs, probs], axis=1)
        p_true = probs[np.arange(len(labels)), labels]
        return float(-np.mean(np.log(np.clip(p_true, 1e-12, 1.0))))

    @staticmethod
    def _ece(probs: np.ndarray, labels: np.ndarray, n_bins: int = 10) -> float:
        if probs.ndim == 1:
            probs = np.stack([1 - probs, probs], axis=1)
        conf = probs.max(axis=1)
        pred = probs.argmax(axis=1)
        acc = (pred == labels).astype(np.float64)
        ece = 0.0
        for i in range(n_bins):
            lo, hi = i / n_bins, (i + 1) / n_bins
            in_bin = (conf > lo) & (conf <= hi)
            if in_bin.sum() == 0:
                continue
            ece += (in_bin.sum() / len(labels)) * abs(acc[in_bin].mean() - conf[in_bin].mean())
        return float(ece)

    # ── Persistence ────────────────────────────────────────────

    def save_artifact(self, path: Union[str, Path]):
        """Persist calibrator to pickle + meta JSON."""
        import pickle
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, 'wb') as f:
            pickle.dump(self, f)
        meta_path = path.with_suffix('.meta.json')
        with open(meta_path, 'w') as f:
            json.dump(self.fit_info, f, indent=2)
        logger.info('Saved: %s (+ meta)', path)
        return path

    @classmethod
    def load_artifact(cls, path: Union[str, Path]) -> 'PostProcessingCalibratorV95':
        import pickle
        with open(path, 'rb') as f:
            return pickle.load(f)

    def __repr__(self):
        return (f'PostProcessingCalibratorV95(method={self.method}, '
                f'T={self.T:.4f}, fitted={self.is_fitted})')
