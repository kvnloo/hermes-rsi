import json, collections, ast, statistics
W = '/Volumes/sandbox/tek/rsi-lab/work/velocity/'
h = json.load(open(W + 'harness.json'))
print({k: (type(v).__name__, len(v) if hasattr(v, '__len__') else v) for k, v in h.items()})
test = None
for k in ('test_sids', 'test', 'test_sessions'):
    if k in h:
        test = set(h[k]); print('test key', k); break
rows = [json.loads(l) for l in open(W + 'turns.jsonl')]
by = collections.defaultdict(list)
for r in rows:
    by[r['sid']].append(r)
RUN = {'Bash', 'bash', 'terminal', 'execute_code', 'process'}
def runs(r):
    t = r['tools']
    if isinstance(t, str):
        try: t = ast.literal_eval(t)
        except Exception: t = []
    return any(x in RUN for x in t)
def stats(sids):
    n = 0; first = []
    for s in sids:
        ts = sorted(by[s], key=lambda r: r['started'])
        idx = [i for i, r in enumerate(ts) if runs(r)]
        if idx:
            n += 1; first.append(idx[0] + 1)
    return len(sids), n, (statistics.median(first) if first else None), collections.Counter(min(x, 6) for x in first)
print('all sessions', stats(list(by)))
c=h['cutoff']; print('cutoff',c)
test={k for k,v in by.items() if min(r['started'] for r in v)>=c}
if test is not None:
    print('test sessions', stats([s for s in by if s in test]))
