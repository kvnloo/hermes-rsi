"""R26: structured (non-text) features for the T3 gate vs shipped base+history LR. Frozen split; session-cluster bootstrap."""
import sys, json, re
from pathlib import Path
from datetime import datetime
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sidecar"))
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score
from sklearn.preprocessing import StandardScaler
from rsi_sidecar import harness as H, labels as L, model as M
from rsi_sidecar.__main__ import turns_of

work = Path(sys.argv[1])
out = Path(sys.argv[2])
d = H.load(work, turns_of(work), L.load(work / "labels.json"))
tr, te = ~d.test, d.test
y = d.y
clf = M.CorrectionClassifier.fit(d.emb["next"][tr], y[tr])
hist = M.history_features(d.turns, clf(d.emb["ask"]))
xh = np.hstack([d.base, hist])

ERR = re.compile(r"error|fail|traceback|exception|timed out|cannot|unable", re.I)
DONE = re.compile(r"\b(done|complete[d]?|verified|passing|passed|fixed|shipped)\b", re.I)


def ts(s):
    try:
        return datetime.fromisoformat(str(s).replace("Z", "+00:00")).timestamp()
    except Exception:
        return float("nan")


agents = sorted({t.agent for t in d.turns})
last = {}
rows = []
for t in d.turns:
    tt = ts(t.started)
    prev = last.get(t.sid)
    gap = np.log1p(max(0.0, tt - prev)) if prev is not None and tt == tt else -1.0
    last[t.sid] = tt
    tail = t.reply[-400:]
    hour = datetime.utcfromtimestamp(tt).hour if tt == tt else -1
    rows.append([np.log1p(len(t.ask)), np.log1p(len(t.reply)), len(t.tools), len(set(t.tools)),
                 float(tail.rstrip().endswith("?")), float(bool(ERR.search(tail))), float(bool(DONE.search(tail))),
                 gap, hour, agents.index(t.agent)])
xs = np.array(rows, np.float32)
xs_full = np.hstack([xs, hist])

itr, ite = np.where(tr)[0], np.where(te)[0]
yt = y[te]


def lr(x):
    sc = StandardScaler().fit(x[tr])
    return LogisticRegression(C=0.3, max_iter=4000, class_weight="balanced").fit(sc.transform(x[tr]), y[tr]).predict_proba(sc.transform(x[te]))[:, 1]


# baseline exactly as r2 (no scaler)
p_base = LogisticRegression(C=0.3, max_iter=4000, class_weight="balanced").fit(xh[tr], y[tr]).predict_proba(xh[te])[:, 1]
hgb = HistGradientBoostingClassifier(max_depth=3, learning_rate=0.05, max_iter=150, l2_regularization=1.0, random_state=0)
p_hgb = hgb.fit(xs_full[tr], y[tr]).predict_proba(xs_full[te])[:, 1]
p_lr = lr(xs_full)
p_hist = lr(hist)

sids = np.array([d.turns[i].sid for i in ite])
usid = np.unique(sids)
groups = {s: np.where(sids == s)[0] for s in usid}
rng = np.random.default_rng(1)


def auc(p, i):
    return roc_auc_score(yt[i], p[i]) if 0 < yt[i].sum() < len(i) else np.nan


res = {"n_test": int(te.sum()), "pos": int(yt.sum()), "sessions": int(len(usid))}
arms = {"base+history": p_base, "hgb_struct+hist": p_hgb, "lr_struct+hist": p_lr, "lr_hist_only": p_hist}
allidx = np.arange(len(yt))
draws = []
for _ in range(1000):
    pick = rng.choice(usid, len(usid))
    draws.append(np.concatenate([groups[s] for s in pick]))
for k, p in arms.items():
    res[k] = {"auc": float(auc(p, allidx))}
    if k != "base+history":
        dd = [auc(p, i) - auc(p_base, i) for i in draws]
        res[k].update(dauc=res[k]["auc"] - res["base+history"]["auc"], ci=[float(np.nanpercentile(dd, 2.5)), float(np.nanpercentile(dd, 97.5))])
# in-train grouped CV AUC of hgb (drift context)
from sklearn.model_selection import GroupKFold
sid_tr = np.array([d.turns[i].sid for i in itr])
cv = []
for a, b in GroupKFold(5).split(itr, groups=sid_tr):
    m = HistGradientBoostingClassifier(max_depth=3, learning_rate=0.05, max_iter=150, l2_regularization=1.0, random_state=0).fit(xs_full[itr[a]], y[itr[a]])
    cv.append(roc_auc_score(y[itr[b]], m.predict_proba(xs_full[itr[b]])[:, 1]))
res["hgb_train_groupcv_auc"] = [float(c) for c in cv]
out.write_text(json.dumps(res, indent=1))
print(json.dumps(res, indent=1))
