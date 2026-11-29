"""R3: train the T3 gate on a session-forward target (owner correction within the next K=3 turns incl. this one) vs the next-turn target.
K pre-registered = 3. Session-level bootstrap. Controls: position-only, history-only."""
import sys, json, collections
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sidecar"))
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from rsi_sidecar import harness as H, labels as L, model as M
from rsi_sidecar.__main__ import turns_of

K = 3
work = Path(sys.argv[1])
d = H.load(work, turns_of(work), L.load(work / "labels.json"))
tr, te = ~d.test, d.test
y, T = d.y, d.turns
n = len(T)
# turn order = file order within sid (history_features relies on the same)
by = collections.defaultdict(list)
for i, t in enumerate(T):
    by[t.sid].append(i)
f = np.zeros(n, int)
full = np.zeros(n, bool)
for idx in by.values():
    for j, i in enumerate(idx):
        w = idx[j:j + K]
        f[i] = int(y[w].max())
        full[i] = len(w) == K
var = sum(len({T[i].started for i in idx}) > 1 for idx in by.values())
strad = sum(len({bool(d.test[i]) for i in idx}) > 1 for idx in by.values())
clf = M.CorrectionClassifier.fit(d.emb["next"][tr], y[tr])
hist = M.history_features(T, clf(d.emb["ask"]))
xh = np.hstack([d.base, hist])
pos = hist[:, 2:3]
sid = np.array([t.sid for t in T])


def fit(x, tgt):
    return LogisticRegression(C=0.3, max_iter=4000, class_weight="balanced").fit(x[tr], tgt[tr]).predict_proba(x[te])[:, 1]


BASE = "A next-turn-trained base+hist"
arms = {BASE: fit(xh, y), "B forward-trained base+hist": fit(xh, f),
        "C forward-trained history-only": fit(hist, f), "D forward-trained position-only": fit(pos, f)}
ft, yt, sids, fl = f[te], y[te], sid[te], full[te]
us = np.unique(sids)
gi = {s: np.where(sids == s)[0] for s in us}
rng = np.random.default_rng(1)
boots = [np.concatenate([gi[s] for s in rng.choice(us, len(us))]) for _ in range(1000)]


def auc(t, p, i):
    return roc_auc_score(t[i], p[i]) if 0 < t[i].sum() < len(i) else np.nan


def rec(t, p, i):
    return H.recall_at(t[i], p[i])


allx = np.arange(len(ft))
fullx = np.where(fl)[0]
out = {"K": K, "test_n": int(te.sum()), "test_sessions": len(us), "fwd_pos_test": int(ft.sum()), "next_pos_test": int(yt.sum()),
       "full_window_n": int(fl.sum()), "sessions_with_varying_started": var, "sessions_straddling_cutoff": strad,
       "train_fwd_rate": float(f[tr].mean()), "agents_train": dict(collections.Counter(T[i].agent for i in np.where(tr)[0])),
       "agents_test": dict(collections.Counter(T[i].agent for i in np.where(te)[0]))}
for k, p in arms.items():
    r = {"auc_fwd": float(auc(ft, p, allx)), "rec10_fwd": float(rec(ft, p, allx)), "auc_next(sanity)": float(auc(yt, p, allx)),
         "auc_fwd_fullwin": float(auc(ft, p, fullx)), "rec10_fwd_fullwin": float(rec(ft, p, fullx))}
    if k != BASE:
        for nm, fn in (("dauc", auc), ("drec", rec)):
            dd = np.array([fn(ft, p, i) - fn(ft, arms[BASE], i) for i in boots])
            r[nm + "_vs_A_ci"] = [float(np.nanpercentile(dd, 2.5)), float(np.nanpercentile(dd, 97.5))]
    r["rec10_ci"] = [float(np.percentile([rec(ft, p, i) for i in boots], q)) for q in (2.5, 97.5)]
    out[k] = r
hm = np.array([T[i].agent == "hermes" for i in np.where(te)[0]])
hx = np.where(hm)[0]
out["hermes_test_n"] = int(hm.sum())
if hm.sum() > 30 and 0 < ft[hx].sum() < len(hx):
    out["hermes_only"] = {k: {"auc_fwd": float(auc(ft, p, hx)), "rec10_fwd": float(rec(ft, p, hx))} for k, p in arms.items()}
print(json.dumps(out, indent=1))
