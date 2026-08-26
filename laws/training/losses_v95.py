#!/usr/bin/env python3
"""
V9.5 Loss Functions — Multi-task objectives for detection head recovery.
=========================================================================
- FocalLoss: for imbalanced detection (γ=2, pos_weight=5)
- MagnitudeCrossEntropy: 5-class weighted CE
- CircularMSELoss: azimuth sin/cos → circular error
- MultiTaskLoss: weighted sum with optional learnable task weights
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import math


class FocalLoss(nn.Module):
    """
    Focal Loss for extreme class imbalance (>99.8% negative).
    FL(p_t) = -α_t (1-p_t)^γ log(p_t)

    Detection head: 2-class with ~0.2% positive.
    """

    def __init__(self, gamma: float = 2.0, alpha: float = 0.75, reduction: str = 'mean'):
        """
        Args:
            gamma: focusing parameter (higher = more focus on hard examples)
            alpha: class weight for positive class (not weight for negative = 1-alpha)
        """
        super().__init__()
        self.gamma = gamma
        self.alpha = alpha
        self.reduction = reduction

    def forward(self, logits: torch.Tensor, targets: torch.Tensor) -> torch.Tensor:
        """
        Args:
            logits: (B, 2) raw logits
            targets: (B,) long tensor, 0 or 1

        Returns:
            scalar loss
        """
        ce_loss = F.cross_entropy(logits, targets, reduction='none')
        pt = torch.exp(-ce_loss)  # probability of true class
        focal_weight = (1 - pt) ** self.gamma

        # Alpha: higher weight for positive class
        alpha_t = torch.where(targets == 1, self.alpha, 1.0 - self.alpha)

        loss = alpha_t * focal_weight * ce_loss

        if self.reduction == 'mean':
            return loss.mean()
        elif self.reduction == 'sum':
            return loss.sum()
        return loss


class FocalLossBinary(nn.Module):
    """
    Binary focal loss variant — operates on single logit.
    For detection: single output → sigmoid.
    """

    def __init__(self, gamma: float = 2.0, pos_weight: float = 5.0, reduction: str = 'mean'):
        super().__init__()
        self.gamma = gamma
        self.pos_weight = pos_weight
        self.reduction = reduction

    def forward(self, logits: torch.Tensor, targets: torch.Tensor) -> torch.Tensor:
        """
        Args:
            logits: (B, 1) raw logit
            targets: (B,) float, 0 or 1
        """
        bce = F.binary_cross_entropy_with_logits(
            logits.view(-1), targets.float().view(-1), reduction='none'
        )
        pt = torch.exp(-bce)  # p_t = sigmoid(logit) if target=1 else 1-sigmoid(logit)
        focal = (1 - pt) ** self.gamma

        # Positive class weighting
        weights = torch.where(targets > 0.5, self.pos_weight, 1.0)
        loss = weights * focal * bce

        if self.reduction == 'mean':
            return loss.mean()
        elif self.reduction == 'sum':
            return loss.sum()
        return loss


class FocalLossBCE(nn.Module):
    """
    Focal loss on raw binary logits (Lin et al., 2017).
    FL(p_t) = -alpha_t * (1 - p_t)^gamma * log(p_t)

    Numerically stable: computed from raw logits via
    F.binary_cross_entropy_with_logits, no separate sigmoid.
    """

    def __init__(self, gamma: float = 2.0, alpha: float = 0.25, reduction: str = 'mean'):
        """
        Args:
            gamma: focusing parameter (higher = down-weight easy examples more)
            alpha: class weight for positive class; negative gets (1 - alpha)
            reduction: 'mean' | 'sum' | 'none'
        """
        super().__init__()
        self.gamma = gamma
        self.alpha = alpha
        self.reduction = reduction

    def forward(self, logits: torch.Tensor, targets: torch.Tensor) -> torch.Tensor:
        """
        Args:
            logits: (B,) or (B, 1) raw logits
            targets: (B,) float or long, 0 or 1

        Returns:
            scalar loss
        """
        logits = logits.view(-1)
        targets = targets.float().view(-1)

        bce = F.binary_cross_entropy_with_logits(logits, targets, reduction='none')
        pt = torch.exp(-bce)  # p_t: prob of true class
        focal_weight = (1.0 - pt) ** self.gamma

        alpha_t = torch.where(targets > 0.5, self.alpha, 1.0 - self.alpha)
        loss = alpha_t * focal_weight * bce

        if self.reduction == 'mean':
            return loss.mean()
        elif self.reduction == 'sum':
            return loss.sum()
        return loss


class ClassBalancedLoss(nn.Module):
    """
    Class-Balanced Loss (Cui et al., 2019) wrapping focal BCE.

    Effective number of samples: E_n = (1 - beta^n) / (1 - beta)
    Class weight: w_c proportional to 1 / E_n.

    Compensates for data overlap between samples of the same class;
    minority class gets higher weight via smaller effective count.
    """

    def __init__(self, samples_per_class, beta: float = 0.9999, gamma: float = 2.0,
                 reduction: str = 'mean'):
        """
        Args:
            samples_per_class: [n_neg, n_pos] raw class counts
            beta: hyperparameter, 0..1 (default 0.9999 per paper)
            gamma: focal focusing parameter
            reduction: 'mean' | 'sum' | 'none'
        """
        super().__init__()
        self.gamma = gamma
        self.reduction = reduction
        self.register_buffer('class_weights', self._cb_weights(samples_per_class, beta))

    @staticmethod
    def _cb_weights(samples_per_class, beta: float) -> torch.Tensor:
        n = torch.as_tensor(samples_per_class, dtype=torch.float32)
        eff = (1.0 - beta ** n) / (1.0 - beta + 1e-8)  # E_n
        w = 1.0 / (eff + 1e-8)
        return w / w.max()  # normalize so minority weight = 1

    def forward(self, logits: torch.Tensor, targets: torch.Tensor) -> torch.Tensor:
        """
        Args:
            logits: (B,) or (B, 1) raw logits
            targets: (B,) float or long, 0 or 1

        Returns:
            scalar loss
        """
        logits = logits.view(-1)
        targets = targets.float().view(-1)

        bce = F.binary_cross_entropy_with_logits(logits, targets, reduction='none')
        pt = torch.exp(-bce)
        focal_weight = (1.0 - pt) ** self.gamma

        w = self.class_weights.to(logits.device)[targets.long()]
        loss = w * focal_weight * bce

        if self.reduction == 'mean':
            return loss.mean()
        elif self.reduction == 'sum':
            return loss.sum()
        return loss


class MagnitudeCrossEntropy(nn.Module):
    """
    5-class magnitude CE with class weights inversely proportional to frequency.

    Classes: 0 (M<4.0), 1 (4.0-4.5), 2 (4.5-5.0), 3 (5.0-5.5), 4 (5.5+)
    Only computed for labeled samples (target >= 0).
    """

    def __init__(self, class_weights: list = None, reduction: str = 'mean'):
        super().__init__()
        if class_weights is not None:
            self.register_buffer('class_weights', torch.tensor(class_weights, dtype=torch.float32))
        else:
            self.class_weights = None
        self.reduction = reduction
        self.ce = nn.CrossEntropyLoss(weight=None, reduction='none')

    def forward(self, logits: torch.Tensor, targets: torch.Tensor, mask: torch.Tensor = None) -> torch.Tensor:
        """
        Args:
            logits: (B, 5) magnitude logits
            targets: (B,) long (0-4). Use -1 for masked/unlabeled.
            mask: optional (B,) bool mask of valid targets

        Returns:
            scalar loss (only over valid targets)
        """
        if mask is None:
            mask = targets >= 0

        if mask.sum() == 0:
            return torch.tensor(0.0, device=logits.device, requires_grad=True)

        num_classes = logits.shape[-1]
        loss = self.ce(logits, targets.clamp(min=0, max=num_classes - 1))

        # Apply class weights if specified
        if self.class_weights is not None:
            w = self.class_weights.to(logits.device)[targets.clamp(min=0)]
            loss = loss * w

        loss = loss * mask.float()

        if self.reduction == 'mean':
            return loss.sum() / (mask.sum() + 1e-8)
        return loss.sum()


class CircularMSELoss(nn.Module):
    """
    Azimuth loss based on sin/cos output.

    Output: (sin, cos) unit vector
    Target:  (sin_gt, cos_gt)

    Loss: 1 - cos(θ_pred - θ_gt) = 0.5 * ||u_pred - u_gt||²
    Range: [0, 2] where 0 = perfect, 2 = opposite direction
    """

    def __init__(self, reduction: str = 'mean'):
        super().__init__()
        self.reduction = reduction

    def forward(self, pred: torch.Tensor, target: torch.Tensor, mask: torch.Tensor = None) -> torch.Tensor:
        """
        Args:
            pred: (B, 2) sin/cos predicted unit vector
            target: (B, 2) sin/cos ground truth unit vector
            mask: optional (B,) bool mask

        Returns:
            scalar loss in [0, 1] (normalized so 0=perfect, 1=orthogonal)
        """
        # Cosine similarity
        cos_sim = (pred * target).sum(dim=1)  # (B,)
        # Loss = 0.5 * (1 - cos_sim) = 1 - cos(Δθ) in [0, 1]
        loss = 0.5 * (1.0 - cos_sim.clamp(-1.0, 1.0))

        if mask is not None:
            loss = loss * mask.float()
            if mask.sum() == 0:
                return torch.tensor(0.0, device=pred.device, requires_grad=True)
            if self.reduction == 'mean':
                return loss.sum() / (mask.sum() + 1e-8)

        if self.reduction == 'mean':
            return loss.mean()
        return loss.sum()

    def angular_error_deg(self, pred: torch.Tensor, target: torch.Tensor) -> torch.Tensor:
        """Compute angular error in degrees (for monitoring)."""
        cos_sim = (pred * target).sum(dim=1).clamp(-1.0, 1.0)
        angle_rad = torch.acos(cos_sim)
        return torch.rad2deg(angle_rad)


class VonMisesNLL(nn.Module):
    """
    Von Mises negative log-likelihood for azimuth prediction.
    Alternative to CircularMSE — probabilistic.

    Output: (sin, cos) * concentration κ
    """

    def __init__(self, reduction: str = 'mean'):
        super().__init__()
        self.reduction = reduction

    def forward(self, pred: torch.Tensor, target: torch.Tensor, mask: torch.Tensor = None) -> torch.Tensor:
        """
        Args:
            pred: (B, 2) predicted mean direction (unit vector, NOT scaled)
            target: (B, 2) ground truth unit vector

        NLL = -log( I0(κ) ) + κ * (1 - cos(Δθ))   [approx for κ>0]
        Simplified: κ = exp(log_κ), NLL ≈ -log_κ + 0.5 * κ * ||u_pred - u_gt||²
        """
        # Assume pred[:, :2] is mean direction, #2 is log_kappa
        mu = pred[:, :2]
        log_kappa = pred[:, 2] if pred.shape[1] >= 3 else torch.zeros_like(pred[:, 0])
        kappa = torch.exp(log_kappa.clamp(-10, 10))

        cos_sim = (mu * target).sum(dim=1).clamp(-1.0, 1.0)
        nll = -log_kappa + kappa * (1.0 - cos_sim)

        if mask is not None:
            nll = nll * mask.float()
            if mask.sum() == 0:
                return torch.tensor(0.0, device=pred.device, requires_grad=True)
            if self.reduction == 'mean':
                return nll.sum() / (mask.sum() + 1e-8)

        if self.reduction == 'mean':
            return nll.mean()
        return nll.sum()


class ConsistencyLoss(nn.Module):
    """
    Unsupervised consistency loss for unlabeled data.
    MSE between two augmented views of the same sample (detection logits).

    For unlabeled: L_consistency = MSE(f(x), f(x')) where x' is augmented.
    Since we don't have two views per sample, we use virtual adversarial
    or simply penalize high-entropy predictions.
    """

    def __init__(self, reduction: str = 'mean'):
        super().__init__()
        self.reduction = reduction

    def forward(self, logits: torch.Tensor) -> torch.Tensor:
        """
        Entropy minimization for unlabeled data.
        H(p) = -sum(p log p) — lower entropy = more confident.
        """
        probs = F.softmax(logits, dim=1)
        entropy = -(probs * torch.log(probs.clamp(min=1e-8))).sum(dim=1)

        if self.reduction == 'mean':
            return entropy.mean()
        return entropy.sum()


class MultiTaskLoss(nn.Module):
    """
    Unified multi-task loss with optional learnable task weights.
    Uses Kendall et al. (2018) uncertainty weighting or fixed weights.

    Returns total_loss and dict of individual losses for logging.
    """

    def __init__(
        self,
        w_detection: float = 1.0,
        w_magnitude: float = 0.5,
        w_azimuth: float = 1.0,
        w_gate: float = 0.3,
        w_consistency: float = 0.1,
        focal_gamma: float = 2.0,
        pos_weight: float = 5.0,
        learnable_weights: bool = False,
        imbalance_loss_type: str = 'focal_ce',  # focal_ce | focal_bce | class_balanced_focal
        cb_beta: float = 0.9999,
        samples_per_class=None,  # [n_neg, n_pos], wajib utk class_balanced_focal
    ):
        super().__init__()
        self._det_binary = imbalance_loss_type in ('focal_bce', 'class_balanced_focal')
        if imbalance_loss_type == 'class_balanced_focal':
            assert samples_per_class is not None, \
                'class_balanced_focal butuh samples_per_class=[n_neg, n_pos]'
            self.focal = ClassBalancedLoss(
                samples_per_class, beta=cb_beta, gamma=focal_gamma,
            )
        elif imbalance_loss_type == 'focal_bce':
            self.focal = FocalLossBCE(
                gamma=focal_gamma, alpha=pos_weight / (pos_weight + 1.0),
            )
        else:
            self.focal = FocalLoss(gamma=focal_gamma, alpha=pos_weight / (pos_weight + 1.0))
        self.mag_ce = MagnitudeCrossEntropy()
        self.azm_mse = CircularMSELoss()
        self.gate_loss = nn.MSELoss(reduction='mean')
        self.consistency = ConsistencyLoss()

        # Fixed weights
        self.register_buffer('w_det', torch.tensor(w_detection))
        self.register_buffer('w_mag', torch.tensor(w_magnitude))
        self.register_buffer('w_azm', torch.tensor(w_azimuth))
        self.register_buffer('w_gate', torch.tensor(w_gate))
        self.register_buffer('w_cons', torch.tensor(w_consistency))

        # Learnable task uncertainty (Kendall et al.)
        self.learnable_weights = learnable_weights
        if learnable_weights:
            self.log_vars = nn.ParameterDict({
                'detection': nn.Parameter(torch.tensor(0.0)),
                'magnitude': nn.Parameter(torch.tensor(0.0)),
                'azimuth': nn.Parameter(torch.tensor(0.0)),
                'gate': nn.Parameter(torch.tensor(0.0)),
            })

    def forward(
        self,
        det_logits: torch.Tensor,
        mag_logits: torch.Tensor,
        azm_pred: torch.Tensor,
        gate_pred: torch.Tensor,
        batch: dict,
    ) -> Tuple[torch.Tensor, dict]:
        """
        Compute multi-task loss.

        Args:
            det_logits: (B, 2) or (B, 1) detection logits
            mag_logits: (B, 5) magnitude logits
            azm_pred: (B, 2) sin/cos prediction
            gate_pred: (B,) or scalar gate value
            batch: dict with keys y_event, y_mag, y_azm, y_gate, is_labeled

        Returns:
            total_loss: scalar
            loss_components: dict with individual losses
        """
        labeled_mask = torch.tensor(batch['is_labeled'], dtype=torch.bool, device=det_logits.device)

        # 1. Detection Focal Loss (binary variant pakai logit positif saja)
        y_event = batch['y_event'].to(det_logits.device)
        det_in = det_logits[:, 1] if self._det_binary else det_logits
        loss_det = self.focal(det_in, y_event)

        # 2. Magnitude Cross Entropy (only labeled)
        loss_mag = self.mag_ce(
            mag_logits,
            batch['y_mag'].to(mag_logits.device),
            mask=labeled_mask
        )

        # 3. Azimuth Circular MSE (only labeled)
        loss_azm = self.azm_mse(
            azm_pred,
            batch['y_azm'].to(azm_pred.device),
            mask=labeled_mask
        )

        # 4. Gate MSE (only labeled)
        gate_mask = labeled_mask & (batch['y_event'].to(gate_pred.device) > 0)  # only event samples
        if gate_mask.sum() > 0:
            loss_gate = self.gate_loss(
                gate_pred.view(-1)[gate_mask],
                batch['y_gate'].to(gate_pred.device)[gate_mask],
            )
        else:
            loss_gate = torch.tensor(0.0, device=gate_pred.device)

        # 5. Consistency loss (unlabeled)
        unlabeled_mask = ~labeled_mask
        if unlabeled_mask.sum() > 0:
            loss_cons = self.consistency(det_logits[unlabeled_mask])
        else:
            loss_cons = torch.tensor(0.0, device=det_logits.device)

        # Weighted sum
        if self.learnable_weights:
            # Kendall et al.: L = sum( 0.5 * exp(-log_var) * L_i + log_var )
            prec_det = torch.exp(-self.log_vars['detection'])
            prec_mag = torch.exp(-self.log_vars['magnitude'])
            prec_azm = torch.exp(-self.log_vars['azimuth'])
            prec_gate = torch.exp(-self.log_vars['gate'])

            total = (
                prec_det * loss_det + 0.5 * self.log_vars['detection'] +
                prec_mag * loss_mag + 0.5 * self.log_vars['magnitude'] +
                prec_azm * loss_azm + 0.5 * self.log_vars['azimuth'] +
                prec_gate * loss_gate + 0.5 * self.log_vars['gate'] +
                self.w_cons * loss_cons
            )
        else:
            total = (
                self.w_det * loss_det +
                self.w_mag * loss_mag +
                self.w_azm * loss_azm +
                self.w_gate * loss_gate +
                self.w_cons * loss_cons
            )

        return total, {
            'loss_detection': loss_det.item(),
            'loss_magnitude': loss_mag.item(),
            'loss_azimuth': loss_azm.item(),
            'loss_gate': loss_gate.item(),
            'loss_consistency': loss_cons.item(),
            'n_labeled': labeled_mask.sum().item(),
            'n_unlabeled': unlabeled_mask.sum().item(),
        }
