import sqlite3, hashlib
import numpy as np
from sklearn.linear_model import Ridge
from sklearn.model_selection import cross_val_predict
from sklearn.metrics import roc_auc_score
from sentence_transformers import SentenceTransformer

rows = []
for p in ['tek', 'poteto', 'pc']:
    c = sqlite3.connect("file:/Users/kvn/.hermes/profiles/%s/state.db?mode=ro" % p, uri=True)
    S = {r[0]: [r[0], r[1], r[2], r[3] or '', r[4] or 0, r[5] or 0, r[6] or 0, r[7] or 0, r[8]]
         for r in c.execute("select id,parent_session_id,source,model,input_tokens,output_tokens,cache_write_tokens,estimated_cost_usd,started_at from sessions")}
    tok = {k: v[4] + v[5] + v[6] for k, v in S.items()}
    cost = {k: v[7] for k, v in S.items()}
    for k, v in S.items():
        pa = v[1]
        if pa and pa in S:
            tok[pa] += tok[k]
            cost[pa] += cost[k]
    for k, v in S.items():
        if v[1] and v[1] in S:
            continue
        if v[2] not in ('kanban', 'oneshot') or tok[k] <= 0:
            continue
        ms = list(c.execute("select content from messages where session_id=? and role='user' order by timestamp", (k,)))
        if len(ms) != 1 or not ms[0][0]:
            continue
        rows.append(dict(ask=ms[0][0], src=v[2], model=v[3], tok=tok[k], cost=cost[k], t=v[8]))
rows.sort(key=lambda r: r['t'])
seen, D = set(), []
for r in rows:
    h = hashlib.md5(r['ask'][:300].encode()).hexdigest()
    if h in seen:
        continue
    seen.add(h)
    D.append(r)
print('dedup n', len(D))
cut = int(len(D) * 0.7)
trn, te = D[:cut], D[cut:]
thr = np.percentile([r['tok'] for r in trn], 90)
pos = np.array([r['tok'] >= thr for r in te]).astype(int)
print('train', len(trn), 'test', len(te), 'pos', pos.sum(), 'thr', thr)
if len(te) < 150 or pos.sum() < 15:
    print('BAR NOT MET: INCONCLUSIVE')
    raise SystemExit
m = SentenceTransformer('all-MiniLM-L6-v2', device='cpu')
E = m.encode([r['ask'][:512] for r in D], batch_size=64, show_progress_bar=False)
srcs = sorted(set(r['src'] for r in D))
mods = sorted(set(r['model'] for r in D))


def base(i):
    r = D[i]
    return [np.log1p(len(r['ask']))] + [float(r['src'] == s) for s in srcs] + [float(r['model'] == x) for x in mods]


idx_tr = list(range(cut))
idx_te = list(range(cut, len(D)))
Xb = np.array([base(i) for i in range(len(D))])
Xv = np.hstack([Xb, E])
y = np.log1p([r['tok'] for r in trn])
sc = {}
for name, X in (('base', Xb), ('var', Xv)):
    best = None
    for a in (0.1, 1, 10, 100):
        pr = cross_val_predict(Ridge(alpha=a), X[idx_tr], y, cv=5)
        e = np.mean((pr - y) ** 2)
        if best is None or e < best[0]:
            best = (e, a)
    mdl = Ridge(alpha=best[1]).fit(X[idx_tr], y)
    sc[name] = mdl.predict(X[idx_te])
    print(name, 'alpha', best[1], 'cv mse %.3f' % best[0])
s0, s1 = sc['base'], sc['var']
rng = np.random.default_rng(0)
d = []
for _ in range(2000):
    i = rng.integers(0, len(pos), len(pos))
    if pos[i].min() == pos[i].max():
        continue
    d.append(roc_auc_score(pos[i], s1[i]) - roc_auc_score(pos[i], s0[i]))


def rec(s):
    n = len(s) // 10
    return pos[np.argsort(-s)[:n]].sum() / pos.sum()


print('AUC base %.3f var %.3f delta %.3f CI %s' % (roc_auc_score(pos, s0), roc_auc_score(pos, s1),
      roc_auc_score(pos, s1) - roc_auc_score(pos, s0), np.percentile(d, [2.5, 97.5]).round(3)))
print('recall10 base %.3f var %.3f' % (rec(s0), rec(s1)))
sr = np.array([r['src'] for r in te])
for s in srcs:
    mk = sr == s
    if pos[mk].sum() >= 3 and (1 - pos[mk]).sum() >= 3:
        print('src', s, 'n', mk.sum(), 'pos', pos[mk].sum(), 'AUC base %.3f var %.3f' % (roc_auc_score(pos[mk], s0[mk]), roc_auc_score(pos[mk], s1[mk])))
    else:
        print('src', s, 'n', mk.sum(), 'pos', pos[mk].sum(), 'too few')
cs = np.array([r['cost'] for r in te])
pm = cs > 0
print('priced test', pm.sum())
if pm.sum() >= 50:
    th = np.percentile([r['cost'] for r in trn if r['cost'] > 0], 90)
    pc = (cs[pm] >= th).astype(int)
    if 3 <= pc.sum() < len(pc) - 3:
        print('USD priced AUC base %.3f var %.3f pos %d' % (roc_auc_score(pc, s0[pm]), roc_auc_score(pc, s1[pm]), pc.sum()))
