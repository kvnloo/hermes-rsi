"""Round 10: can the redirect surrogate's attenuation (sens+spec-1 on frozen test) be raised from the r9 value 0.593?
Pre-registered (results/r10_prereg.md): baseline = r5/r9 surrogate at fixed threshold 0.5; variant = same model, threshold
chosen on TRAIN ONLY by session-grouped 5-fold OOF, maximizing Youden (sens+spec-1). Metric = test attenuation, paired
session bootstrap of (variant - baseline). Bar: >= 0.73 AND CI lower > 0. Test oracle threshold = secondary ceiling only.
usage: python -I r10_attenuation.py <work dir> <out.json>"""
import json, random, sys
from pathlib import Path
import numpy as np
from scipy.sparse import hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold
from sklearn.metrics import roc_auc_score

work, outp = Path(sys.argv[1]), sys.argv[2]
cut = json.loads((work / "harness.json").read_text())["cutoff"]
lab = json.loads((work / "labels.json").read_text())
rows = [json.loads(l) for l in open(work / "turns.jsonl")]
rows = [r for r in rows if r["key"] in lab and r.get("next")]
tr = [r for r in rows if r["started"] < cut]
te = [r for r in rows if r["started"] >= cut]
txt = lambda rs: [r["next"][:1500] for r in rs]
ytr = np.array([lab[r["key"]] for r in tr]); yte = np.array([lab[r["key"]] for r in te])


def fit_predict(a, ya, b):
    wv = TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True)
    cv = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), min_df=3, sublinear_tf=True, max_features=60000)
    X = hstack([wv.fit_transform(txt(a)), cv.fit_transform(txt(a))]).tocsr()
    lr = LogisticRegression(C=3, max_iter=2000, class_weight="balanced").fit(X, ya)
    Z = hstack([wv.transform(txt(b)), cv.transform(txt(b))]).tocsr()
    return lr.predict_proba(Z)[:, 1]


pte = fit_predict(tr, ytr, te)
# train-only OOF, grouped by session
g = np.array([r["sid"] for r in tr])
oof = np.zeros(len(tr))
for a, b in GroupKFold(5).split(tr, ytr, g):
    oof[b] = fit_predict([tr[i] for i in a], ytr[a], [tr[i] for i in b])
ths = np.round(np.arange(0.1, 0.91, 0.05), 2)


def att(p, y, th):
    f = p >= th
    return float(f[y == 1].mean() + (~f)[y == 0].mean() - 1)


oof_att = {float(t): att(oof, ytr, t) for t in ths}
th_var = float(max(oof_att, key=oof_att.get))
th_base = 0.5
sid = np.array([r["sid"] for r in te]); us = sorted(set(sid))
idx = {s: np.where(sid == s)[0] for s in us}
random.seed(0)
diffs = []
for _ in range(4000):
    ii = np.concatenate([idx[random.choice(us)] for _ in us])
    y = yte[ii]
    if y.min() == y.max():
        continue
    diffs.append(att(pte[ii], y, th_var) - att(pte[ii], y, th_base))
diffs.sort()
oracle = {float(t): att(pte, yte, t) for t in ths}
out = dict(n_train=len(tr), n_test=len(te), test_pos=int(yte.sum()), test_sessions=len(us), test_auc=round(float(roc_auc_score(yte, pte)), 3),
           train_oof_auc=round(float(roc_auc_score(ytr, oof)), 3), th_variant=th_var, oof_att_at_variant=round(oof_att[th_var], 3),
           oof_att_at_0p5=round(oof_att[0.5], 3), test_att_baseline=round(att(pte, yte, th_base), 3),
           test_att_variant=round(att(pte, yte, th_var), 3), diff_ci95=[round(diffs[int(.025 * len(diffs))], 3), round(diffs[int(.975 * len(diffs))], 3)],
           test_oracle_best=dict(th=max(oracle, key=oracle.get), att=round(max(oracle.values()), 3)),
           test_att_by_threshold={str(k): round(v, 3) for k, v in oracle.items()})
print(json.dumps(out, indent=1))
Path(outp).write_text(json.dumps(out, indent=1))
