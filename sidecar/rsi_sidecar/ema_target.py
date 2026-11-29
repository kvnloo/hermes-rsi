"""EMA target experiment (objective="ema").

The ordinary JEPA objective remains in raw MiniLM factor space. The auxiliary
smooth-L1 loss (beta=1, mean reduction) matches h(z) to stopgrad(g_ema(y)),
where z is the composed raw prediction and h = predictor_head composed with g.
The online projection g is the first layer of h, so it actually learns through
the prediction branch; g_ema sees the frozen target embeddings only. Both
linear layers use Xavier-uniform weights and zero biases; g_ema starts as an
exact copy of g. No target-side gradients or optimizer updates are allowed.

train() keyword defaults:
    ema_weight=1.0: auxiliary loss multiplier.
    ema_momentum=0.99: fixed post-step EMA coefficient, in [0, 1].
    ema_projection_dim=128: dimension of the projected target.
    ema_collapse_threshold=1e-3: flag complete near-zero target variance.
The final training-set population std per dimension is logged at INFO and
complete collapse or nonfinite std at WARNING (enable INFO to see every std).
The helper is never registered on the returned WorldModel. This experiment
tests whether a slowly moving, learned target space improves raw-space
correction retrieval without degrading failure-mode accuracy.
"""
from __future__ import annotations

import copy
import logging
import math

import torch
from torch import nn
from torch.nn import functional as F

logger = logging.getLogger(__name__)


class EMATarget(nn.Module):
    """Training-only online head and frozen moving-average target projection."""

    def __init__(self, input_dim: int, projection_dim: int = 128,
                 momentum: float = 0.99, collapse_threshold: float = 1e-3):
        super().__init__()
        if projection_dim <= 0:
            raise ValueError("projection_dim must be positive")
        if not 0.0 <= momentum <= 1.0:
            raise ValueError("momentum must be in [0, 1]")
        if not math.isfinite(collapse_threshold) or collapse_threshold < 0:
            raise ValueError("collapse_threshold must be finite and nonnegative")
        self.momentum = momentum
        self.collapse_threshold = collapse_threshold
        self.h = nn.Sequential(nn.Linear(input_dim, projection_dim),
                               nn.Linear(projection_dim, projection_dim))
        for layer in self.h:
            nn.init.xavier_uniform_(layer.weight)
            nn.init.zeros_(layer.bias)
        self.g_ema = copy.deepcopy(self.g).requires_grad_(False)

    @property
    def g(self) -> nn.Linear:
        """The online projection, shared with the prediction head."""
        return self.h[0]

    def forward(self, composed: torch.Tensor, target: torch.Tensor) -> torch.Tensor:
        with torch.no_grad():
            projected_target = self.g_ema(target)
        return F.smooth_l1_loss(self.h(composed), projected_target)

    @torch.no_grad()
    def update_target(self) -> None:
        """Call once immediately after each successful optimizer step."""
        for moving, online in zip(self.g_ema.parameters(), self.g.parameters()):
            moving.copy_(self.momentum * moving + (1.0 - self.momentum) * online)

    @torch.no_grad()
    def collapse_stats(self, targets: torch.Tensor) -> tuple[torch.Tensor, bool]:
        """Population std of the projected training set and a collapse flag."""
        std = self.g_ema(targets).std(dim=0, unbiased=False)
        collapsed = bool((std <= self.collapse_threshold).all().item())
        invalid = not bool(torch.isfinite(std).all().item())
        return std, collapsed or invalid

    @torch.no_grad()
    def report_collapse(self, targets: torch.Tensor) -> tuple[torch.Tensor, bool]:
        std, collapsed = self.collapse_stats(targets)
        logger.info("EMA target per-dimension population std: %s", std.cpu().tolist())
        if collapsed:
            logger.warning("EMA target collapse or nonfinite std (threshold=%g): %s",
                           self.collapse_threshold, std.cpu().tolist())
        return std, collapsed
