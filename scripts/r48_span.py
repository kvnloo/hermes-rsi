import json, collections, statistics
from datetime import datetime
W = '/Volumes/sandbox/tek/rsi-lab/work/velocity/'
c = json.load(open(W + 'harness.json'))['cutoff']
by = collections.defaultdict(list)
for l in open(W + 'turns.jsonl'):
    r = json.loads(l); by[r['sid']].append(r['started'])
def t(s): return datetime.fromisoformat(s.replace('Z', '+00:00')).timestamp()
test = {k: sorted(v) for k, v in by.items() if min(v) >= c}
print('cutoff', c, 'test sessions', len(test))
sp = [t(v[-1]) - t(v[0]) for v in test.values() if len(v) >= 2]
print('sessions >=2 turns', len(sp))
sp.sort()
q = statistics.quantiles(sp, n=4)
print('median', statistics.median(sp), 'IQR', q[0], q[2], 'share<60s', sum(x < 60 for x in sp) / len(sp))
b = collections.Counter()
for x in sp:
    b['<1m' if x < 60 else '1-10m' if x < 600 else '10-60m' if x < 3600 else '1-6h' if x < 21600 else '>6h'] += 1
print({k: round(v / len(sp), 3) for k, v in b.items()}, dict(b))
