import json, collections
W = '/Volumes/sandbox/tek/rsi-lab/work/failures/'
rows = [json.loads(l) for l in open(W + 'turns.jsonl')]
L = json.load(open(W + 'labels.json'))
cut = '2026-11-13T00:14:42'
c = collections.Counter()
for r in rows:
    y = L.get(r['key'])
    side = 'post' if r['started'] >= cut else 'pre'
    c[(side, r['started'][:7], r['agent'], 'unl' if y is None else y)] += 1
for k in sorted(c, key=str):
    print(k, c[k])
print('sids pos pre', len(set(r['sid'] for r in rows if L.get(r['key']) == 1 and r['started'] < cut)))
