"""R84 PREREG (committed before the run). Frozen split (harness.json), recipe = harness.run jepa-mse, seeds 0,1,2.
Hypothesis: for T1 retrieval, ranking bank corrections by z(latent sim) + w * z(context kNN sim) (z per query row)
retrieves corrections closer to the actual one than latent sim alone (baseline 0.229).
Metric: T1 mean cosine of the 3 retrieved corrections to the actual correction, per test correction query, avg over seeds.
w from {0, .25, .5, 1, 2, 4}, picked ONLY on an inner split of train (inner cutoff = 80th pct of train session starts;
models refit on inner-train, bank = inner-train corrections, queries = inner-val corrections). Test scored for that w only.
Baseline must reproduce 0.229 (+-0.002) first, else abort.
KEEP: diff >= +0.005 and session-bootstrap (2000) CI lower > 0. DROP: CI upper < +0.005, or inner picks w=0.
Otherwise INCONCLUSIVE. Secondary (reported, not for verdict): context kNN alone; best3; diff excluding queries whose
context cosine to some bank row is >= 0.99 (near-duplicate turns). The test split was reused by many earlier rounds."""
import collections
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sidecar"))
from rsi_sidecar import harness as H, labels as L, model as M
from rsi_sidecar.__main__ import turns_of

W = (0.0, 0.25, 0.5, 1.0, 2.0, 4.0)
unit = H.unit
work, out = Path(sys.argv[1]), Path(sys.argv[2])
d = H.load(work, turns_of(work), L.load(work / "labels.json"))
nxt = unit(d.emb["next"])
ctx = unit(np.hstack([d.emb["ask"], d.emb["reply"]]))
started = {t.sid: t.started for t in d.turns}
t_started = np.array([t.started for t in d.turns])


def z(s):
    return (s - s.mean(1, keepdims=True)) / (s.std(1, keepdims=True) + 1e-8)


def run(tr, ev, ws):
    """Fit on rows tr, query corrections among rows ev. Returns per-query (mean, best3) for latent base, ctx, each w."""
    bank = np.where(tr & (d.y == 1))[0]
    q = np.where(ev & (d.y == 1))[0]
    truth = nxt[q]

    def score(s):
        picks = bank[np.argsort(-s, 1)[:, :H.K_RETRIEVE]]
        sims = np.einsum("qd,qkd->qk", truth, nxt[picks])
        return np.stack([sims.mean(1), sims.max(1)])

    sc = ctx[q] @ ctx[bank].T
    lats = [M.train(d.base[tr], d.emb["next"][tr], objective="mse", seed=s).predict(d.base[q]) for s in (0, 1, 2)]
    sl = [unit(lat) @ nxt[bank].T for lat in lats]
    res = {"base": np.mean([score(s) for s in sl], 0), "ctx": score(sc)}
    for w in ws:
        res[w] = np.mean([score(z(s) + w * z(sc)) for s in sl], 0)
    return q, sc, res


train = ~d.test
train_starts = sorted({started[d.turns[i].sid] for i in np.where(train)[0]})
cut = train_starts[int(len(train_starts) * 0.8)]
q_in, _, inner = run(train & (t_started < cut), train & (t_started >= cut), W)
inner_means = {str(w): float(inner[w][0].mean()) for w in W}
best = max(W, key=lambda w: inner[w][0].mean())
print("inner n", len(q_in), inner_means, "pick", best, flush=True)

q, sc, res = run(train, d.test, (best,))
base = float(res["base"][0].mean())
assert abs(base - 0.229) <= 0.002, f"baseline {base} did not reproduce"
diff = res[best][0] - res["base"][0]
groups = collections.defaultdict(list)
for j, i in enumerate(q):
    groups[d.turns[i].sid].append(j)
keys = list(groups)


def boot(v, mask, reps=2000, seed=1):
    rng = np.random.default_rng(seed)
    vals = []
    for _ in range(reps):
        idx = np.concatenate([groups[keys[p]] for p in rng.integers(0, len(keys), len(keys))])
        idx = idx[mask[idx]]
        vals.append(v[idx].mean())
    return [float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))]


everything = np.ones(len(q), bool)
fresh = sc.max(1) < 0.99
r = {"inner_n": int(len(q_in)), "inner_means": inner_means, "w": best, "n": int(len(q)), "sessions": len(keys),
     "base": base, "variant": float(res[best][0].mean()), "diff": float(diff.mean()), "ci": boot(diff, everything),
     "ctx_alone": float(res["ctx"][0].mean()),
     "best3_base": float(res["base"][1].mean()), "best3_variant": float(res[best][1].mean()),
     "no_neardup": {"n": int(fresh.sum()), "diff": float(diff[fresh].mean()), "ci": boot(diff, fresh)}}
print(json.dumps(r, indent=1))
out.write_text(json.dumps(r, indent=1))
