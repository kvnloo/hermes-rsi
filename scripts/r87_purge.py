"""R87 PREREG purge (committed before the first run). Train rows of the frozen split (harness.json) only; no test rows
scored; no model change. Loader/fitpred copied from r86_askdup.py.
Question: does having an exact copy of a held row's ask in training (another session) raise text-model AUC on that row?
Seen before this prereg (r86_out.json): pooled purge AUC 0.6141 vs random-drop control 0.6177 (one seed, no CI); train
rows removed per fold 252,266,272,249,213; component stats. r85: 1169 of 10503 rows (all turns) in dup groups.
Folds: GroupKFold(5) by sid (r74/r86 baseline; pooled AUC 0.6189 +-0.002 asserted first).
Exposed held row: non-empty norm(ask) also present among that fold's training rows.
Gate, before any subset AUC: exposed rows >=200, positives >=50, negatives >=50, sessions >=50; else INCONCLUSIVE.
Purge: training rows whose norm(ask) occurs in the held fold are removed. Control: same number of random other training
rows removed, seeds 0..19. Label mix of removed rows is not matched (reported).
Primary: delta = mean over seeds of AUC(control, exposed rows) - AUC(purge, exposed rows); AUC per seed, then averaged.
CI: 1000 session bootstrap reps over exposed rows (seed 0), all 20 control AUCs recomputed per rep; 95% percentile.
Concentration: if one norm(ask) is >40% of exposed rows: INCONCLUSIVE whatever the delta.
Bars: KEEP delta >= +0.05 and CI lower > 0. DROP CI upper < +0.05. Else INCONCLUSIVE. Why 0.05 on the subset: exposure is
about a tenth of rows, so 0.05 here is roughly 0.005 pooled (a rough dilution, AUC is not linear), near r86's largest
placebo delta 0.0059; smaller would not change a CV reading.
KEEP means only: use purged folds in future text-model CV. No PROPOSAL either way.
usage: python -B r87_purge.py <work> <out.json>"""
import collections
import json
import re
import sys

import numpy as np
import scipy.sparse as sp
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold

work, out = sys.argv[1], sys.argv[2]
cut = json.load(open(work + '/harness.json'))['cutoff'][:19]
L = json.load(open(work + '/labels.json'))
R = [json.loads(l) for l in open(work + '/turns.jsonl')]
R = [r for r in R if r['key'] in L and r['started'][:19] < cut]
R.sort(key=lambda r: r['started'])
y = np.array([L[r['key']] for r in R])
sid = np.array([r['sid'] for r in R])
n = len(R)
mk = lambda: TfidfVectorizer(analyzer='char_wb', ngram_range=(2, 4), min_df=3, max_features=60000, sublinear_tf=True)


def fitpred(a, b):
    v1, v2 = mk().fit([R[i]['ask'][:2000] for i in a]), mk().fit([R[i]['reply'][-1000:] for i in a])
    f = lambda ix: sp.hstack([v1.transform([R[i]['ask'][:2000] for i in ix]), v2.transform([R[i]['reply'][-1000:] for i in ix])]).tocsr()
    return LogisticRegression(C=0.3, max_iter=2000, class_weight='balanced').fit(f(a), y[a]).decision_function(f(b))


ask = [re.sub(r"\W+", " ", r['ask'].lower()).strip() for r in R]
folds = list(GroupKFold(5).split(np.zeros(n), y, sid))
exposed = np.zeros(n, bool)
hits = []
for a, b in folds:
    tr_ask, held = {ask[i] for i in a} - {''}, {ask[i] for i in b} - {''}
    exposed[b] = [ask[i] in tr_ask for i in b]
    hits.append(np.array([ask[i] in held for i in a]))
E = np.where(exposed)[0]
top = collections.Counter(ask[i] for i in E).most_common(1)
removed = np.concatenate([a[h] for (a, _), h in zip(folds, hits)])
res = dict(n_train=n, exposed=len(E), pos=int(y[E].sum()), neg=int(len(E) - y[E].sum()), sessions=len(set(sid[E])),
           top_ask_share=top[0][1] / len(E) if len(E) else 0, removed_per_fold=[int(h.sum()) for h in hits],
           removed_pos_rate=float(y[removed].mean()), base_pos_rate=float(y.mean()))
print(res, flush=True)
if len(E) < 200 or res['pos'] < 50 or res['neg'] < 50 or res['sessions'] < 50:
    res['verdict'] = 'INCONCLUSIVE (count gate)'
else:
    base, purge, ctrl = np.zeros(n), np.zeros(n), np.zeros((20, n))
    for (a, b), h in zip(folds, hits):
        base[b] = fitpred(a, b)
    res['auc_base_all'] = float(roc_auc_score(y, base))
    assert abs(res['auc_base_all'] - 0.6189) <= 0.002, res['auc_base_all']
    for (a, b), h in zip(folds, hits):
        purge[b] = fitpred(a[~h], b)
    for s in range(20):
        rng = np.random.default_rng(s)
        for (a, b), h in zip(folds, hits):
            drop = rng.choice(np.where(~h)[0], int(h.sum()), replace=False)
            ctrl[s, b] = fitpred(np.delete(a, drop), b)
        print('seed', s, flush=True)
    auc = lambda x, i: roc_auc_score(y[i], x[i])
    ca = [float(auc(c, E)) for c in ctrl]
    delta = float(np.mean(ca) - auc(purge, E))
    us = np.unique(sid[E])
    idx = {s: E[sid[E] == s] for s in us}
    rng, d = np.random.default_rng(0), []
    for _ in range(1000):
        i = np.concatenate([idx[s] for s in rng.choice(us, len(us))])
        if y[i].min() != y[i].max():
            d.append(np.mean([auc(c, i) for c in ctrl]) - auc(purge, i))
    ci = [float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))]
    res.update(auc_base_exposed=float(auc(base, E)), auc_purge_exposed=float(auc(purge, E)), auc_ctrl_mean=float(np.mean(ca)),
               auc_ctrl_range=[min(ca), max(ca)], delta=delta, ci=ci, reps=len(d))
    res['verdict'] = ('INCONCLUSIVE (concentration)' if res['top_ask_share'] > 0.40 else
                      'KEEP' if delta >= 0.05 and ci[0] > 0 else 'DROP' if ci[1] < 0.05 else 'INCONCLUSIVE')
json.dump(res, open(out, 'w'), indent=1)
print(json.dumps(res, indent=1))
