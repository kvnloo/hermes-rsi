import sys, json
import numpy as np
from pathlib import Path
sys.path.insert(0, "/Volumes/sandbox/tek/rsi-lab/wt/velocity/sidecar")
from rsi_sidecar import harness as H, model as M, labels as L
from rsi_sidecar.__main__ import turns_of

work = Path("/Volumes/sandbox/tek/rsi-lab/work/velocity")
d = H.load(work, turns_of(work), L.load(work / "labels.json"))
tr, te = ~d.test, d.test
nxt = H.unit(d.emb["next"]); K = H.K_RETRIEVE
bank = np.where(tr & (d.y == 1))[0]; q = np.where(te & (d.y == 1))[0]
st = np.array([d.turns[i].started for i in bank]); order = np.argsort(st)
recent = bank[order[len(bank) // 2:]]
print("bank", len(bank), "recent", len(recent), "recent span", st[order[len(bank) // 2]], st[order[-1]], "queries", len(q))
lats = [M.train(d.base[tr], d.emb["next"][tr], objective="mse", seed=s).predict(d.base) for s in (0, 1, 2)]
sid = np.array([d.turns[i].sid for i in q]); us = np.unique(sid)

def per_q(b):
    out = np.zeros(len(q))
    for lat in lats:
        pick = b[np.argsort(-(H.unit(lat[q]) @ nxt[b].T), 1)[:, :K]]
        out += np.einsum("qd,qkd->qk", nxt[q], nxt[pick]).mean(1)
    return out / len(lats)

full, rec = per_q(bank), per_q(recent)
rnd = np.mean([per_q(np.random.default_rng(s).choice(bank, len(recent), replace=False)) for s in range(5)], 0)
rng = np.random.default_rng(1); idx = {s: np.where(sid == s)[0] for s in us}

def boot(a, b):
    v = []
    for _ in range(1000):
        ii = np.concatenate([idx[s] for s in rng.choice(us, len(us))]); v.append((a[ii] - b[ii]).mean())
    return [float((a - b).mean()), float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))]

res = {"full": float(full.mean()), "recent": float(rec.mean()), "rand_half": float(rnd.mean()),
       "recent_minus_rand": boot(rec, rnd), "full_minus_recent": boot(full, rec),
       "n_sessions": len(us), "n_q": len(q), "bank": len(bank)}
print(json.dumps(res, indent=1))
json.dump(res, open("/Volumes/sandbox/tek/rsi-lab/tracks/velocity/results/r45_bank.json", "w"), indent=1)
