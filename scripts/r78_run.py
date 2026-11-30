import json, sys
sys.path.insert(0, "/Volumes/sandbox/tek/rsi-lab/wt/failures/scripts")
src = open("/Volumes/sandbox/tek/rsi-lab/wt/failures/scripts/r62_run.py").read().split("def evalset")[0]
g = {}
exec(compile(src, "r62_head", "exec"), g)
np, T, first, tr = (g[k] for k in ["np", "T", "first", "tr"])
from scipy.sparse import hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold
from r77_head import head

f = first(tr)
rr = [r for r, k in zip(tr, f | np.array([r["cls"] is None for r in tr])) if k]
txt = [T.text(r) for r in rr]
hd = [dict([(head(r), 1.0)]) for r in rr]
cls = np.array([r["cls"] or "" for r in rr])
pos = cls != ""
y = pos.astype(int)
sess = np.array([r["profile"] + r["sid"] for r in rr])
big = (cls == "approval_timeout") | (cls == "tool_timeout")
print("rows", len(rr), "pos", int(pos.sum()), "slow-class pos", int(big.sum()))
if "--count" in sys.argv:
    sys.exit()
fire = dict(base=np.zeros(len(rr), bool), var=np.zeros(len(rr), bool))
for tri, tei in GroupKFold(5).split(txt, y, sess):
    k = int(0.10 * len(tei))
    v = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), max_features=200000, sublinear_tf=True, min_df=2)
    X = v.fit_transform([txt[i] for i in tri])
    Xt = v.transform([txt[i] for i in tei])
    dv = DictVectorizer()
    H = dv.fit_transform([hd[i] for i in tri])
    Ht = dv.transform([hd[i] for i in tei])
    keep = np.asarray(H.sum(0)).ravel() >= 2
    H, Ht = H[:, keep], Ht[:, keep]
    for a, A, At in (("base", X, Xt), ("var", hstack([X, H]).tocsr(), hstack([Xt, Ht]).tocsr())):
        m = LogisticRegression(C=3.0, max_iter=3000, class_weight="balanced").fit(A, y[tri])
        s = m.predict_proba(At)[:, 1]
        o = np.lexsort((np.arange(len(tei)), -s))[:k]
        fire[a][tei[o]] = True


def metrics(idx):
    out = {}
    for a in fire:
        fi = fire[a][idx]
        p = pos[idx]
        out[a] = dict(count=float(fi[p].mean()), approval=float(fi[cls[idx] == "approval_timeout"].mean()),
                      tt=float(fi[cls[idx] == "tool_timeout"].mean()), slow=float(fi[big[idx]].mean()),
                      guard=float(fi[p & ~big[idx]].mean()), rate=float(fi.mean()))
    return out


res = metrics(np.arange(len(rr)))
M = ("slow", "count", "approval", "tt", "guard")
d = dict((m, res["var"][m] - res["base"][m]) for m in res["base"])
us = np.unique(sess)
mem = dict((s, np.where(sess == s)[0]) for s in us)
rng = np.random.default_rng(1)
bs = []
for _ in range(1000):
    idx = np.concatenate([mem[s] for s in rng.choice(us, len(us))])
    r_ = metrics(idx)
    bs.append(dict((m, r_["var"][m] - r_["base"][m]) for m in M))
ci = dict((m, [float(np.nanpercentile([b[m] for b in bs], 2.5)), float(np.nanpercentile([b[m] for b in bs], 97.5))]) for m in M)
out = dict(n=len(rr), pos=int(pos.sum()), slow_pos=int(big.sum()), res=res, diff=d, ci=ci)
print(json.dumps(out, indent=1))
json.dump(out, open("/Volumes/sandbox/tek/rsi-lab/wt/failures/results/r78_out.json", "w"), indent=1)
