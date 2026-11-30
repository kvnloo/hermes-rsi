import json, sys
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from scipy.sparse import hstack, csr_matrix

work = sys.argv[1]
cut = json.load(open(work + '/harness.json'))['cutoff'][:19]
R = [json.loads(l) for l in open(work + '/turns.jsonl')]
tr = [r for r in R if r['started'][:19] < cut]
te = [r for r in R if r['started'][:19] >= cut]
n = lambda r: len(r['tools'])
thr = np.percentile([n(r) for r in tr], 75)
y = lambda rs: np.array([n(r) >= thr and n(r) > 0 for r in rs], int)
ytr, yte = y(tr), y(te)
ags = sorted({r['agent'] for r in R})
oh = lambda rs: csr_matrix([[r['agent'] == a for a in ags] for r in rs], dtype=float)
v = TfidfVectorizer(analyzer='char_wb', ngram_range=(2, 4), min_df=3, max_features=60000, sublinear_tf=True)
Xtr = hstack([v.fit_transform([r['ask'][:2000] for r in tr]), oh(tr)]).tocsr()
Xte = hstack([v.transform([r['ask'][:2000] for r in te]), oh(te)]).tocsr()
m = LogisticRegression(C=1.0, max_iter=2000, class_weight='balanced').fit(Xtr, ytr)
s = m.decision_function(Xte)
pr = {}
for a in ags:
    k = np.array([r['agent'] == a for r in tr])
    pr[a] = ytr[k].mean() if k.any() else ytr.mean()
p = np.array([pr[r['agent']] for r in te])
sid = np.array([r['sid'] for r in te])
us = np.unique(sid)
ix = {u: np.where(sid == u)[0] for u in us}
rng = np.random.default_rng(0)
d = []
for _ in range(500):
    i = np.concatenate([ix[u] for u in rng.choice(us, len(us))])
    if yte[i].min() == yte[i].max():
        continue
    d.append(roc_auc_score(yte[i], s[i]) - roc_auc_score(yte[i], p[i]))
out = dict(n_train=len(tr), n_test=len(te), thr=float(thr), test_pos=int(yte.sum()),
           auc_lr=roc_auc_score(yte, s), auc_prior=roc_auc_score(yte, p),
           delta=roc_auc_score(yte, s) - roc_auc_score(yte, p),
           ci=[float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))],
           test_agents={a: sum(r['agent'] == a for r in te) for a in ags})
json.dump(out, open('results/r69_out.json', 'w'), indent=1)
print(out)
