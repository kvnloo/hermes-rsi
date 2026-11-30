import json, sys
import numpy as np, scipy.sparse as sp
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold
work = sys.argv[1]
cut = json.load(open(work + '/harness.json'))['cutoff'][:19]
L = json.load(open(work + '/labels.json'))
R = [json.loads(l) for l in open(work + '/turns.jsonl')]
R = [r for r in R if r['key'] in L and r['started'][:19] < cut]
R.sort(key=lambda r: r['started'])
y = np.array([L[r['key']] for r in R]); sid = np.array([r['sid'] for r in R])
mk = lambda: TfidfVectorizer(analyzer='char_wb', ngram_range=(2, 4), min_df=3, max_features=60000, sublinear_tf=True)
def fitpred(a, b):
    v1, v2 = mk().fit([R[i]['ask'][:2000] for i in a]), mk().fit([R[i]['reply'][-1000:] for i in a])
    f = lambda ix: sp.hstack([v1.transform([R[i]['ask'][:2000] for i in ix]), v2.transform([R[i]['reply'][-1000:] for i in ix])]).tocsr()
    return LogisticRegression(C=0.3, max_iter=2000, class_weight='balanced').fit(f(a), y[a]).decision_function(f(b))
n = len(R); blk = np.minimum(np.arange(n) * 5 // n, 4)
# (a) session-grouped 5-fold CV score for every row
sg = np.zeros(n)
for a, b in GroupKFold(5).split(np.zeros(n), y, sid): sg[b] = fitpred(a, b)
# (b) forward chaining: blocks 1..4 scored by training on strictly earlier blocks, dropping sessions that straddle
sf = np.full(n, np.nan)
for k in range(1, 5):
    te = np.where(blk == k)[0]; tes = set(sid[te])
    a = np.array([i for i in np.where(blk < k)[0] if sid[i] not in tes]); sf[te] = fitpred(a, te)
m = blk >= 1
def auc(s, ix): return roc_auc_score(y[ix], s[ix])
rows = np.where(m)[0]
us = np.unique(sid[rows]); ix = {u: rows[sid[rows] == u] for u in us}
rng = np.random.default_rng(0); d = []
for _ in range(1000):
    i = np.concatenate([ix[u] for u in rng.choice(us, len(us))])
    if y[i].min() == y[i].max(): continue
    d.append(auc(sg, i) - auc(sf, i))
out = dict(n_train=n, pos=int(y.sum()), sessions=int(len(np.unique(sid))), grouped_all=auc(sg, np.arange(n)),
  block0_grouped=auc(sg, np.where(blk == 0)[0]), grouped_blocks1_4=auc(sg, rows), forward_blocks1_4=auc(sf, rows),
  per_block_grouped=[auc(sg, np.where(blk == k)[0]) for k in range(5)], per_block_forward=[auc(sf, np.where(blk == k)[0]) for k in range(1, 5)],
  delta_grouped_minus_forward=auc(sg, rows) - auc(sf, rows), ci=[float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))],
  block_start=[R[int(np.where(blk == k)[0][0])]['started'][:10] for k in range(5)])
json.dump(out, open('results/r74_out.json', 'w'), indent=1); print(json.dumps(out, indent=1))
