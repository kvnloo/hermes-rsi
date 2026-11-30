import json, re, collections
W = '/Volumes/sandbox/tek/rsi-lab/work/velocity/'
CUT = '2026-11-13T00:14:42'
r = [json.loads(l) for l in open(W + 'turns.jsonl')]
lab = json.load(open(W + 'labels.json'))
print(type(lab).__name__, len(lab), list(lab.items())[:1] if isinstance(lab, dict) else lab[:1])
tc = collections.defaultdict(collections.Counter)
for x in r:
    for t in set(x['tools']):
        tc[x['agent']][t] += 1
for a in ('hermes', 'omp', 'codex', 'claude'):
    print(a, tc[a].most_common(8))
for a in ('hermes', 'omp'):
    for x in r:
        if x['agent'] == a and any(t.lower() in ('bash', 'terminal', 'shell') for t in x['tools']):
            print(a, len(x['reply']), x['reply'][:600].replace('\n', '|'))
            break
for a in ('hermes', 'omp', 'claude'):
    L = sorted(len(x['reply']) for x in r if x['agent'] == a)
    print(a, 'len med/p95/max', L[len(L) // 2], L[int(.95 * len(L))], L[-1])
