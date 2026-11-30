"""AMENDED by r87_forward_amend.md (population, gate; set a new END before running).
R87 PREREG (committed before any post-SNAP latency is computed). One-shot forward test of P12 / r51-r52 on tek.
Off harness.json (it joins no tek asks), no labels, no retrain, off-plugin ridge. state.db mode=ro.
Trigger (r66): >=55 strict post-SNAP tek sessions. r66 power arithmetic governs; r67/68 "25" and P12 "100 asks/10
sessions" are superseded.
Seen before prereg (scripts/r87_count.py, counts only): 350 post asks / 92 strict sessions (local 69, gui 22, tui 1),
6 straddling SNAP, top exact-text repeat 3. No post-SNAP latency seen. r52 old-row results are known (r52.json).
Train: exactly r51/r52 clean train rows (ts <= SNAP), ridge alphas fixed base 10000 (log1p len) / var 10 (MiniLM+len).
Pipeline check, asserted before post-SNAP scoring: train n == 1211, and r52 old-test delta reproduced within 0.01.
Test: messages in (SNAP, END], END=1796019127; r52 asks(m, False) (ask-time filters); strict sources; exact text unseen
in r51 train. PRIMARY excludes straddling sessions (any strict message <= SNAP) and sessions with a message in
(END-1800, END] (still running: latency censored). Gate: PRIMARY sessions >=55, else print counts, compute no metric,
holdout not spent.
Metric: Spearman(pred, log1p latency); delta = var - base; session bootstrap 2000, seed 0, 95% percentile; same for
variant alone. KEEP: delta >= 0.05 and delta CI lower > 0 and variant-alone CI lower > 0 (the third condition is
stricter than r66, added because r51's baseline was wrong-signed). DROP: delta CI upper < 0.05 or variant CI upper
<= 0. Else INCONCLUSIVE. Descriptive, no verdict: all post sessions; per source (local, gui+tui).
KEEP means only: ask text ranks wall-clock latency on newer tek asks (not time-to-done, no deploy). One shot."""
import os
os.environ['HF_HUB_OFFLINE'] = '1'; os.environ['TRANSFORMERS_OFFLINE'] = '1'
import sqlite3, re, collections, json, sys
import numpy as np
from scipy.stats import spearmanr
from sklearn.linear_model import Ridge
sys.path.insert(0, '/Volumes/sandbox/tek/rsi-lab/wt/velocity/sidecar')
INJ = re.compile(r"^\s*\[(your active task list|context|system|note|important)", re.I)
STRICT = ('gui', 'tui', 'desktop', 'local'); SNAP = 1795984893; END = 1796019127
c = sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro", uri=True)
src = dict(c.execute("select id,source from sessions"))
S, P = collections.defaultdict(list), collections.defaultdict(list)
for sid, role, ts, t in c.execute("select session_id,role,timestamp,content from messages where timestamp<=? order by timestamp,id", (END,)):
    if src.get(sid) in STRICT: (S if ts <= SNAP else P)[sid].append((role, ts, t if isinstance(t, str) else str(t)))


def asks(m, strict_filters):
    out = []; seen = set(); bounds = []
    for i, (r, ts, t) in enumerate(m):
        if r == 'user' and not INJ.match(t) and t not in seen:
            seen.add(t); bounds.append(i)
    for k, i in enumerate(bounds):
        j = bounds[k+1] if k+1 < len(bounds) else len(m)
        seg = m[i+1:j]; a = [x[1] for x in seg if x[0] == 'assistant']
        if not a: continue
        if strict_filters:
            gap = max([b[1]-a_[1] for a_, b in zip(m[i:j], m[i+1:j])] or [0])
            if k+1 == len(bounds): continue
            hasinj = any(x[0] == 'user' and INJ.match(x[2]) for x in seg)
            hasdup = any(x[0] == 'user' and not INJ.match(x[2]) for x in seg)
            if 1790 <= gap <= 1810 or hasinj or hasdup: continue
        out.append((m[i][1], m[i][2], max(a)-m[i][1]))
    return out


