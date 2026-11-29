import json, sqlite3, random
W = '/Volumes/sandbox/tek/rsi-lab/work/p7/'
T = [json.loads(l) for l in open(W + 'turns.jsonl')]
lab = json.load(open(W + 'labels.json'))
Q = 'select coalesce(actual_cost_usd,estimated_cost_usd,0) from sessions where id=?'
QC = 'select coalesce(sum(coalesce(actual_cost_usd,estimated_cost_usd,0)),0) from sessions where parent_session_id=?'
dbs = [sqlite3.connect('file:/Users/kvn/.hermes/profiles/%s/state.db?mode=ro' % p, uri=True) for p in ['tek', 'poteto', 'pc']]
own = {}
kid = {}
for s in set(t['sid'] for t in T):
    for d in dbs:
        r = d.execute(Q, (s,)).fetchone()
        if r:
            own[s] = r[0]
            kid[s] = d.execute(QC, (s,)).fetchone()[0]
            break
rows = [(t['sid'], lab[t['key']], i) for i, t in enumerate(T) if t['key'] in lab and t['sid'] in own]


def analyse(cost, rows):
    sids = sorted(set(r[0] for r in rows))
    order = sorted(sids, key=lambda s: cost[s])
    n = len(order)
    lo = set(order[:n // 3])
    hi = set(order[n - n // 3:])

    def rate(S):
        x = [r[1] for r in rows if r[0] in S]
        return sum(x) / len(x), len(x)
    return rate(hi), rate(lo)


def run(cost, rows):
    (h, nh), (l, nl) = analyse(cost, rows)
    by = {}
    for r in rows:
        by.setdefault(r[0], []).append(r)
    ks = sorted(by)
    rnd = random.Random(31)
    ds = []
    for _ in range(2000):
        smp = [rnd.choice(ks) for _ in ks]
        rr = []
        for j, s in enumerate(smp):
            for r in by[s]:
                rr.append((s + '#%d' % j, r[1], r[2]))
        c2 = {s + '#%d' % j: cost[s] for j, s in enumerate(smp)}
        try:
            (a, _), (b, _) = analyse(c2, rr)
            ds.append(a - b)
        except ZeroDivisionError:
            pass
    ds.sort()
    return dict(hi=h, n_hi=nh, lo=l, n_lo=nl, diff=h - l, ci=(ds[int(.025 * len(ds))], ds[int(.975 * len(ds))]))


roll = {s: own[s] + kid[s] for s in own}
out = dict(primary=run(roll, rows), own_only=run(own, rows),
           batch1=run(roll, [r for r in rows if r[2] < 180]),
           batch23=run(roll, [r for r in rows if r[2] >= 180]))
print(json.dumps(out, indent=1))
