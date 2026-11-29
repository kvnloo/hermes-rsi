"""World model: predict the latent of the human's next message from the turn.

Context = MiniLM(ask) ++ MiniLM(reply) ++ log tool counts [++ session history].
Target  = MiniLM(next human message), factored by a learnable OPF basis
          (jepa-anything-core) into K predictive coordinates, one predictor each.
Objective "mse" is the plain JEPA-Anything objective. "nce" adds an in-batch InfoNCE
term on the composed prediction, because the plugin only uses the prediction to
rank past corrections, and pure regression drifts to the mean.
"""
from __future__ import annotations

import collections
from typing import TYPE_CHECKING, Literal

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

from jepa_anything_core import OrthogonalFactorProjection, jepa_anything_objective

from .sources import Turn

if TYPE_CHECKING:
    from .arch import ArchConfig

ENCODER = "all-MiniLM-L6-v2"
D = 384
DEV = "mps" if torch.backends.mps.is_available() else "cpu"
Objective = Literal["mse", "nce", "nce_arch"]

_encoder = None


def encode(texts: list[str]) -> np.ndarray:
    global _encoder
    if _encoder is None:
        from sentence_transformers import SentenceTransformer
        _encoder = SentenceTransformer(ENCODER, device=DEV)
    return _encoder.encode(texts, batch_size=256, normalize_embeddings=True, show_progress_bar=False).astype(np.float32)


def embed_turns(turns: list[Turn]) -> dict[str, np.ndarray]:
    return {"ask": encode([t.ask[:1000] for t in turns]),
            "reply": encode([t.reply[-1000:] for t in turns]),
            "next": encode([t.next[:1000] for t in turns])}


def tool_vocab(turns: list[Turn], n: int = 60) -> list[str]:
    return [t for t, _ in collections.Counter(x for t in turns for x in t.tools).most_common(n)]


def tool_counts(turns: list[Turn], vocab: list[str]) -> np.ndarray:
    index = {t: i for i, t in enumerate(vocab)}
    v = np.zeros((len(turns), len(vocab) + 2), np.float32)
    for i, t in enumerate(turns):
        for name in t.tools:
            v[i, index.get(name, len(vocab))] += 1
        v[i, -1] = len(t.tools)
    return np.log1p(v)


class CorrectionClassifier:
    """Logistic regression on MiniLM(human message): is this message a correction?
    Used at runtime on the human's *current* ask, so session history needs no live labels."""

    def __init__(self, coef: np.ndarray, bias: float):
        self.coef, self.bias = coef.astype(np.float32), float(bias)

    @classmethod
    def fit(cls, emb: np.ndarray, y: np.ndarray) -> "CorrectionClassifier":
        from sklearn.linear_model import LogisticRegression
        m = LogisticRegression(C=1.0, max_iter=3000).fit(emb, y)
        return cls(m.coef_[0], m.intercept_[0])

    def __call__(self, emb: np.ndarray) -> np.ndarray:
        return 1 / (1 + np.exp(-(emb @ self.coef + self.bias)))


def history_features(turns: list[Turn], p_ask: np.ndarray) -> np.ndarray:
    """Per turn: p(ask is a correction), running mean of that over earlier asks in the session, log turn index."""
    out = np.zeros((len(turns), 3), np.float32)
    seen: dict[str, list[float]] = collections.defaultdict(list)
    for i, t in enumerate(turns):
        prior = seen[t.sid]
        out[i] = (p_ask[i], np.mean(prior) if prior else 0.0, np.log1p(len(prior)))
        prior.append(float(p_ask[i]))
    return out


class WorldModel(nn.Module):
    def __init__(self, in_dim: int, k: int = 8, *, arch: ArchConfig | dict | str | None = None):
        super().__init__()
        self.in_dim, self.k, self.r = in_dim, k, D // k
        if arch is None:
            self.encoder = nn.Sequential(nn.Linear(in_dim, 768), nn.GELU(), nn.Linear(768, D))
            self.heads = nn.ModuleList(nn.Sequential(nn.Linear(D, 256), nn.GELU(), nn.Linear(256, self.r)) for _ in range(k))
        else:
            from .arch import build_predictor
            self.encoder, self.heads = build_predictor(in_dim, D, k, self.r, arch)
        self.opf = OrthogonalFactorProjection(D, k, learnable=True, orthogonality_mode="qr_init",
                                              initial_basis=torch.randn(k, self.r, D))

    def forward(self, x):
        s = self.encoder(x)
        return s, torch.stack([h(s) for h in self.heads], dim=-2)

    @torch.no_grad()
    def predict(self, x: np.ndarray) -> np.ndarray:
        self.eval()
        X = torch.tensor(x, device=next(self.parameters()).device)
        return torch.cat([self.opf.compose(self(X[i:i + 4096])[1]) for i in range(0, len(X), 4096)]).cpu().numpy()


def train(x: np.ndarray, target: np.ndarray, *, objective: Objective = "nce", epochs: int = 30,
          nce_weight: float = 1.0, temperature: float = 0.07, seed: int = 0,
          arch: ArchConfig | dict | str | None = None) -> WorldModel:
    if objective == "nce_arch" and arch is None:
        raise ValueError("nce_arch requires arch (ArchConfig, dict or preset name)")
    if objective != "nce_arch" and arch is not None:
        raise ValueError("arch is only supported with objective=\"nce_arch\"")
    torch.manual_seed(seed)
    wm = (WorldModel(x.shape[1], arch=arch) if objective == "nce_arch" else WorldModel(x.shape[1])).to(DEV)
    opt = torch.optim.AdamW(wm.parameters(), lr=1e-3, weight_decay=1e-4)
    X, Y = torch.tensor(x, device=DEV), torch.tensor(target, device=DEV)
    for _ in range(epochs):
        wm.train()
        perm = torch.randperm(len(X), device=DEV)
        for i in range(0, len(X), 512):
            b = perm[i:i + 512]
            s, pred = wm(X[b])
            loss = jepa_anything_objective(pred, wm.opf.decompose(Y[b]), wm.opf.analysis_basis(), s).total
            if objective == "nce":
                z = F.normalize(wm.opf.compose(pred), dim=-1)
                logits = z @ F.normalize(Y[b], dim=-1).T / temperature
                loss = loss + nce_weight * F.cross_entropy(logits, torch.arange(len(b), device=DEV))
            elif objective == "nce_arch":
                from .arch import nce_loss
                loss = loss + nce_weight * nce_loss(wm.opf.compose(pred), Y[b], temperature)
            opt.zero_grad()
            loss.backward()
            opt.step()
    return wm.cpu()
