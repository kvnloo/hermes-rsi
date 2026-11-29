"""R15: velocity target = corrections remaining in session (sum y over this+later turns). Train-only ridge.
Prereg: primary = Spearman(emb+pos+hist probe) minus Spearman(pos+hist baseline), alpha=100 fixed before run,
session-bootstrap 1000. Bar: d>=0.05 and CI lower bound >0."""
import sys, json, collections
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sidecar"))
from scipy.stats import spearmanr
from sklearn.linear_model import Ridge
from rsi_sidecar import harness as H, labels as L, model as M
from rsi_sidecar.__main__ import turns_of

work = Path(sys.argv[1])
d = H.load(work, turns_of(work), L.load(work / "labels.json"))
tr, te, y, T = ~d.test, d.test, d.y, d.turns
n = len(T)
by = collections.defaultdict(list)
for i, t in enumerate(T):
    by[t.sid].append(i)
rem = np.zeros(n)
pos0 = np.zeros(n)
for idx in by.values():
    ys = y[idx]
    c = np.cumsum(ys[::-1])[::-1]
    for j, i in enumerate(idx):
        rem[i] = c[j]
        pos0[i] = j
clf = M.CorrectionClassifier.fit(d.emb["next"][tr], y[tr])  # train-only
hist = M.history_features(T, clf(d.emb["ask"]))
base_f = np.hstack([hist, pos0[:, None], np.log1p(pos0)[:, None]])
full_f = np.hstack([d.base, base_f])
strict = len(sys.argv) > 2 and sys.argv[2] == "strict"  # secondary: exclude this turn's own y
tg = np.log1p(rem - (y if strict else 0))


def fit(x, a):
    mu, sd = x[tr].mean(0), x[tr].std(0) + 1e-6
    return Ridge(alpha=a).fit((x[tr] - mu) / sd, tg[tr]).predict((x[te] - mu) / sd)


sid = np.array([t.sid for t in T])[te]
tt = tg[te]
us = np.unique(sid)
gi = {s: np.where(sid == s)[0] for s in us}
rng = np.random.default_rng(1)
boots = [np.concatenate([gi[s] for s in rng.choice(us, len(us))]) for _ in range(1000)]


def sp(p, i):
    return spearmanr(p[i], tt[i])[0]


out = {"test_n": int(te.sum()), "test_sessions": len(us), "train_n": int(tr.sum()),
       "target_mean_test": float(tt.mean()), "target_sd_test": float(tt.std()),
       "frac_test_zero_remaining": float((rem[te] == 0).mean()),
       "frac_train_zero_remaining": float((rem[tr] == 0).mean()),
       "sessions_len1_test": int(sum(len(gi[s]) == 1 for s in us)),
       "agents_test": dict(collections.Counter(T[i].agent for i in np.where(te)[0]))}
allx = np.arange(len(tt))
for a in (10.0, 100.0, 1000.0):
    pb, pf = fit(base_f, a), fit(full_f, a)
    dd = np.array([sp(pf, i) - sp(pb, i) for i in boots])
    out["alpha%g" % a] = {"spearman_base": float(sp(pb, allx)), "spearman_full": float(sp(pf, allx)),
                          "d": float(sp(pf, allx) - sp(pb, allx)),
                          "d_ci": [float(np.percentile(dd, 2.5)), float(np.percentile(dd, 97.5))]}
# --- controls (post hoc, added after advisor review of the primary) ---
left = np.zeros(n)
for idx in by.values():
    for j, i in enumerate(idx):
        left[i] = len(idx) - j  # turns remaining incl. this
ll = np.log1p(left)
a = 100.0
ctl = {}
# 1. length target
tg_save = tg
tg = ll
pb, pf = fit(base_f, a), fit(full_f, a)
dd = np.array([sp(pf, i) - sp(pb, i) for i in boots]) if False else None
tt = tg[te]
dd = np.array([sp(pf, i) - sp(pb, i) for i in boots])
ctl["1_length_target"] = {"base": float(sp(pb, allx)), "full": float(sp(pf, allx)), "d": float(sp(pf, allx) - sp(pb, allx)),
                          "d_ci": [float(np.percentile(dd, 2.5)), float(np.percentile(dd, 97.5))]}
# 2. length as feature in both arms, corrections target
tg = tg_save
tt = tg[te]
b2, f2 = np.hstack([base_f, ll[:, None]]), np.hstack([full_f, ll[:, None]])
pb, pf = fit(b2, a), fit(f2, a)
dd = np.array([sp(pf, i) - sp(pb, i) for i in boots])
ctl["2_length_in_both_arms"] = {"base": float(sp(pb, allx)), "full": float(sp(pf, allx)), "d": float(sp(pf, allx) - sp(pb, allx)),
                                "d_ci": [float(np.percentile(dd, 2.5)), float(np.percentile(dd, 97.5))]}
# 3. non-final turns, target = mean of later y (strictly future)
fut = np.full(n, np.nan)
for idx in by.values():
    for j, i in enumerate(idx[:-1]):
        fut[i] = y[idx[j + 1:]].mean()
ok = ~np.isnan(fut)
trn = tr & ok
tee = te & ok
mu, sd = full_f[trn].mean(0), full_f[trn].std(0) + 1e-6
mub, sdb = base_f[trn].mean(0), base_f[trn].std(0) + 1e-6
pf = Ridge(alpha=a).fit((full_f[trn] - mu) / sd, fut[trn]).predict((full_f[tee] - mu) / sd)
pb = Ridge(alpha=a).fit((base_f[trn] - mub) / sdb, fut[trn]).predict((base_f[tee] - mub) / sdb)
sid3, t3 = np.array([t.sid for t in T])[tee], fut[tee]
u3 = np.unique(sid3)
g3 = {s: np.where(sid3 == s)[0] for s in u3}
b3 = [np.concatenate([g3[s] for s in rng.choice(u3, len(u3))]) for _ in range(1000)]
s3 = lambda p, i: spearmanr(p[i], t3[i])[0]
al = np.arange(len(t3))
dd = np.array([s3(pf, i) - s3(pb, i) for i in b3])
ctl["3_nonfinal_future_mean_y"] = {"n": int(tee.sum()), "sessions": len(u3), "base": float(s3(pb, al)), "full": float(s3(pf, al)),
                                   "d": float(s3(pf, al) - s3(pb, al)), "d_ci": [float(np.percentile(dd, 2.5)), float(np.percentile(dd, 97.5))]}
out["controls_posthoc"] = ctl
print(json.dumps(out, indent=1))
