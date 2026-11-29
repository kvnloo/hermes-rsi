"""R30: see r30_prereg.md. Cross-fitted latent probe for T2 (r19 recipe)."""
import sys
import json
import collections
from pathlib import Path
import numpy as np
from sklearn.cluster import KMeans
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold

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
ytr = km.labels_
gtr = np.array([d.turns[i].sid for i in bank])
lat = [M.train(d.base[tr], d.emb["next"][tr], objective="mse", seed=s).predict(d.base) for s in (0, 1, 2)]
cent = unit(km.cluster_centers_)
import time
t0 = time.time()
tri = np.where(tr)[0]
gall = np.array([d.turns[i].sid for i in range(len(d.turns))])
cf = []
for s_ in (0, 1, 2):
    L_cf = np.zeros((len(d.base), lat[0].shape[1]))
    for a, b in GroupKFold(5).split(tri, groups=gall[tri]):
        m_ = M.train(d.base[tri[a]], d.emb["next"][tri[a]], objective="mse", seed=s_)
        L_cf[tri[b]] = m_.predict(d.base[tri[b]])
    cf.append(L_cf)
    print("crossfit seed", s_, round(time.time() - t0), "s", flush=True)


def fit_pred(Xa, ya, Xb, C):
    m = LogisticRegression(C=C, max_iter=2000).fit(Xa, ya)
    p = np.full((len(Xb), H.N_MODES), -1e9)
    p[:, m.classes_] = m.predict_log_proba(Xb)
    return np.argmax(p, 1)


def pick_C(Xb):
    best, bs = None, -1.0
    for C in (0.1, 1, 10, 100):
        accs = []
        for a, b in GroupKFold(5).split(Xb, ytr, gtr):
            accs.append((fit_pred(Xb[a], ytr[a], Xb[b], C) == ytr[b]).mean())
        if np.mean(accs) > bs:
            best, bs = C, float(np.mean(accs))
    return best, bs


def hit_cent(l):
    return (np.argmax(unit(l[q]) @ cent.T, 1) == tm).astype(float)


def hit_probe(F):
    Xb, Xq = unit(F[bank]), unit(F[q])
    C, cv = pick_C(Xb)
    return (fit_pred(Xb, ytr, Xq, C) == tm).astype(float), C, cv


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
        out.append(diff[np.concatenate([groups[keys[p]] for p in pick])].mean())
    return float(np.percentile(out, 2.5)), float(np.percentile(out, 97.5))


def hit_probe2(Ftr, Fte):
    Xb, Xq = unit(Ftr[bank]), unit(Fte[q])
    C, cv = pick_C(Xb)
    return (fit_pred(Xb, ytr, Xq, C) == tm).astype(float), C, cv


runs_in = [hit_probe(l) for l in lat]
res["probe_insample_r19"] = {"top1": float(np.mean([r[0].mean() for r in runs_in])), "C": [r[1] for r in runs_in]}
runs = [hit_probe2(c, l) for c, l in zip(cf, lat)]
V = np.mean([r[0] for r in runs], 0)
res["probe_crossfit"] = {"top1": float(V.mean()), "diff": float((V - B).mean()), "ci": boot(V - B), "C": [r[1] for r in runs], "cv_acc": [r[2] for r in runs]}
maj = np.bincount(ytr, minlength=H.N_MODES).argmax()
res["majority_top1"] = float((tm == maj).mean())
res["sessions"] = len(keys)
print(json.dumps(res, indent=1))
out = Path(__file__).resolve().parents[3] / "tracks" / "velocity" / "results" / "r30_t2_crossfit.json"
out.write_text(json.dumps(res, indent=1))
