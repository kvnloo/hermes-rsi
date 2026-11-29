# POST-HOC checks for r51 (not in prereg). Imports r51_run data build by exec of its head.
import re, sys
src = open('/Volumes/sandbox/tek/rsi-lab/wt/tokenomics/scripts/r51_run.py').read()
head = src.split("s0, s1 = sc['base'], sc['var']")[0]
exec(head)
from collections import Counter
INJ = re.compile(r"^\s*\[(your active task list|context|system|note|important)", re.I)
print('POST-HOC')
print('INJ match in dedup set:', sum(bool(INJ.match(r['ask'])) for r in D), 'of', len(D))
for r in [x for x in D if x['src'] == 'kanban'][:5]:
    print('---', repr(r['ask'][:300]))
s0, s1 = sc['base'], sc['var']
En = E / np.linalg.norm(E, axis=1, keepdims=True)
mx = (En[idx_te] @ En[idx_tr].T).max(axis=1)
print('max-cos quantiles', np.percentile(mx, [10, 50, 90]).round(3))
for thr_c in (0.9,):
    m = mx < thr_c
    p = pos[m]
    print('below cos', thr_c, 'n', m.sum(), 'pos', p.sum())
    if p.sum() >= 3:
        d = []
        rng = np.random.default_rng(1)
        for _ in range(2000):
            i = rng.integers(0, len(p), len(p))
            if p[i].min() == p[i].max():
                continue
            d.append(roc_auc_score(p[i], s1[m][i]) - roc_auc_score(p[i], s0[m][i]))
        print('AUC base %.3f var %.3f CI %s' % (roc_auc_score(p, s0[m]), roc_auc_score(p, s1[m]), np.percentile(d, [2.5, 97.5]).round(3)))
print('model mix train', Counter(r['model'] for r in trn).most_common(4))
print('model mix test', Counter(r['model'] for r in te).most_common(4))
mo = np.array([r['model'] == 'claude-opus-5-5' for r in te])
p = pos[mo]
print('opus-only test n', mo.sum(), 'pos', p.sum())
if p.sum() >= 3:
    print('AUC base %.3f var %.3f' % (roc_auc_score(p, s0[mo]), roc_auc_score(p, s1[mo])))
