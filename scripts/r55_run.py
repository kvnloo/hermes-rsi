import os
os.environ['HF_HUB_OFFLINE'] = '1'; os.environ['TRANSFORMERS_OFFLINE'] = '1'
import sqlite3, re, collections, json, sys, time
import numpy as np
from scipy.stats import spearmanr
from sklearn.linear_model import Ridge
from sklearn.model_selection import GroupKFold, cross_val_predict
sys.path.insert(0, '/Volumes/sandbox/tek/rsi-lab/wt/velocity/sidecar')
INJ = re.compile(r"^\s*\[(your active task list|context|system|note|important)", re.I)
STRICT = ('gui', 'tui', 'desktop', 'local')
SNAP = time.time()
c = sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro", uri=True)
src = dict(c.execute("select id,source from sessions"))
S = collections.defaultdict(list); nrows = 0
for sid, role, ts, content in c.execute("select session_id,role,timestamp,content from messages where timestamp<=? order by timestamp,id", (SNAP,)):
    if src.get(sid) in ('cron', 'kanban'): continue
    nrows += 1
    S[sid].append((role, ts, content if isinstance(content, str) else str(content)))
rows = []; strict_n = 0
for sid, m in S.items():
    if src.get(sid) not in STRICT: continue
    seen = set(); bounds = []
    for i, (r, ts, t) in enumerate(m):
        if r == 'user' and not INJ.match(t) and t not in seen:
            seen.add(t); bounds.append(i)
    for k, i in enumerate(bounds):
        j = bounds[k+1] if k+1 < len(bounds) else len(m)
        seg = m[i+1:j]
        a = [x[1] for x in seg if x[0] == 'assistant']
        if not a: continue
        strict_n += 1
        if k+1 == len(bounds): continue
        hasinj = any(x[0] == 'user' and INJ.match(x[2]) for x in seg)
        hasdup = any(x[0] == 'user' and not INJ.match(x[2]) for x in seg)
        gap = max([b[1]-a_[1] for a_, b in zip(m[i:j], m[i+1:j])] or [0])
        if 1790 <= gap <= 1810 or hasinj or hasdup: continue
        rows.append((sid, m[i][1], m[i][2], max(a)-m[i][1]))
print('messages', nrows, 'SNAP', SNAP, 'strict asks w/ reply', strict_n, '(r50 strict 2862 incl last)', 'clean nonlast', len(rows), '(r50 clean 2197 incl last)')
sess = {}
for sid, ts, *_ in rows: sess[sid] = min(sess.get(sid, 1e18), ts)
order = sorted(sess, key=sess.get)
ntest = max(1, int(round(0.2*len(order))))
test_s = set(order[-ntest:])
tr = [r for r in rows if r[0] not in test_s]; te = [r for r in rows if r[0] in test_s]
print('train n', len(tr), 'sessions', len(order)-ntest, 'test n', len(te), 'sessions', ntest)
trtxt = set(r[2] for r in tr)
unseen = np.array([r[2] not in trtxt for r in te])
print('test exact repeats of train', int((~unseen).sum()), 'unseen', int(unseen.sum()))
from rsi_sidecar.model import encode
import torch
from rsi_sidecar import model as M
Mtr = encode([r[2][:1000] for r in tr]); Mte = encode([r[2][:1000] for r in te])
blob = torch.load('/Volumes/sandbox/tek/rsi-lab/work/velocity/models/20261120-014223/model.pt', weights_only=True)
wm = M.WorldModel(blob['in_dim']); wm.load_state_dict(blob['state']); wm.eval()
print('jepa in_dim', blob['in_dim'], 'arm', blob.get('arm'), 'ask emb dim', Mtr.shape[1])
def lat(E):
    x = np.zeros((len(E), blob['in_dim']), dtype=np.float32); x[:, :E.shape[1]] = E
    with torch.no_grad(): return wm.encoder(torch.tensor(x)).numpy()
Jtr, Jte = lat(Mtr), lat(Mte)
L = lambda R: np.log1p([len(r[2]) for r in R])[:, None]
ytr = np.log1p([r[3] for r in tr]); yte = np.log1p([r[3] for r in te])
gtr = np.array([r[0] for r in tr])
preds = {}
arms = (('base', L(tr), L(te)), ('minilm', np.hstack([Mtr, L(tr)]), np.hstack([Mte, L(te)])),
        ('jepa', np.hstack([Jtr, L(tr)]), np.hstack([Jte, L(te)])),
        ('both', np.hstack([Mtr, Jtr, L(tr)]), np.hstack([Mte, Jte, L(te)])))
for name, Xtr, Xte in arms:
    best = None
    for al in (1, 10, 100, 1000, 10000):
        p = cross_val_predict(Ridge(alpha=al), Xtr, ytr, cv=GroupKFold(5), groups=gtr)
        mse = np.mean((p-ytr)**2)
        if best is None or mse < best[0]: best = (mse, al)
    preds[name] = Ridge(alpha=best[1]).fit(Xtr, ytr).predict(Xte)
    print(name, 'alpha', best[1], 'cv mse %.4f' % best[0])
tsess = np.array([r[0] for r in te]); us = sorted(set(tsess))
res = {}
for lab, m in (('primary_unseen', unseen), ('secondary_all', np.ones(len(te), bool))):
    idx = {s: np.where((tsess == s) & m)[0] for s in us}
    rho = lambda n, ii: spearmanr(preds[n][ii], yte[ii]).correlation
    r = {n: round(rho(n, np.where(m)[0]), 4) for n in preds}
    out = dict(n=int(m.sum()), rho=r)
    for x, y in (('jepa', 'minilm'), ('jepa', 'base'), ('both', 'minilm')):
        d = []; rg = np.random.default_rng(0)
        for _ in range(2000):
            ii = np.concatenate([idx[s] for s in rg.choice(us, len(us))])
            if len(ii) < 10: continue
            d.append(rho(x, ii) - rho(y, ii))
        out[x+'-'+y] = [round(r[x]-r[y], 4), np.percentile(d, [2.5, 97.5]).round(3).tolist()]
    res[lab] = out; print(lab, out)
json.dump(res, open('/Volumes/sandbox/tek/rsi-lab/wt/velocity/results/r55.json', 'w'), indent=1)
