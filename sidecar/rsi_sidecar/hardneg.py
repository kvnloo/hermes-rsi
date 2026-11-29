"""Retrieval-aligned auxiliary objectives for the RSI world model.

train(objective="hardneg") replaces ordinary InfoNCE with in-batch
hard-negative reweighting (Robinson et al., ICLR 2021, arXiv:2010.04592)
and adds a cosine triplet margin. Defaults: hardneg_beta=1.0,
hardneg_margin=0.1, hardneg_margin_weight=0.5; nce_weight=1.0 and
temperature=0.07 retain their existing meaning. Beta=0 and margin weight=0
recover ordinary InfoNCE (for batches with at least two rows).

train(objective="cosine") adds cosine_weight=1.0 times the paired cosine
distance to the unchanged JEPA objective, without an InfoNCE term.
These arms test whether learning to separate confusing negatives or directly
aligning directions improves frozen-split cosine retrieval without hurting T2.
"""
from __future__ import annotations

import math

import torch
from torch.nn import functional as F


def _negative_log_weights(similarities: torch.Tensor, beta: float) -> torch.Tensor:
    """Log of mean-one negative weights; diagonal entries are -inf.

    Requires at least two rows in the square similarity matrix. Rescaling
    the negative softmax by N-1 preserves the original denominator at beta=0.
    """
    n = similarities.shape[0]
    diagonal = torch.eye(n, dtype=torch.bool, device=similarities.device)
    scores = (beta * similarities).masked_fill(diagonal, -torch.inf)
    return F.log_softmax(scores, dim=1) + math.log(n - 1)


def hardneg_terms(composed: torch.Tensor, target: torch.Tensor, *,
                  temperature: float = 0.07, beta: float = 1.0,
                  margin: float = 0.1) -> tuple[torch.Tensor, torch.Tensor]:
    """Return weighted InfoNCE and mean hardest-negative cosine margin.

    Inputs are composed predictions and paired raw target embeddings. The
    positive remains unweighted; only the negative contributions to the
    denominator are reweighted. The weights are differentiable and use
    unscaled cosine similarities, while the contrastive logits use temperature.
    """
    similarities = F.normalize(composed, dim=-1) @ F.normalize(target, dim=-1).T
    n = similarities.shape[0]
    if n < 2:
        zero = similarities.sum() * 0.0
        return zero, zero

    diagonal = torch.eye(n, dtype=torch.bool, device=similarities.device)
    logits = similarities / temperature
    if beta != 0:
        log_weights = _negative_log_weights(similarities, beta)
        logits = logits + log_weights.masked_fill(diagonal, 0.0)
    nce = F.cross_entropy(logits, torch.arange(n, device=similarities.device))

    hardest = similarities.masked_fill(diagonal, -torch.inf).max(dim=1).values
    triplet = F.relu(margin - similarities.diagonal() + hardest).mean()
    return nce, triplet


def cosine_loss(composed: torch.Tensor, target: torch.Tensor) -> torch.Tensor:
    """Mean paired cosine distance in the original embedding space."""
    if composed.shape[0] == 0:
        return composed.sum() * 0.0
    return (1.0 - F.cosine_similarity(composed, target, dim=-1)).mean()
