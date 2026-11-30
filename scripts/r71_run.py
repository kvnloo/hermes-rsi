import json
from collections import Counter
src = open("/Volumes/sandbox/tek/rsi-lab/wt/failures/scripts/r62_run.py").read().split("def evalset")[0]
g = {}
exec(compile(src, "r62_head", "exec"), g)
np, T, first, tr = (g[k] for k in ["np", "T", "first", "tr"])
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold

f = first(tr)
rr = [r for r, k in zip(tr, f | np.array([r["cls"] is None for r in tr])) if k]
cls = np.array([r["cls"] or "" for r in rr])
y = (cls != "").astype(int)
sess = np.array([r["profile"] + r["sid"] for r in rr])
txt = [T.text(r) for r in rr]


def sig(r):
    a = r["args"]
    try:
        c = json.loads(a).get("command")
        if isinstance(c, str):
            return r["tool"] + " " + " ".join(c.split()[:2])
    except Exception:
        pass
    return r["tool"] + " " + a[:40]


sg = [sig(r) for r in rr]
fire = np.zeros(len(rr), bool)
unseen = np.zeros(len(rr), bool)
seen_any = np.zeros(len(rr), bool)  # sig seen in any training-fold row (pos or neg)
for tri, tei in GroupKFold(5).split(txt, y, sess):
    v = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), max_features=200000, sublinear_tf=True, min_df=2)
    X = v.fit_transform([txt[i] for i in tri])
    m = LogisticRegression(C=3.0, max_iter=3000, class_weight="balanced").fit(X, y[tri])
    s = m.predict_proba(v.transform([txt[i] for i in tei]))[:, 1]
    k = int(0.10 * len(tei))
    fire[tei[np.lexsort((np.arange(len(tei)), -s))[:k]]] = True
    appr_sigs = {sg[i] for i in tri if cls[i] == "approval_timeout"}
    all_sigs = {sg[i] for i in tri}
    for i in tei:
        unseen[i] = sg[i] not in appr_sigs
        seen_any[i] = sg[i] in all_sigs

ap = cls == "approval_timeout"
cau, mis = ap & fire, ap & ~fire
U = lambda m: float(unseen[m].mean())
res = {"n_approval": int(ap.sum()), "caught": int(cau.sum()), "missed": int(mis.sum()),
       "U_miss": U(mis), "U_caught": U(cau), "diff": U(mis) - U(cau),
       "missed_sig_never_in_train_any_row": float((~seen_any)[mis].mean()),
       "top_missed_sigs": Counter(sg[i] for i in np.where(mis)[0]).most_common(12),
       "top_caught_sigs": Counter(sg[i] for i in np.where(cau)[0]).most_common(8),
       "n_distinct_sig_approval": len({sg[i] for i in np.where(ap)[0]})}
us = np.unique(sess)
mem = {s: np.where(sess == s)[0] for s in us}
rng = np.random.default_rng(1)
bs = []
for _ in range(500):
    idx = np.concatenate([mem[s] for s in rng.choice(us, len(us))])
    a = ap[idx]; fi = fire[idx]; un = unseen[idx]
    mm, cc = a & ~fi, a & fi
    if mm.sum() and cc.sum():
        bs.append(un[mm].mean() - un[cc].mean())
res["diff_ci"] = [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))]
print(json.dumps(res, indent=1))
json.dump(res, open("/Volumes/sandbox/tek/rsi-lab/wt/failures/results/r71_out.json", "w"), indent=1)
