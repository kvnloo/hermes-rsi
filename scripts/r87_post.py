"""POST HOC, counts only (no refit): what are the exposed asks in r87_purge? usage: r87_post.py <work> <out.json>"""
import collections
import json
import re
import sys

import numpy as np
from sklearn.model_selection import GroupKFold

work, out = sys.argv[1], sys.argv[2]
cut = json.load(open(work + '/harness.json'))['cutoff'][:19]
L = json.load(open(work + '/labels.json'))
R = [json.loads(l) for l in open(work + '/turns.jsonl')]
R = sorted((r for r in R if r['key'] in L and r['started'][:19] < cut), key=lambda r: r['started'])
y = np.array([L[r['key']] for r in R])
sid = np.array([r['sid'] for r in R])
ask = [re.sub(r"\W+", " ", r['ask'].lower()).strip() for r in R]
E = []
for a, b in GroupKFold(5).split(np.zeros(len(R)), y, sid):
    tr = {ask[i] for i in a} - {''}
    E += [int(i) for i in b if ask[i] in tr]
G = collections.defaultdict(list)
for i in E:
    G[ask[i]].append(i)
top = sorted(G.items(), key=lambda kv: -len(kv[1]))
bands = {}
for lo, hi in ((0, 40), (40, 200), (200, 10**9)):
    ix = [i for i in E if lo <= len(ask[i]) < hi]
    bands[f'{lo}-{hi}'] = dict(rows=len(ix), pos_rate=float(y[ix].mean()) if ix else None)
top10 = [dict(head=k[:80], chars=len(k), rows=len(v), pos_rate=float(y[v].mean()), sessions=len(set(sid[v])))
         for k, v in top[:10]]
res = dict(exposed=len(E), distinct=len(G), bands=bands, top10=top10)
json.dump(res, open(out, 'w'), indent=1)
print(json.dumps(res, indent=1))
