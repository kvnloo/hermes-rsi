"""r61: does observed per-ask latency track a next-message redirect (r5 surrogate, judge-label trained, thr 0.5)?
usage: python -I r61_run.py count|run. count = marginals only (events, sessions), no latency-outcome association."""
import json, re, sys, sqlite3, collections, random
from pathlib import Path
import numpy as np
from scipy.sparse import hstack
from scipy.stats import spearmanr
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

mode = sys.argv[1]
work = Path('/Volumes/sandbox/tek/rsi-lab/work/velocity')
SNAP = 1795984893  # asks after this reserved for the P12 measurement
cut = json.loads((work / 'harness.json').read_text())['cutoff']
lab = json.loads((work / 'labels.json').read_text())
rs = [json.loads(l) for l in open(work / 'turns.jsonl')]
rs = [r for r in rs if r['key'] in lab and r.get('next')]
tr = [r for r in rs if r['started'] < cut]
txt = lambda R: [r['next'][:1500] for r in R]
wv = TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True)
cv = TfidfVectorizer(analyzer='char_wb', ngram_range=(2, 5), min_df=3, sublinear_tf=True, max_features=60000)
X = hstack([wv.fit_transform(txt(tr)), cv.fit_transform(txt(tr))]).tocsr()
lr = LogisticRegression(C=3, max_iter=2000, class_weight='balanced').fit(X, np.array([lab[r['key']] for r in tr]))


def red(t):
    return float(lr.predict_proba(hstack([wv.transform([t[:1500]]), cv.transform([t[:1500]])]).tocsr())[0, 1])


INJ = re.compile(r"^\s*\[(your active task list|context|system|note|important)", re.I)
STRICT = ('gui', 'tui', 'desktop', 'local')
c = sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro", uri=True)
src = dict(c.execute("select id,source from sessions"))
S = collections.defaultdict(list)
for sid, role, ts, content in c.execute("select session_id,role,timestamp,content from messages where timestamp<=? order by timestamp,id", (SNAP,)):
    if src.get(sid) in ('cron', 'kanban'):
        continue
    S[sid].append((role, ts, content if isinstance(content, str) else str(content)))
rows = []
for sid, m in S.items():
    if src.get(sid) not in STRICT:
        continue
    seen = set(); b = []
    for i, (r, ts, t) in enumerate(m):
        if r == 'user' and not INJ.match(t) and t not in seen:
            seen.add(t); b.append(i)
    for k, i in enumerate(b):
        if k + 1 == len(b):
            continue
        j = b[k + 1]; seg = m[i + 1:j]
        a = [x[1] for x in seg if x[0] == 'assistant']
        if not a:
            continue
        hasinj = any(x[0] == 'user' and INJ.match(x[2]) for x in seg)
        hasdup = any(x[0] == 'user' and not INJ.match(x[2]) for x in seg)
        gap = max([q[1] - p[1] for p, q in zip(m[i:j], m[i + 1:j])] or [0])
        if 1790 <= gap <= 1810 or hasinj or hasdup:
            continue
        rows.append((sid, m[i][1], m[i][2], max(a) - m[i][1], m[j][2]))
y = np.array([red(r[4]) >= 0.5 for r in rows]).astype(int)
sess = np.array([r[0] for r in rows])
lat = np.log1p([r[3] for r in rows]); ln = np.log1p([len(r[2]) for r in rows])
mixed = sum(1 for s in set(sess) if 0 < y[sess == s].sum() < (sess == s).sum())
print('asks', len(rows), 'sessions', len(set(sess)), 'events', int(y.sum()), 'event sessions', len(set(sess[y == 1])), 'mixed sessions', mixed)
if mode == 'count':
    sys.exit()


def stat(idx):
    s = sess[idx]; l = lat[idx]; n = ln[idx]; yy = y[idx].astype(float)

    def d(v):
        o = v.astype(float).copy()
        for u in set(s):
            i = s == u; o[i] -= o[i].mean()
        return o
    dl, dn, dy = d(l), d(n), d(yy)
    b = (dn @ dl) / (dn @ dn + 1e-9)
    return spearmanr(dl - b * dn, dy)[0]


obs = stat(np.arange(len(rows)))
by = collections.defaultdict(list)
for i, s in enumerate(sess):
    by[s].append(i)
ss = list(by); random.seed(0); bs = []
for _ in range(1000):
    pick = [random.choice(ss) for _ in ss]
    bs.append(stat(np.array([i for s in pick for i in by[s]])))
lo, hi = np.percentile(bs, [2.5, 97.5])
raw = spearmanr(lat, y)[0]
print('PRIMARY within-session len-adjusted Spearman(latency, redirect)', round(obs, 3), 'CI', round(lo, 3), round(hi, 3))
print('descriptive raw Spearman', round(raw, 3), 'redirect rate', round(y.mean(), 3))
json.dump(dict(n=len(rows), sessions=len(ss), events=int(y.sum()), primary=obs, ci=[lo, hi], raw=raw),
          open('/Volumes/sandbox/tek/rsi-lab/tracks/velocity/results/r61.json', 'w'))
