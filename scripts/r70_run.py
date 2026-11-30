import json, sys, re
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
work = sys.argv[1]
cut = json.load(open(work + '/harness.json'))['cutoff'][:19]
L = json.load(open(work + '/labels.json'))
R = [json.loads(l) for l in open(work + '/turns.jsonl')]
R = [r for r in R if r['key'] in L]
tr = [r for r in R if r['started'][:19] < cut]
te = [r for r in R if r['started'][:19] >= cut]
ytr = np.array([L[r['key']] for r in tr]); yte = np.array([L[r['key']] for r in te])
norm = lambda s: re.sub(r'\s+', ' ', s.lower()).strip()
seen = {norm(r['ask']) for r in tr}
novel = np.array([norm(r['ask']) not in seen for r in te])
ln = lambda rs: np.array([len(r['ask']) for r in rs], float)
sign = 1 if roc_auc_score(ytr, ln(tr)) >= 0.5 else -1
v = TfidfVectorizer(analyzer='char_wb', ngram_range=(2, 4), min_df=3, max_features=60000, sublinear_tf=True)
Xtr = v.fit_transform([r['ask'][:2000] for r in tr]); Xte = v.transform([r['ask'][:2000] for r in te])
m = LogisticRegression(C=1.0, max_iter=2000, class_weight='balanced').fit(Xtr, ytr)
s = m.decision_function(Xte); b = sign * ln(te)
sid = np.array([r['sid'] for r in te]); us = np.unique(sid)
ix = {u: np.where(sid == u)[0] for u in us}
def run(mask):
    ii = np.where(mask)[0]; y = yte[ii]
    d = []; rng = np.random.default_rng(0)
    sub = {u: np.intersect1d(ix[u], ii) for u in us}; us2 = [u for u in us if len(sub[u])]
    for _ in range(500):
        i = np.concatenate([sub[u] for u in rng.choice(us2, len(us2))])
        if yte[i].min() == yte[i].max(): continue
        d.append(roc_auc_score(yte[i], s[i]) - roc_auc_score(yte[i], b[i]))
    return dict(n=int(len(ii)), pos=int(y.sum()), sessions=len(us2), auc_lr=roc_auc_score(y, s[ii]), auc_len=roc_auc_score(y, b[ii]),
                delta=roc_auc_score(y, s[ii]) - roc_auc_score(y, b[ii]), ci=[float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))])
out = dict(len_sign=sign, train_len_auc=roc_auc_score(ytr, ln(tr)), all=run(np.ones(len(te), bool)), novel=run(novel))
json.dump(out, open('results/r70_out.json', 'w'), indent=1)
print(json.dumps(out, indent=1))
