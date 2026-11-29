import os
os.environ['HF_HUB_OFFLINE'] = '1'; os.environ['TRANSFORMERS_OFFLINE'] = '1'
import sqlite3, re, collections, json, sys
import numpy as np
from scipy.stats import spearmanr
from sklearn.linear_model import Ridge
sys.path.insert(0, '/Volumes/sandbox/tek/rsi-lab/wt/velocity/sidecar')
INJ = re.compile(r"^\s*\[(your active task list|context|system|note|important)", re.I)
STRICT = ('gui', 'tui', 'desktop', 'local')
SNAP = 1795984893
c = sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro", uri=True)
src = dict(c.execute("select id,source from sessions"))
S = collections.defaultdict(list); post = collections.defaultdict(list)
for sid, role, ts, content in c.execute("select session_id,role,timestamp,content from messages order by timestamp,id"):
    if src.get(sid) in ('cron', 'kanban'): continue
    (S if ts <= SNAP else post)[sid].append((role, ts, content if isinstance(content, str) else str(content)))


def asks(m, strict_filters):
    out = []; seen = set(); bounds = []
    for i, (r, ts, t) in enumerate(m):
        if r == 'user' and not INJ.match(t) and t not in seen:
            seen.add(t); bounds.append(i)
    for k, i in enumerate(bounds):
        j = bounds[k+1] if k+1 < len(bounds) else len(m)
        seg = m[i+1:j]; a = [x[1] for x in seg if x[0] == 'assistant']
        if not a: continue
        gap = max([b[1]-a_[1] for a_, b in zip(m[i:j], m[i+1:j])] or [0])
        gapflag = 1790 <= gap <= 1810
        if strict_filters:
            if k+1 == len(bounds): continue
            hasinj = any(x[0] == 'user' and INJ.match(x[2]) for x in seg)
            hasdup = any(x[0] == 'user' and not INJ.match(x[2]) for x in seg)
            if gapflag or hasinj or hasdup: continue
        out.append((m[i][1], m[i][2], max(a)-m[i][1], gapflag))
    return out


clean = []
for sid, m in S.items():
    if src.get(sid) not in STRICT: continue
    for r in asks(m, True): clean.append((sid,)+r)
sess = {}
for sid, ts, *_ in clean: sess[sid] = min(sess.get(sid, 1e18), ts)
order = sorted(sess, key=sess.get); ntest = max(1, int(round(0.2*len(order)))); test_s = set(order[-ntest:])
tr = [r for r in clean if r[0] not in test_s]
print('train', len(tr), 'sessions', len(set(r[0] for r in tr)))
c2 = sqlite3.connect("file:/Users/kvn/.hermes/profiles/poteto/state.db?mode=ro", uri=True)
src2 = dict(c2.execute("select id,source from sessions")); P = collections.defaultdict(list)
for sid, role, ts, content in c2.execute("select session_id,role,timestamp,content from messages order by timestamp,id"):
    if src2.get(sid) in ('cron', 'kanban'): continue
    P[sid].append((role, ts, content if isinstance(content, str) else str(content)))
te = []
for sid, m in P.items():
    if src2.get(sid) not in STRICT: continue
    for r in asks(m, False): te.append((sid,)+r)
trtxt = set(r[2] for r in tr)
te = [r for r in te if r[2] not in trtxt]
isgap = np.array([r[4] for r in te])
print('poteto test n', len(te), 'sessions', len(set(r[0] for r in te)), 'gap', int(isgap.sum()))
from rsi_sidecar.model import encode
Etr = encode([r[2][:1000] for r in tr]); Ete = encode([r[2][:1000] for r in te])
L = lambda R: np.log1p([len(r[2]) for r in R])[:, None]
ytr = np.log1p([r[3] for r in tr]); yte = np.log1p([r[3] for r in te])
pb = Ridge(alpha=10000).fit(L(tr), ytr).predict(L(te))
pv = Ridge(alpha=10).fit(np.hstack([Etr, L(tr)]), ytr).predict(np.hstack([Ete, L(te)]))
tsess = np.array([r[0] for r in te]); us = sorted(set(tsess)); rng = np.random.default_rng(0)
res = {}
for lab, m in (('primary', np.ones(len(te), bool)), ('nongap', ~isgap)):
    if m.sum() < 10:
        res[lab] = dict(n=int(m.sum())); print(lab, res[lab]); continue
    b = spearmanr(pb[m], yte[m]).correlation; v = spearmanr(pv[m], yte[m]).correlation
    idx = {s: np.where((tsess == s) & m)[0] for s in us}; d = []
    for _ in range(2000):
        ii = np.concatenate([idx[s] for s in rng.choice(us, len(us))])
        if len(ii) < 10: continue
        d.append(spearmanr(pv[ii], yte[ii]).correlation - spearmanr(pb[ii], yte[ii]).correlation)
    res[lab] = dict(n=int(m.sum()), base=round(b, 4), var=round(v, 4), delta=round(v-b, 4), ci=np.percentile(d, [2.5, 97.5]).round(3).tolist())
    print(lab, res[lab])
json.dump(res, open('/Volumes/sandbox/tek/rsi-lab/wt/velocity/results/r60.json', 'w'), indent=1)
