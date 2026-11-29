"""Round 11: does adding the preceding ask raise redirect-surrogate attenuation? (results/r11_prereg.md)
usage: python -I r11_ask_context.py <work dir> <out.json>"""
import json, random, sys
from pathlib import Path
import numpy as np
from scipy.sparse import hstack, csr_matrix
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

work, outp = Path(sys.argv[1]), sys.argv[2]
cut = json.loads((work / "harness.json").read_text())["cutoff"]
lab = json.loads((work / "labels.json").read_text())
rows = [json.loads(l) for l in open(work / "turns.jsonl")]
rows = [r for r in rows if r["key"] in lab and r.get("next")]
tr = [r for r in rows if r["started"] < cut]
te = [r for r in rows if r["started"] >= cut]
ytr = np.array([lab[r["key"]] for r in tr]); yte = np.array([lab[r["key"]] for r in te])
N = lambda rs: [r["next"][:1500] for r in rs]
A = lambda rs: [(r.get("ask") or "")[:1500] for r in rs]
R = lambda rs: [(r.get("reply") or "")[:1500] for r in rs]


def feats(mode, a, b):
    wv = TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True)
    cv = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), min_df=3, sublinear_tf=True, max_features=60000)
    Xa, Xb = [wv.fit_transform(N(a)), cv.fit_transform(N(a))], [wv.transform(N(b)), cv.transform(N(b))]
    if mode in ("ask", "askreply"):
        av = TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True)
        Xa.append(av.fit_transform(A(a))); Xb.append(av.transform(A(b)))
        sv = TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True).fit(A(a) + N(a))
        def sim(rs):
            p, q = sv.transform(A(rs)), sv.transform(N(rs))
            return csr_matrix(np.asarray(p.multiply(q).sum(1)))  # tf-idf rows are l2-normed -> cosine
        ln = lambda rs: csr_matrix(np.log1p([[len(r["next"])] for r in rs]) / 8)
        Xa += [sim(a), ln(a)]; Xb += [sim(b), ln(b)]
    if mode == "askreply":
        rv = TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True, max_features=30000)
        Xa.append(rv.fit_transform(R(a))); Xb.append(rv.transform(R(b)))
    return hstack(Xa).tocsr(), hstack(Xb).tocsr()


def fit_predict(mode, a, ya, b):
    Xa, Xb = feats(mode, a, b)
    return LogisticRegression(C=3, max_iter=2000, class_weight="balanced").fit(Xa, ya).predict_proba(Xb)[:, 1]


def att(p, y, th=0.5):
    f = p >= th
    return float(f[y == 1].mean() + (~f)[y == 0].mean() - 1)


P = {m: fit_predict(m, tr, ytr, te) for m in ("base", "ask", "askreply")}
sid = np.array([r["sid"] for r in te]); us = sorted(set(sid)); idx = {s: np.where(sid == s)[0] for s in us}
random.seed(0)
d = {"ask": [], "askreply": []}; da = {"ask": [], "askreply": []}
for _ in range(4000):
    ii = np.concatenate([idx[random.choice(us)] for _ in us]); y = yte[ii]
    if y.min() == y.max(): continue
    for m in d:
        d[m].append(att(P[m][ii], y) - att(P["base"][ii], y))
ci = lambda v: [round(sorted(v)[int(.025 * len(v))], 3), round(sorted(v)[int(.975 * len(v))], 3)]
leak = sum(1 for r in te if r["next"].strip()[:60] and r["next"].strip()[:60] in (r.get("ask") or "")) / len(te)
out = dict(n_train=len(tr), n_test=len(te), test_pos=int(yte.sum()), sessions=len(us),
           **{f"att_{m}": round(att(P[m], yte), 3) for m in P}, **{f"auc_{m}": round(float(roc_auc_score(yte, P[m])), 3) for m in P},
           **{f"diff_ci_{m}": ci(d[m]) for m in d}, ask_contains_next_prefix_share=round(leak, 3),
           ask_equals_next_share=round(sum(1 for r in te if r["next"].strip() == (r.get("ask") or "").strip()) / len(te), 3),
           **{f"sens_spec_{m}": [round(float((P[m] >= .5)[yte == 1].mean()), 3), round(float((P[m] < .5)[yte == 0].mean()), 3)] for m in P})
print(json.dumps(out, indent=1)); Path(outp).write_text(json.dumps(out, indent=1))
