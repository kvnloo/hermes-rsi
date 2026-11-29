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



clean = []; full = []
for sid, m in S.items():
    if src.get(sid) not in STRICT: continue
    for r in asks(m, True): clean.append((sid,)+r)
    for r in asks(m, False): full.append((sid,)+r)
sess = {}
for sid, ts, *_ in clean: sess[sid] = min(sess.get(sid, 1e18), ts)
order = sorted(sess, key=sess.get); ntest = max(1, int(round(0.2*len(order)))); test_s = set(order[-ntest:])
trs = order[:-ntest]; assert not (set(trs) & test_s); print('train sessions', len(trs), 'test', len(test_s))
trset = set(trs)
cl = [r for r in clean if r[0] in trset]; fu = [r for r in full if r[0] in trset]
assert not any(r[0] in test_s for r in cl+fu)
from rsi_sidecar.model import encode
Efu = dict(zip([id(r) for r in fu], encode([r[2][:1000] for r in fu])))
chunks = np.array_split(np.arange(len(trs)), 5); csess = [[trs[i] for i in c] for c in chunks]
L = lambda R: np.log1p([len(r[2]) for r in R])[:, None]
Y = lambda R: np.log1p([r[3] for r in R])
def X(R, E, var): return np.hstack([np.array([E[id(r)] for r in R]), L(R)]) if var else L(R)
def best(fitS, var):
    k = int(len(fitS)*0.75); a, b = set(fitS[:k]), set(fitS[k:])
    A = [r for r in fu if r[0] in a]; B = [r for r in fu if r[0] in b]
    grid = [1, 10, 100, 1000, 10000] if var else [1, 100, 10000, 1e6]; bs = None
    for al in grid:
        p = Ridge(alpha=al).fit(X(A, Efu, var), Y(A)).predict(X(B, Efu, var)); sc = spearmanr(p, Y(B)).correlation
        if bs is None or sc >= bs[0]: bs = (sc, al)
    return bs[1]
out = []; merged = []; pend = []
for k in range(1, 5):
    pend.append(k); evS = set(s for j in pend for s in csess[j]); fitS = [s for c in csess[:pend[0]] for s in c]
    fitset = set(fitS); trtxt = set(r[2] for r in fu if r[0] in fitset)
    ev = [r for r in fu if r[0] in evS and r[2] not in trtxt]
    if len(evS) < 10 or len(ev) < 50: print('merge fold', pend, len(evS), len(ev)); continue
    fit = [r for r in fu if r[0] in fitset]; ev0 = min(r[1] for r in fu if r[0] in evS); print('fit rows with ts > earliest eval ask:', sum(1 for r in fit if r[1] > ev0), 'of', len(fit))
    ab = best(fitS, False); av = best(fitS, True)
    pb = Ridge(alpha=ab).fit(X(fit, Efu, False), Y(fit)).predict(X(ev, Efu, False))
    pv = Ridge(alpha=av).fit(X(fit, Efu, True), Y(fit)).predict(X(ev, Efu, True))
    y = Y(ev); b = spearmanr(pb, y).correlation; v = spearmanr(pv, y).correlation
    print('fold', pend, 'fit sess', len(fitS), 'fit rows', len(fit), 'eval sess', len(evS), 'n', len(ev), 'alphas', ab, av, 'base %.3f var %.3f delta %+.3f' % (b, v, v-b))
    merged.append(dict(folds=list(pend), n=len(ev), base=float(b), var=float(v), delta=float(v-b), ab=ab, av=av))
    out.append((ev, pb, pv, y)); pend = []
ES = np.concatenate([[r[0] for r in o[0]] for o in out]); PB = np.concatenate([o[1] for o in out]); PV = np.concatenate([o[2] for o in out]); YY = np.concatenate([o[3] for o in out])
us = sorted(set(ES)); rng = np.random.default_rng(0)
def dl(ii): return spearmanr(PV[ii], YY[ii]).correlation - spearmanr(PB[ii], YY[ii]).correlation
d0 = dl(np.arange(len(ES)))
idx = {s: np.where(ES == s)[0] for s in us}
d = [dl(np.concatenate([idx[s] for s in rng.choice(us, len(us))])) for _ in range(2000)]
ci = np.percentile(d, [2.5, 97.5]).round(3).tolist()
big = max(us, key=lambda s: len(idx[s])); keep = np.where(ES != big)[0]; dd = dl(keep)
res = dict(pooled_n=int(len(ES)), sessions=len(us), base=float(spearmanr(PB, YY).correlation), var=float(spearmanr(PV, YY).correlation), delta=float(d0), ci=ci, drop_largest_session_delta=float(dd), largest_share=len(idx[big])/len(ES), folds=merged)
print(json.dumps(res, indent=1))
json.dump(res, open('/Volumes/sandbox/tek/rsi-lab/wt/velocity/results/r53_post.json', 'w'), indent=1)
npost = sum(len(asks(m, False)) for sid, m in post.items() if src.get(sid) in STRICT)
npsess = sum(1 for sid, m in post.items() if src.get(sid) in STRICT and asks(m, False))
print('post-SNAP strict asks (count only)', npost, 'sessions', npsess)

c2 = sqlite3.connect("file:/Users/kvn/.hermes/profiles/poteto/state.db?mode=ro", uri=True)
print('poteto sessions', c2.execute("select count(*) from sessions").fetchone(), 'user msgs', c2.execute("select count(*) from messages where role='user'").fetchone())
