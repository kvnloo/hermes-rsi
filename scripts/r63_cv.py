"""r63 power gate, TRAIN ONLY (GroupKFold-5 by session). Separate slow budget: pooled top-k + e extra OVR fires (terminal, outside top-k) vs pooled at k+e."""
import gzip, json, sys
sys.path.insert(0, "/Volumes/sandbox/tek/rsi-lab/wt/failures/sidecar")
from pathlib import Path
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold
from rsi_sidecar import toolfail as T

W = Path("/Volumes/sandbox/tek/rsi-lab/work/failures")
sp = json.load(open(W / "toolfail_split.json"))
allr = [json.loads(l) for l in gzip.open(W / "toolfail_rows.jsonl.gz", "rt")]
tr = [r for r in allr if r["ts"] <= sp["until"] and r["started"] < sp["cutoff"]]
txt = [T.text(r) for r in tr]
anyc = np.array([r["cls"] is not None for r in tr])
tt = np.array([r["cls"] == "tool_timeout" for r in tr])
g = np.array([r["profile"] + r["sid"] for r in tr])
term = np.array([r["tool"] == "terminal" for r in tr])
sc = {"pooled": np.zeros(len(tr)), "ovr": np.zeros(len(tr))}
for a, b in GroupKFold(5).split(txt, groups=g):
    vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), max_features=200000, sublinear_tf=True, min_df=2)
    X = vec.fit_transform([txt[i] for i in a])
    Xb = vec.transform([txt[i] for i in b])
    sc["pooled"][b] = LogisticRegression(C=3.0, max_iter=3000, class_weight="balanced").fit(X, anyc[a]).predict_proba(Xb)[:, 1]
    sc["ovr"][b] = LogisticRegression(C=3.0, max_iter=3000, class_weight="balanced").fit(X, tt[a]).predict_proba(Xb)[:, 1]
seen = set()
first = np.zeros(len(tr), bool)
for i, r in enumerate(tr):
    if r["cls"]:
        key = (g[i], r["cls"])
        first[i] = key not in seen
        seen.add(key)
keep = first | np.array([r["cls"] is None for r in tr])
idx = np.where(keep)[0]
P, O, TT, POS, TM = sc["pooled"][idx], sc["ovr"][idx], tt[idx] & first[idx], anyc[idx], term[idx]
n = len(idx)
k = int(0.10 * n)
print("rows", n, "tt first-pos", int(TT.sum()), "terminal share of tt", float(TM[TT].mean()), "k", k)


def top(s, m, kk):
    o = np.lexsort((np.arange(len(s)), -np.where(m, s, -1e9)))[:kk]
    f = np.zeros(len(s), bool)
    f[o] = True
    return f


ALL = np.ones(n, bool)
for ef in (0.01, 0.02, 0.03, 0.05):
    e = int(ef * n)
    base = top(P, ALL, k + e)
    f0 = top(P, ALL, k)
    var = f0 | top(O, TM & ~f0, e)
    print("e", ef, e,
          "tt base", round(TT[base].sum() / TT.sum(), 3), "var", round(TT[var].sum() / TT.sum(), 3),
          "pooled-first base", round(POS[base].sum() / POS.sum(), 3), "var", round(POS[var].sum() / POS.sum(), 3),
          "tt hits ovr-extra", int((TT & var & ~f0).sum()), "pooled-extra", int((TT & base & ~f0).sum()))
