"""V-JEPA-inspired masked prior-turn prediction (objective "rollout").

Defaults: rollout_k=3, rollout_mask_prob=0.3, rollout_slot_dim=3*384+1
(1153, including the presence flag). Features are the usual ask/reply/tool
counts, then k slots newest-first (t-1, t-2, ...), then the three existing
history_features. Each slot is [ask, reply, next, present]; missing slots
are all zero, including the flag. Input order within each sid is chronological,
as in history_features; only already completed turns enter the slots.

The optional emb["p_ask"] contains correction probabilities from the harness's
train-fitted classifier evaluated on current asks; without it those two
probability features are zero (the log turn index is still computed). No
classifier is fitted here, nor are current-turn next embeddings used as input.

Training adds unit-weight raw MiniLM MSE from a second, slot-masked forward
pass to the ordinary clean JEPA loss. Masking is independent per row/slot;
inference uses the complete available history, not a mask. This tests whether
recent completed-turn context and robustness to missing history improve
frozen-split retrieval without degrading failure-mode classification.
"""
from __future__ import annotations

from collections import defaultdict, deque

import numpy as np
import torch
from torch.nn import functional as F

from . import model as M
from .sources import Turn


def rollout_features(turns: list[Turn], emb: dict[str, np.ndarray],
                     k: int = 3) -> np.ndarray:
    """Build causal features aligned with the given turns and embeddings."""
    if k < 1:
        raise ValueError("k must be positive")
    n = len(turns)
    ask, reply, nxt = (np.asarray(emb[key], dtype=np.float32)
                       for key in ("ask", "reply", "next"))
    if (ask.ndim != 2 or ask.shape[0] != n or ask.shape[1] == 0
            or reply.shape != ask.shape or nxt.shape != ask.shape):
        raise ValueError("ask, reply and next must have the same (N, D) shape")
    p_ask = np.asarray(emb.get("p_ask", np.zeros(n, np.float32)), dtype=np.float32)
    if p_ask.shape != (n,):
        raise ValueError("p_ask must have shape (N,)")
    slot_dim = 3 * ask.shape[1] + 1
    triples = np.hstack([ask, reply, nxt])
    slots = np.zeros((n, k, slot_dim), dtype=np.float32)
    seen = defaultdict(lambda: deque(maxlen=k))
    for i, turn in enumerate(turns):
        prior = seen[turn.sid]
        for j, idx in enumerate(reversed(prior)):
            slots[i, j, :-1] = triples[idx]
            slots[i, j, -1] = 1.0
        prior.append(i)
    tools = M.tool_counts(turns, M.tool_vocab(turns))
    hist = M.history_features(turns, p_ask)
    return np.hstack([ask, reply, tools, slots.reshape(n, k * slot_dim), hist])


def mask_slots(x: torch.Tensor, *, k: int, mask_prob: float,
               slot_dim: int) -> torch.Tensor:
    """Zero whole history slots including flags; never mutate x or other columns.

    slot_dim includes its presence flag. The slots immediately precede the
    three history_features columns. Random masks live on x's device (M.DEV
    in train); no random draws are made on the legacy objective paths.
    """
    if k < 1 or slot_dim < 4 or (slot_dim - 1) % 3:
        raise ValueError("expected positive k and slot_dim = 3 * embedding_dim + 1")
    if not 0.0 <= mask_prob <= 1.0:
        raise ValueError("mask_prob must be in [0, 1]")
    if x.ndim != 2 or x.shape[1] < k * slot_dim + 3:
        raise ValueError("input is too narrow for rollout slots and history")
    end = x.shape[1] - 3
    start = end - k * slot_dim
    slots = x[:, start:end].reshape(len(x), k, slot_dim)
    mask = torch.rand((len(x), k), device=x.device) < mask_prob
    masked = slots.masked_fill(mask.unsqueeze(-1), 0)
    return torch.cat([x[:, :start], masked.reshape(len(x), k * slot_dim),
                      x[:, end:]], dim=1)


def masked_rollout_loss(wm: M.WorldModel, x: torch.Tensor, target: torch.Tensor,
                        *, k: int, mask_prob: float, slot_dim: int) -> torch.Tensor:
    """Auxiliary masked prediction MSE in the same raw target space as predict."""
    _, pred = wm(mask_slots(x, k=k, mask_prob=mask_prob, slot_dim=slot_dim))
    return F.mse_loss(wm.opf.compose(pred), target)