clean = [(sid,)+r for sid, m in S.items() for r in asks(m, True)]
sess = {}
for sid, ts, *_ in clean: sess[sid] = min(sess.get(sid, 1e18), ts)
order = sorted(sess, key=sess.get); ntest = max(1, int(round(0.2*len(order)))); test_s = set(order[-ntest:])
tr = [r for r in clean if r[0] not in test_s]
trtxt = set(r[2] for r in tr)
old = [(sid,)+r for sid, m in S.items() if sid in test_s for r in asks(m, False) if r[1] not in trtxt]
post = [(sid,)+r for sid, m in P.items() for r in asks(m, False) if r[1] not in trtxt]
prim = np.array([r[0] not in S and P[r[0]][-1][1] <= END-1800 and src[r[0]] != 'local' for r in post])
nsess = len(set(r[0] for r, k in zip(post, prim) if k))
counts = dict(train_n=len(tr), train_sessions=len(order)-ntest, old_n=len(old), post_n=len(post),
              post_sessions=len(set(r[0] for r in post)), primary_n=int(prim.sum()), primary_sessions=nsess)
print(counts)
assert len(tr) == 1211, len(tr)
if nsess < 55 or prim.sum() < 490: sys.exit('gate: need >=55 primary sessions and >=490 asks; no metric computed')
from rsi_sidecar.model import encode
L = lambda R: np.log1p([len(r[2]) for r in R])[:, None]
Y = lambda R: np.log1p([r[3] for r in R])
X = lambda R: np.hstack([encode([r[2][:1000] for r in R]), L(R)])
mb = Ridge(alpha=10000).fit(L(tr), Y(tr)); mv = Ridge(alpha=10).fit(X(tr), Y(tr))
od = spearmanr(mv.predict(X(old)), Y(old)).correlation - spearmanr(mb.predict(L(old)), Y(old)).correlation
print('pipeline check old delta', od)
assert abs(od - 0.2398) <= 0.01, od
pb, pv, y = mb.predict(L(post)), mv.predict(X(post)), Y(post)
ts = np.array([r[0] for r in post])


def score(m):
    us = sorted(set(ts[m])); idx = {s: np.where((ts == s) & m)[0] for s in us}; rng = np.random.default_rng(0)
    rho = lambda p, i: spearmanr(p[i], y[i]).correlation
    d, v = [], []
    for _ in range(2000):
        i = np.concatenate([idx[s] for s in rng.choice(us, len(us))])
        a, b = rho(pv, i), rho(pb, i); v.append(a); d.append(a-b)
    q = lambda x: np.nanpercentile(x, [2.5, 97.5]).round(3).tolist()
    return dict(n=int(m.sum()), sessions=len(us), base=round(rho(pb, m), 4), var=round(rho(pv, m), 4),
                delta=round(rho(pv, m)-rho(pb, m), 4), delta_ci=q(d), var_ci=q(v), nan_reps=int(np.isnan(d).sum()))


sr = np.array([src[r[0]] for r in post])
res = dict(counts=counts, old_delta=round(float(od), 4), primary=score(prim), all_post=score(np.ones(len(post), bool)))
for lab, m in (('local_all_post', sr == 'local'), ('typed_all_post', sr != 'local')):
    res[lab] = score(m) if m.sum() >= 10 and len(set(ts[m])) >= 3 else dict(n=int(m.sum()))
p = res['primary']
res['verdict'] = ('KEEP' if p['delta'] >= 0.05 and p['delta_ci'][0] > 0 and p['var_ci'][0] > 0
                  else 'DROP' if p['delta_ci'][1] < 0.05 or p['var_ci'][1] <= 0 else 'INCONCLUSIVE')
json.dump(res, open('/Volumes/sandbox/tek/rsi-lab/wt/velocity/results/r87_out.json', 'w'), indent=1)
print(json.dumps(res, indent=1))
