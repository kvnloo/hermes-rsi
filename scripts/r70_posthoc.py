# POST HOC (after seeing r70 results)
import json, sys
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
work = sys.argv[1]
cut = json.load(open(work + '/harness.json'))['cutoff'][:19]
L = json.load(open(work + '/labels.json'))
R = [json.loads(l) for l in open(work + '/turns.jsonl')]
R = [r for r in R if r['key'] in L]
tr = [r for r in R if r['started'][:19] < cut]; te = [r for r in R if r['started'][:19] >= cut]
ytr = np.array([L[r['key']] for r in tr]); yte = np.array([L[r['key']] for r in te])
v = TfidfVectorizer(analyzer='char_wb', ngram_range=(2, 4), min_df=3, max_features=60000, sublinear_tf=True)
Xtr = v.fit_transform([r['ask'][:2000] for r in tr]); Xte = v.transform([r['ask'][:2000] for r in te])
s = LogisticRegression(C=1.0, max_iter=2000, class_weight='balanced').fit(Xtr, ytr).decision_function(Xte)
sid = np.array([r['sid'] for r in te]); trs = {r['sid'] for r in tr}
def ci(mask, score=None):
    sc = s if score is None else score
    ii = np.where(mask)[0]; us = np.unique(sid[ii]); sub = {u: ii[sid[ii] == u] for u in us}
    rng = np.random.default_rng(0); d = []
    for _ in range(500):
        i = np.concatenate([sub[u] for u in rng.choice(us, len(us))])
        if yte[i].min() != yte[i].max(): d.append(roc_auc_score(yte[i], sc[i]))
    return dict(n=int(len(ii)), pos=int(yte[ii].sum()), auc=roc_auc_score(yte[ii], sc[ii]), ci=[float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))])
out = {'all': ci(np.ones(len(te), bool))}
ns = np.array([x not in trs for x in sid]); out['test_turns_sid_in_train'] = int((~ns).sum()); out['unseen_session'] = ci(ns)
mx = (Xte @ Xtr.T).max(axis=1).toarray().ravel(); lo = mx <= np.median(mx)
out['median_maxcos'] = float(np.median(mx)); out['low_cos_half'] = ci(lo)
allr = sorted(R, key=lambda r: r['started']); last = {}; prev = {}
for r in allr:
    prev[r['key']] = last.get(r['sid']); last[r['sid']] = L[r['key']]
pv = np.array([(-1 if prev[r['key']] is None else prev[r['key']]) for r in te], float)
out['prevlabel_auc'] = roc_auc_score(yte, pv); out['prevlabel_has'] = int((pv >= 0).sum())
json.dump(out, open('results/r70_posthoc.json', 'w'), indent=1); print(json.dumps(out, indent=1))
