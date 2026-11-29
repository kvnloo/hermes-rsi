import json
import numpy as np
from sklearn.linear_model import Ridge
from sklearn.model_selection import cross_val_predict
from sklearn.metrics import roc_auc_score

T = [json.loads(l) for l in open('turns.jsonl')]
e = np.load('emb.npz', allow_pickle=True)
EA = e['ask']
idx = dict((k, i) for i, k in enumerate(e['keys']))
cut = "2026-11-13T00:14:42"
trn = [t for t in T if t['started'] < cut and t['agent'] == 'hermes' and t['key'] in idx]
te = [t for t in T if t['started'] >= cut and t['key'] in idx]
print('train hermes', len(trn), 'test', len(te))


def feats(S, emb):
    L = np.log1p([len(t['ask']) for t in S])[:, None]
    if not emb:
        return L
    return np.hstack([EA[[idx[t['key']] for t in S]], L])


y = np.log1p([len(t['tools']) for t in trn])
k = np.array([len(t['tools']) for t in te])
pos = (k >= 38).astype(int)
print('pos', pos.sum())
sc = {}
for name, emb in (('base', 0), ('var', 1)):
    X = feats(trn, emb)
    best = None
    for a in (0.1, 1, 10, 100):
        p = cross_val_predict(Ridge(alpha=a), X, y, cv=5)
        r = np.mean((p - y) ** 2)
        if best is None or r < best[0]:
            best = (r, a)
    m = Ridge(alpha=best[1]).fit(X, y)
    sc[name] = m.predict(feats(te, emb))
    print(name, 'alpha', best[1])


def rec(s, p):
    n = len(s) // 10
    return p[np.argsort(-s)[:n]].sum() / p.sum()


tra = set(t['ask'] for t in trn)
dd = np.array([t['ask'] not in tra for t in te])
rng = np.random.default_rng(0)
for lab, m in (('all', np.ones(len(te), bool)), ('dedup', dd)):
    s0, s1, p = sc['base'][m], sc['var'][m], pos[m]
    d = []
    for _ in range(2000):
        i = rng.integers(0, len(p), len(p))
        if p[i].min() == p[i].max():
            continue
        d.append(roc_auc_score(p[i], s1[i]) - roc_auc_score(p[i], s0[i]))
    print(lab, 'n', m.sum(), 'pos', p.sum(),
          'AUC base %.3f var %.3f' % (roc_auc_score(p, s0), roc_auc_score(p, s1)),
          'delta CI', np.percentile(d, [2.5, 97.5]).round(3),
          'recall10 base %.3f var %.3f' % (rec(s0, p), rec(s1, p)))
