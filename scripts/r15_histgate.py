"""r15: paired train-only AUC, history-only gate vs shipped recipe. Prereg tracks/tokenomics/notes/r15_prereg.md."""
import sys, json
from pathlib import Path
import numpy as np
sys.path.insert(0, "/Volumes/sandbox/tek/rsi-lab/wt/tokenomics/sidecar")
from rsi_sidecar import harness as H, model as M, __main__ as CLI, labels as L
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score as AUC

work = Path("/Volumes/sandbox/tek/rsi-lab/work/tokenomics")
RES = Path("/Volumes/sandbox/tek/rsi-lab/tracks/tokenomics/results")
d = H.load(work, CLI.turns_of(work), L.load(work / "labels.json"))
tr, te = ~d.test, d.test
y = d.y[te]
sid = np.array([t.sid for t in d.turns])[te]
clf = M.CorrectionClassifier.fit(d.emb["next"][tr], d.y[tr])
hist = M.history_features(d.turns, clf(d.emb["ask"]))
xh = np.hstack([d.base, hist])


def gate(x):
    m = LogisticRegression(C=0.3, max_iter=4000, class_weight="balanced").fit(x[tr], d.y[tr])
    return m.predict_proba(x[te])[:, 1]


P = {"history_only": gate(hist), "base_emb": gate(d.base), "base_hist": gate(xh)}
ship = []
for s in (0, 1, 2):
    lat = M.train(xh[tr], d.emb["next"][tr], objective="nce", seed=s).predict(xh)
    ship.append(gate(np.hstack([xh, lat])))
P["shipped_mean3"] = np.mean(ship, 0)
P["shipped_seed0"] = ship[0]
rec = H.recall_at
ids = sorted(set(sid))
by = {u: np.where(sid == u)[0] for u in ids}
rng = np.random.default_rng(0)
out = {"n_test": int(len(y)), "n_pos": int(y.sum()), "n_sid": len(ids),
       "arms": {k: {"auc": float(AUC(y, p)), "rec10": float(rec(y, p))} for k, p in P.items()}, "diff": {}}
boots = [np.concatenate([by[u] for u in rng.choice(ids, len(ids))]) for _ in range(1000)]
for base in ("shipped_mean3", "shipped_seed0", "base_emb", "base_hist"):
    da, dr = [], []
    for i in boots:
        if y[i].min() == y[i].max():
            continue
        da.append(AUC(y[i], P["history_only"][i]) - AUC(y[i], P[base][i]))
        dr.append(rec(y[i], P["history_only"][i]) - rec(y[i], P[base][i]))
    a = out["arms"]
    out["diff"]["history_only - " + base] = {
        "auc": a["history_only"]["auc"] - a[base]["auc"], "auc_ci": np.percentile(da, [2.5, 97.5]).tolist(),
        "rec10": a["history_only"]["rec10"] - a[base]["rec10"], "rec10_ci": np.percentile(dr, [2.5, 97.5]).tolist()}
(RES / "r15_histgate.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
