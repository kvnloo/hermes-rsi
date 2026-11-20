"""Frozen evaluation harness. Every arm sees the same split, labels and embeddings.

Split: sessions that started before CUTOFF train, the rest test. The cutoff is chosen
once (80th percentile of session start) and stored in harness.json, so later runs
compare against the same past and new sessions only ever land in test.

T1 retrieval  Test corrections only. Each arm retrieves k past corrections; score =
              cosine between each retrieved message and what the human actually said.
              Controls: random past correction, the k most central past corrections.
T2 mode       Past corrections are clustered into failure modes. Does the arm name the
              mode of the correction that actually came? top-1 / top-3 accuracy.
T3 gate       Can the arm tell which turns get corrected? AUC and recall when firing on
              the riskiest 10% of turns (random = 0.10).
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from sklearn.cluster import KMeans
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

from . import model as M
from .sources import Turn

K_RETRIEVE = 3
N_MODES = 10


def unit(a):
    return a / (np.linalg.norm(a, axis=-1, keepdims=True) + 1e-8)


@dataclass
class Data:
    turns: list[Turn]
    y: np.ndarray
    test: np.ndarray
    emb: dict[str, np.ndarray]
    tools: np.ndarray

    @property
    def base(self) -> np.ndarray:
        return np.hstack([self.emb["ask"], self.emb["reply"], self.tools])


def frozen_split(turns: list[Turn], path: Path) -> np.ndarray:
    if path.exists():
        cutoff = json.loads(path.read_text())["cutoff"]
    else:
        starts = sorted({t.sid: t.started for t in turns}.values())
        cutoff = starts[int(len(starts) * 0.8)]
        path.write_text(json.dumps({"cutoff": cutoff}))
    return np.array([t.started >= cutoff for t in turns])


def load(work: Path, turns: list[Turn], labels: dict[str, int]) -> Data:
    keep = [t for t in turns if t.key in labels]
    cache = work / "emb.npz"
    keys = np.array([t.key for t in keep])
    if cache.exists() and np.array_equal(np.load(cache)["keys"], keys):
        z = np.load(cache)
        emb = {k: z[k] for k in ("ask", "reply", "next")}
    else:
        emb = M.embed_turns(keep)
        np.savez(cache, keys=keys, **emb)
    vocab = M.tool_vocab(keep)
    return Data(keep, np.array([labels[t.key] for t in keep]), frozen_split(keep, work / "harness.json"),
                emb, M.tool_counts(keep, vocab))


def recall_at(y, p, frac=0.10):
    k = max(1, int(len(p) * frac))
    return y[np.argsort(-p)[:k]].sum() / max(1, y.sum())


def boot_ci(fn, n, reps=500, seed=1):
    rng = np.random.default_rng(seed)
    vals = [fn(rng.integers(0, n, n)) for _ in range(reps)]
    return float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))


def run(d: Data, seeds=(0, 1, 2)) -> dict:
    tr, te = ~d.test, d.test
    nxt = unit(d.emb["next"])
    bank = np.where(tr & (d.y == 1))[0]
    queries = np.where(te & (d.y == 1))[0]
    truth = nxt[queries]

    clf = M.CorrectionClassifier.fit(d.emb["next"][tr], d.y[tr])
    hist = M.history_features(d.turns, clf(d.emb["ask"]))
    x_base, x_hist = d.base, np.hstack([d.base, hist])

    latents = {}
    for name, x, objective in [("jepa-mse", x_base, "mse"), ("jepa-nce", x_base, "nce"), ("jepa-nce+hist", x_hist, "nce")]:
        latents[name] = [M.train(x[tr], d.emb["next"][tr], objective=objective, seed=s).predict(x) for s in seeds]

    out = {"turns": len(d.turns), "train": int(tr.sum()), "test": int(te.sum()),
           "correction_rate_test": float(d.y[te].mean()), "test_corrections": len(queries)}

    # T1 retrieval
    def score_picks(picks):  # picks: (q, k) indices into the corpus
        sims = np.einsum("qd,qkd->qk", truth, nxt[picks])
        return float(sims.mean()), float(sims.max(1).mean())

    ctx = unit(np.hstack([d.emb["ask"], d.emb["reply"]]))
    central = bank[np.argsort(-(unit(nxt[bank].mean(0)) @ nxt[bank].T))[:K_RETRIEVE]]
    t1 = {"random": score_picks(np.random.default_rng(0).choice(bank, (len(queries), K_RETRIEVE))),
          "central (control)": score_picks(np.tile(central, (len(queries), 1))),
          "context kNN": score_picks(bank[np.argsort(-(ctx[queries] @ ctx[bank].T), 1)[:, :K_RETRIEVE]])}
    for name, runs in latents.items():
        per_seed = [score_picks(bank[np.argsort(-(unit(lat[queries]) @ nxt[bank].T), 1)[:, :K_RETRIEVE]]) for lat in runs]
        t1[name] = tuple(np.mean(per_seed, 0).tolist()) + (float(np.std([s[0] for s in per_seed])),)
    out["T1_retrieval"] = t1

    # T2 failure mode
    km = KMeans(N_MODES, n_init=10, random_state=0).fit(nxt[bank])
    true_mode = km.predict(nxt[queries])
    majority = np.bincount(km.labels_).argsort()[::-1]

    def acc(rank):  # rank: (q, N_MODES) modes ordered best-first
        return float((rank[:, 0] == true_mode).mean()), float((rank[:, :3] == true_mode[:, None]).any(1).mean())

    knn = np.argsort(-(ctx[queries] @ ctx[bank].T), 1)[:, :15]
    votes = np.stack([np.bincount(km.labels_[row], minlength=N_MODES) for row in knn])
    t2 = {"majority": acc(np.tile(majority, (len(queries), 1))),
          "context kNN vote": acc(np.argsort(-votes, 1))}
    for name, runs in latents.items():
        t2[name] = tuple(np.mean([acc(np.argsort(-(unit(lat[queries]) @ unit(km.cluster_centers_).T), 1)) for lat in runs], 0).tolist())
    out["T2_mode"] = t2

    # T3 gate
    def gate(x):
        p = LogisticRegression(C=0.3, max_iter=4000, class_weight="balanced").fit(x[tr], d.y[tr]).predict_proba(x[te])[:, 1]
        yt = d.y[te]
        return (float(roc_auc_score(yt, p)), float(recall_at(yt, p)), boot_ci(lambda i: recall_at(yt[i], p[i]), len(yt)))

    lat_h = latents["jepa-nce+hist"][0]
    out["T3_gate"] = {"base emb": gate(x_base), "history only": gate(hist), "base + history": gate(x_hist),
                      "base + history + jepa latent": gate(np.hstack([x_hist, lat_h]))}
    return out


def render(r: dict) -> str:
    lines = [f"turns={r['turns']} train={r['train']} test={r['test']} test correction rate={r['correction_rate_test']:.3f} "
             f"test corrections={r['test_corrections']}", "", "T1 retrieval (cos to actual correction; mean, best-of-3, seed sd)"]
    for k, v in r["T1_retrieval"].items():
        lines.append(f"  {k:30s} mean={v[0]:.3f}  best3={v[1]:.3f}" + (f"  sd={v[2]:.3f}" if len(v) > 2 else ""))
    lines += ["", "T2 failure mode (top-1, top-3 accuracy over 10 modes)"]
    lines += [f"  {k:30s} top1={v[0]:.3f}  top3={v[1]:.3f}" for k, v in r["T2_mode"].items()]
    lines += ["", "T3 gate (AUC, recall@10% [95% CI]; random recall = 0.10)"]
    lines += [f"  {k:30s} AUC={v[0]:.3f}  recall@10%={v[1]:.3f} [{v[2][0]:.3f},{v[2][1]:.3f}]" for k, v in r["T3_gate"].items()]
    return "\n".join(lines)
