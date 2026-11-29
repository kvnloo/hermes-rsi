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
tr = [r for r in allr if r["ts"] <= sp["until"] and r["started"] < sp["cutoff"]]  # TRAIN ONLY
txt = [T.text(r) for r in tr]
anyc = np.array([r["cls"] is not None for r in tr])
tt = np.array([r["cls"] == "tool_timeout" for r in tr])
g = np.array([r["profile"] + r["sid"] for r in tr])
sc = {"pooled": np.zeros(len(tr)), "ovr": np.zeros(len(tr))}
for a, b in GroupKFold(5).split(txt, groups=g):
    vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), max_features=200000, sublinear_tf=True, min_df=2)
    X = vec.fit_transform([txt[i] for i in a])
    Xb = vec.transform([txt[i] for i in b])
    sc["pooled"][b] = LogisticRegression(C=3.0, max_iter=3000, class_weight="balanced").fit(X, anyc[a]).predict_proba(Xb)[:, 1]
    sc["ovr"][b] = LogisticRegression(C=3.0, max_iter=3000, class_weight="balanced").fit(X, tt[a]).predict_proba(Xb)[:, 1]
seen = set()
fp = np.zeros(len(tr), bool)
for i in range(len(tr)):
    if tt[i] and g[i] not in seen:
        fp[i] = True
        seen.add(g[i])
keep = fp | ~tt
for n in ("pooled", "ovr"):
    s = sc[n][keep]
    y = fp[keep]
    k = int(0.10 * len(s))
    top = np.argsort(-s)[:k]
    print(n, "tt first-pos", int(y.sum()), "recall@10%", y[top].sum() / y.sum())
