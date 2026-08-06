#!/usr/bin/env python3
"""
PostProcessingCalibrator — V9.5 Probability Calibration Module
===============================================================
Implements three literature-standard calibration methods on frozen
model logits (NO retraining, weights 100% frozen):

1. Temperature Scaling        — Guo et al. (2017)
   Single scalar T optimized via NLL on validation set.
   P = softmax(z / T)

2. Platt Scaling              — Platt (1999)
   1D logistic regression mapping raw logits → posterior.

3. Isotonic Regression        — Zadrozny & Elkan (2002)
   Non-parametric piecewise-linear calibration (n_val >= 1000).

4. Hybrid                     — T-scaling followed by residual
   isotonic/platt fit (recommended for extreme shrinkage).

Usage:
    from calibrator import PostProcessingCalibrator
    cal = PostProcessingCalibrator(config)
    cal.fit(logits_val, labels_val)
    probs = cal.calibrate(logits_test)
    cal.save(artifacts_dir)
"""

import json
import logging
from pathlib import Path
from typing import Optional, Tuple, Union

import numpy as np
import torch
import torch.nn.functional as F
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression

logger = logging.getLogger(__name__)


class PostProcessingCalibrator:
    """
    Frozen-model probability calibrator.

    Supported methods:
        temperature_scaling | platt | isotonic | hybrid

    All methods operate on the logits output space — model weights
    are NEVER modified.
    """

    def __init__(self, config: dict, method: Optional[str] = None):
        self.config = config
        self.method = method or config.get('method', 'hybrid')

        # Temperature parameters
        temp_cfg = config.get('temperature', {})
        self.T = float(temp_cfg.get('initial', 0.25))
        self.T_bounds = tuple(temp_cfg.get('bounds', [0.05, 0.8]))

        # Platt params
        platt_cfg = config.get('platt', {})
        self._platt_model: Optional[LogisticRegression] = None

        # Isotonic params
        iso_cfg = config.get('isotonic', {})
        self._isotonic_model: Optional[IsotonicRegression] = None

        # Fit metadata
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

        self._validate_method()

    # ── Validation ─────────────────────────────────────────────

    def _validate_method(self):
        valid = {'temperature_scaling', 'platt', 'isotonic', 'hybrid'}
        if self.method not in valid:
            raise ValueError(
                f"Unknown calibration method '{self.method}'. "
                f"Choose from {sorted(valid)}"
            )

    # ── Public API ─────────────────────────────────────────────

    def fit(self, logits_val: np.ndarray, labels_val: np.ndarray) -> dict:
        """
        Fit calibration on validation set.

        Args:
            logits_val: (N, 2) raw model logits for class 0/1
            labels_val: (N,) binary ground truth {0, 1}

        Returns:
            fit_info dict
        """
        logits_val = self._as_float32(logits_val)
        labels_val = self._as_float32(labels_val).astype(np.int64)

        if logits_val.ndim == 1:
            # Single-logit format → convert to 2-class
            logits_val = np.stack([-logits_val, logits_val], axis=1)

        self._check_shapes(logits_val, labels_val)
        self.fit_info['n_val'] = len(labels_val)

        # Baseline NLL / ECE (raw softmax, T=1)
        raw_probs = self._softmax(logits_val, T=1.0)
        self.fit_info['nll_before'] = self._nll(raw_probs, labels_val)
        self.fit_info['ece_before'] = self._ece(raw_probs, labels_val)

        if self.method in ('temperature_scaling', 'hybrid'):
            self.T = self.fit_temperature(logits_val, labels_val)

        if self.method == 'platt':
            self._fit_platt(logits_val, labels_val)

        elif self.method == 'isotonic':
            self._fit_isotonic(logits_val, labels_val)

        elif self.method == 'hybrid':
            # After T-scaling, fit residual mapping
            t_probs = self._softmax(logits_val, T=self.T)[:, 0]  # class 0 = event
            self._fit_platt_1d(t_probs, labels_val)

        self.is_fitted = True

        # Post-fit NLL / ECE
        cal_probs = self.calibrate(logits_val)
        self.fit_info['nll_after'] = self._nll(cal_probs, labels_val)
        self.fit_info['ece_after'] = self._ece(cal_probs, labels_val)
        self.fit_info['temperature'] = self.T

        logger.info(
            'Calibrator fitted [%s]: NLL %.4f→%.4f, ECE %.4f→%.4f, T=%.4f',
            self.method,
            self.fit_info['nll_before'], self.fit_info['nll_after'],
            self.fit_info['ece_before'], self.fit_info['ece_after'],
            self.T,
        )
        return dict(self.fit_info)

    def calibrate(self, logits: np.ndarray) -> np.ndarray:
        """
        Apply fitted calibration to raw logits.

        Args:
            logits: (N, 2) or (N,) raw logits

        Returns:
            (N,) calibrated P(class=1) in [0, 1]
        """
        if not self.is_fitted:
            raise RuntimeError('Calibrator not fitted. Call fit() first.')

        logits = self._as_float32(logits)
        if logits.ndim == 1:
            logits = np.stack([-logits, logits], axis=1)
        self._check_shapes(logits)

        if self.method == 'temperature_scaling':
            return self._softmax(logits, T=self.T)[:, 0]  # class 0 = event

        if self.method == 'platt':
            if self._platt_model is None:
                raise RuntimeError('Platt model not fitted.')
            return self._platt_model.predict_proba(logits)[:, 1]

        if self.method == 'isotonic':
            if self._isotonic_model is None:
                raise RuntimeError('Isotonic model not fitted.')
            base = self._softmax(logits, T=self.T)[:, 0]  # class 0 = event
            return self._isotonic_model.predict(base)

        if self.method == 'hybrid':
            if self._platt_model is None:
                raise RuntimeError('Hybrid residual model not fitted.')
            base = self._softmax(logits, T=self.T)[:, 0]  # class 0 = event
            return self._platt_model.predict_proba(base.reshape(-1, 1))[:, 1]

        raise ValueError(f'Unknown method: {self.method}')

    def apply_temperature_scaling(
        self, logits: np.ndarray, T: Optional[float] = None
    ) -> np.ndarray:
        """Static helper: P = softmax(z / T)."""
        T = T if T is not None else self.T
        logits = self._as_float32(logits)
        if logits.ndim == 1:
            logits = np.stack([-logits, logits], axis=1)
        return self._softmax(logits, T=T)[:, 0]  # class 0 = event

    # ── Method 1: Temperature Scaling (Guo et al., 2017) ──────

    def fit_temperature(
        self, logits_val: np.ndarray, labels_val: np.ndarray,
        init_T: Optional[float] = None,
    ) -> float:
        """
        Find optimal temperature T* by minimizing NLL on validation set.

        Uses L-BFGS (or grid search fallback) bounded to [T_low, T_high].

        Args:
            logits_val: (N, 2)
            labels_val: (N,)

        Returns:
            optimal T
        """
        init_T = init_T if init_T is not None else self.T
        T_low, T_high = self.T_bounds

        logits_t = torch.from_numpy(logits_val)
        labels_t = torch.from_numpy(labels_val)

        def nll_at(T: float) -> float:
            probs = F.softmax(logits_t / T, dim=1)
            return float(F.nll_loss(torch.log(probs.clamp_min(1e-12)), labels_t))

        # Grid search to find good init (robust vs local minima)
        grid = np.linspace(T_low, T_high, 101)
        nlls = [nll_at(float(t)) for t in grid]
        best_idx = int(np.argmin(nlls))
        best_T = float(grid[best_idx])

        # Refine with L-BFGS (unconstrained; clip to bounds after)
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

        T_opt = float(T_param.detach().clamp(T_low, T_high))
        self.T = T_opt
        logger.info('Temperature scaling: T* = %.4f (bounds [%.2f, %.2f])',
                    T_opt, T_low, T_high)
        return T_opt

    # ── Method 2: Platt Scaling (Platt, 1999) ──────────────────

    def _fit_platt(self, logits_val: np.ndarray, labels_val: np.ndarray):
        """Fit 2-class logistic regression on raw logits."""
        C = self.config.get('platt', {}).get('C', 1e5)
        solver = self.config.get('platt', {}).get('solver', 'lbfgs')
        max_iter = self.config.get('platt', {}).get('max_iter', 10000)

        self._platt_model = LogisticRegression(
            C=C, solver=solver, max_iter=max_iter
        )
        self._platt_model.fit(logits_val, labels_val)
        logger.info('Platt scaling fitted (C=%.0e)', C)

    def _fit_platt_1d(self, t_probs: np.ndarray, labels_val: np.ndarray):
        """Fit residual logistic regression on T-scaled probabilities."""
        C = self.config.get('platt', {}).get('C', 1e5)
        self._platt_model = LogisticRegression(C=C, solver='lbfgs', max_iter=10000)
        self._platt_model.fit(t_probs.reshape(-1, 1), labels_val)
        logger.info('Hybrid residual (Platt-on-T-probs) fitted')

    # ── Method 3: Isotonic Regression (Zadrozny & Elkan, 2002)

    def _fit_isotonic(self, logits_val: np.ndarray, labels_val: np.ndarray):
        """Fit isotonic regression on raw softmax scores."""
        min_samples = self.config.get('isotonic', {}).get('min_samples', 1000)
        n = len(labels_val)
        if n < min_samples:
            logger.warning(
                'Isotonic requires >= %d val samples (got %d). '
                'Falling back to T-scaling only.',
                min_samples, n,
            )
            self.method = 'temperature_scaling'
            return

        base = self._softmax(logits_val, T=self.T)[:, 0]  # class 0 = event
        self._isotonic_model = IsotonicRegression(out_of_bounds='clip')
        self._isotonic_model.fit(base, labels_val)
        logger.info('Isotonic regression fitted on %d samples', n)

    # ── Utilities ──────────────────────────────────────────────

    @staticmethod
    def _softmax(logits: np.ndarray, T: float = 1.0) -> np.ndarray:
        """Numerically stable softmax."""
        z = np.asarray(logits, dtype=np.float64) / T
        z = z - z.max(axis=1, keepdims=True)
        exp = np.exp(z)
        return exp / exp.sum(axis=1, keepdims=True)

    @staticmethod
    def _nll(probs: np.ndarray, labels: np.ndarray) -> float:
        """Negative log-likelihood of predicted class probability."""
        if probs.ndim == 1:
            probs = np.stack([1 - probs, probs], axis=1)
        p_true = probs[np.arange(len(labels)), labels]
        return float(-np.mean(np.log(np.clip(p_true, 1e-12, 1.0))))

    @staticmethod
    def _ece(probs: np.ndarray, labels: np.ndarray, n_bins: int = 10) -> float:
        """Expected Calibration Error (Guo et al., 2017)."""
        if probs.ndim == 1:
            probs = np.stack([1 - probs, probs], axis=1)
        conf = probs.max(axis=1)
        pred = probs.argmax(axis=1)
        acc = (pred == labels).astype(np.float64)

        bin_boundaries = np.linspace(0, 1, n_bins + 1)
        ece = 0.0
        n = len(labels)
        for i in range(n_bins):
            lo, hi = bin_boundaries[i], bin_boundaries[i + 1]
            in_bin = (conf > lo) & (conf <= hi)
            if in_bin.sum() == 0:
                continue
            bin_acc = acc[in_bin].mean()
            bin_conf = conf[in_bin].mean()
            ece += (in_bin.sum() / n) * abs(bin_acc - bin_conf)
        return float(ece)

    @staticmethod
    def _as_float32(arr: np.ndarray) -> np.ndarray:
        return np.asarray(arr, dtype=np.float32)

    @staticmethod
    def _check_shapes(logits: np.ndarray, labels: Optional[np.ndarray] = None):
        if logits.ndim != 2 or logits.shape[1] != 2:
            raise ValueError(f'Expected logits (N, 2), got {logits.shape}')
        if labels is not None:
            if labels.ndim != 1 or len(labels) != len(logits):
                raise ValueError(
                    f'Labels shape {labels.shape} != logits {logits.shape}'
                )

    # ── Persistence ────────────────────────────────────────────

    def save(self, artifacts_dir: Union[str, Path], name: str = 'calibrator_v95'):
        """Persist calibrator to disk (pickle + metadata JSON)."""
        import pickle
        artifacts_dir = Path(artifacts_dir)
        artifacts_dir.mkdir(parents=True, exist_ok=True)

        pkl_path = artifacts_dir / f'{name}.pkl'
        with open(pkl_path, 'wb') as f:
            pickle.dump(self, f)

        meta_path = artifacts_dir / f'{name}_meta.json'
        with open(meta_path, 'w') as f:
            json.dump(self.fit_info, f, indent=2)

        logger.info('Calibrator saved: %s (+ meta)', pkl_path)
        return pkl_path

    @classmethod
    def load(cls, pkl_path: Union[str, Path]) -> 'PostProcessingCalibrator':
        """Load calibrator from pickle."""
        import pickle
        with open(pkl_path, 'rb') as f:
            return pickle.load(f)

    def __repr__(self):
        return (
            f'PostProcessingCalibrator(method={self.method}, T={self.T:.4f}, '
            f'fitted={self.is_fitted})'
        )
