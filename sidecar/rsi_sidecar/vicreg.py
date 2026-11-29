"""VICReg-style regularization of composed predictions in raw MiniLM space.

Bardes, Ponce and LeCun (2022), https://arxiv.org/abs/2105.04906.
Select train(objective="vicreg") to add the variance and covariance terms
to the plain JEPA-Anything objective (not InfoNCE).
Keyword-only hyperparameters: vicreg_var_weight=1.0, vicreg_cov_weight=1.0,
vicreg_gamma=None. None uses the detached mean per-dimension sample standard
deviation of the batch target; unit-normalized 384-D MiniLM vectors have a
much smaller scale (~0.05) than the original VICReg gamma=1.
The experiment tests whether reducing latent collapse improves frozen-split
T1 retrieval without degrading T2 failure-mode accuracy.
"""
from __future__ import annotations

import torch
from torch.nn import functional as F


def vicreg_terms(z: torch.Tensor, gamma: float | torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
    """Mean variance hinge and squared off-diagonal sample covariance / D."""
    if z.shape[0] < 2:
        zero = z.sum() * 0
        return zero, zero
    variance = F.relu(gamma - z.std(dim=0)).mean()
    centered = z - z.mean(dim=0)
    covariance = (centered.T @ centered) / (z.shape[0] - 1)
    off_diagonal = covariance - torch.diag(covariance.diagonal())
    return variance, off_diagonal.square().sum() / z.shape[1]


def vicreg_regularizer(z: torch.Tensor, target: torch.Tensor, *,
                       var_weight: float = 1.0, cov_weight: float = 1.0,
                       gamma: float | None = None) -> torch.Tensor:
    """Weighted VICReg terms, with a target-scale hinge by default."""
    if z.shape[0] < 2:
        return z.sum() * 0
    if gamma is None:
        gamma = target.std(dim=0).mean().detach()
    variance, covariance = vicreg_terms(z, gamma)
    return var_weight * variance + cov_weight * covariance
