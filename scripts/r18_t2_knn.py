"""R18 PREREG (committed before the run). Frozen split (harness.json), model recipe = harness.run jepa-mse, seeds 0,1,2.
Hypothesis: for T2 (failure-mode top-1, 10 KMeans modes on bank next-embeddings), a k-NN vote in the bank
(predicted latent vs bank next-embeddings, k=15, vote over bank mode labels) beats nearest-centroid (baseline 0.320).
Metric: T2 top1 on test corrections (n=219). Variant k fixed =15 (same as the shipped context-kNN vote); no tuning.
Paired per-query, avg over 3 seeds; session-bootstrap 1000 for diff CI. Bar: diff >= +0.03 and CI lower >0 -> KEEP.
Baseline must reproduce 0.320 (+-0.002) first, else abort. Secondary (reported only): k=5, k=30."""
import sys
import json
import collections
from pathlib import Path
import numpy as np
from sklearn.cluster import KMeans

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sidecar"))
from rsi_sidecar import harness as H, labels as L, model as M
from rsi_sidecar.__main__ import turns_of

unit = H.unit
work = Path(sys.argv[1])
d = H.load(work, turns_of(work), L.load(work / "labels.json"))
tr, te = ~d.test, d.test
nxt = unit(d.emb["next"])
bank = np.where(tr & (d.y == 1))[0]
q = np.where(te & (d.y == 1))[0]
km = KMeans(H.N_MODES, n_init=10, random_state=0).fit(nxt[bank])
tm = km.predict(nxt[q])
lat = [M.train(d.base[tr], d.emb["next"][tr], objective="mse", seed=s).predict(d.base) for s in (0, 1, 2)]
cent = unit(km.cluster_centers_)


def hit_cent(l):
    return (np.argmax(unit(l[q]) @ cent.T, 1) == tm).astype(float)


def hit_knn(l, k):
    nn = np.argsort(-(unit(l[q]) @ nxt[bank].T), 1)[:, :k]
    v = np.stack([np.bincount(km.labels_[r], minlength=H.N_MODES) for r in nn]).astype(float)
    v += 1e-3 * (unit(l[q]) @ cent.T)  # tie-break by centroid score
    return (np.argmax(v, 1) == tm).astype(float)


B = np.mean([hit_cent(l) for l in lat], 0)
res = {"n": int(len(q)), "base": float(B.mean())}
sid = np.array([d.turns[i].sid for i in q])
groups = collections.defaultdict(list)
for j, s in enumerate(sid):
    groups[s].append(j)
keys = list(groups)


def boot(diff, reps=1000, seed=1):
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(reps):
        pick = rng.integers(0, len(keys), len(keys))
        idx = np.concatenate([groups[keys[p]] for p in pick])
        out.append(diff[idx].mean())
    return float(np.percentile(out, 2.5)), float(np.percentile(out, 97.5))


for k in (15, 5, 30):
    V = np.mean([hit_knn(l, k) for l in lat], 0)
    res["knn" + str(k)] = {"top1": float(V.mean()), "diff": float((V - B).mean()), "ci": boot(V - B)}
res["sessions"] = len(keys)
print(json.dumps(res, indent=1))
out = Path(__file__).resolve().parents[3] / "tracks" / "velocity" / "results" / "r18_t2_knn.json"
out.write_text(json.dumps(res, indent=1))
