"""R2: does a char TF-IDF text model add to the T3 gate (frozen split, same labels)? Paired bootstrap on AUC/recall@10."""
import sys, json
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sidecar"))
from scipy.sparse import hstack as sh, csr_matrix
from scipy.stats import rankdata
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.preprocessing import StandardScaler
from rsi_sidecar import harness as H, labels as L, model as M
from rsi_sidecar.__main__ import turns_of

work = Path(sys.argv[1])
d = H.load(work, turns_of(work), L.load(work / "labels.json"))
tr, te = ~d.test, d.test
y = d.y
yt = y[te]
clf = M.CorrectionClassifier.fit(d.emb["next"][tr], y[tr])
hist = M.history_features(d.turns, clf(d.emb["ask"]))
xh = np.hstack([d.base, hist])


def fit_dense(x):
    return LogisticRegression(C=0.3, max_iter=4000, class_weight="balanced").fit(x[tr], y[tr]).predict_proba(x[te])[:, 1]


p_base = fit_dense(xh)


def doc(t):
    return "ASK " + t.ask[-600:] + " REPLY " + t.reply[-600:] + " TOOLS " + " ".join(t.tools[-30:])


docs = [doc(t) for t in d.turns]
itr, ite = np.where(tr)[0], np.where(te)[0]
vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), min_df=3, max_features=150000, sublinear_tf=True)
Xt = vec.fit_transform([docs[i] for i in itr])
Xte = vec.transform([docs[i] for i in ite])
p_text = LogisticRegression(C=1.0, max_iter=4000, class_weight="balanced").fit(Xt, y[tr]).predict_proba(Xte)[:, 1]
sc = StandardScaler().fit(xh[tr])
Xc_tr = sh([Xt, csr_matrix(sc.transform(xh[tr]) * 0.1)]).tocsr()
Xc_te = sh([Xte, csr_matrix(sc.transform(xh[te]) * 0.1)]).tocsr()
p_comb = LogisticRegression(C=0.3, max_iter=4000, class_weight="balanced").fit(Xc_tr, y[tr]).predict_proba(Xc_te)[:, 1]


def rk(p):
    return rankdata(p) / len(p)


p_avg = (rk(p_base) + rk(p_text)) / 2
BASE = "base+history (baseline)"
arms = {BASE: p_base, "char-tfidf only": p_text, "tfidf+dense joint": p_comb, "rank-avg base,tfidf": p_avg}
rng = np.random.default_rng(1)
n = len(yt)
idx = [rng.integers(0, n, n) for _ in range(1000)]


def auc(p, i):
    return roc_auc_score(yt[i], p[i]) if 0 < yt[i].sum() < len(i) else np.nan


def rec(p, i):
    return H.recall_at(yt[i], p[i])


out = {"test_n": int(n), "test_pos": int(yt.sum()), "train_n": int(tr.sum())}
for k, p in arms.items():
    r = {"auc": float(roc_auc_score(yt, p)), "rec10": float(H.recall_at(yt, p))}
    if k != BASE:
        da = np.array([auc(p, i) - auc(p_base, i) for i in idx])
        dr = np.array([rec(p, i) - rec(p_base, i) for i in idx])
        r["dauc_ci"] = [float(np.nanpercentile(da, 2.5)), float(np.nanpercentile(da, 97.5))]
        r["drec_ci"] = [float(np.percentile(dr, 2.5)), float(np.percentile(dr, 97.5))]
    out[k] = r
print(json.dumps(out, indent=1))
