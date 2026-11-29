import sqlite3, calendar, time, re, json, random, collections
END = calendar.timegm(time.strptime("2026-11-29 22:40", "%Y-%m-%d %H:%M"))
c = sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro", uri=True)
L = lambda x: len(x or '')
fleet = c.execute("select sum(length(coalesce(content,''))+length(coalesce(tool_calls,''))) from messages where timestamp<=?", (END,)).fetchone()[0]
eps = c.execute("select session_id,min(id) from messages where role='tool' and tool_name='terminal' and content like '%same_tool_failure%' and content like '%count=3%' and timestamp<=? group by session_id", (END,)).fetchall()
PROBE = {'grep', 'egrep', 'rg', 'test', '[', 'diff', 'cmp', 'pgrep', 'which', 'git'}
rows = []; parsed = tot_calls = 0
for sid, mid in eps:
    ms = c.execute("select id,role,tool_name,content,tool_calls,tool_call_id from messages where session_id=? and timestamp<=? order by id", (sid, END)).fetchall()
    T = sum(L(m[3]) + L(m[4]) for m in ms)
    end = next((m[0] for m in ms if m[0] > mid and m[1] == 'user'), 10**18)
    first_user = next((m[3] for m in ms if m[1] == 'user'), '') or ''
    groot = any('groot-audit' in (m[3] or '') for m in ms)
    args = {}; asst_of = {}
    for m in ms:
        if m[1] == 'assistant' and m[4]:
            try:
                for tc in json.loads(m[4]):
                    args[tc['id']] = (tc['function'].get('arguments') or ''); asst_of[tc['id']] = m[0]
            except Exception:
                pass
    loose = strict = n = 0; lc = scc = 0
    for m in ms:
        if m[1] == 'tool' and m[2] == 'terminal' and mid < m[0] < end and asst_of.get(m[5], 0) > mid:
            n += 1; tot_calls += 1
            mm = re.search(r'"exit_code":\s*(-?\d+)', m[3] or '')
            if not mm:
                continue
            parsed += 1; ec = int(mm.group(1))
            if ec == 0:
                continue
            a = args.get(m[5], ''); ch = L(m[3]) + L(a)
            try:
                cmd = json.loads(a).get('command', '')
            except Exception:
                cmd = a
            tok = (cmd.split() or [''])[0].split('/')[-1]
            loose += 1; lc += ch
            if not (ec == 1 and tok in PROBE):
                strict += 1; scc += ch
    rows.append(dict(sid=sid, T=T, n=n, loose=loose, strict=strict, lc=lc, sc=scc, groot=groot, key=first_user[:60]))
S = sum(r['T'] for r in rows)
print("fleet chars", fleet, "87-session chars", S, "share of fleet %.4f" % (S / fleet), "sessions", len(rows))
print("post-warning (later assistant msg) terminal calls", tot_calls, "exit parsed", parsed)


def agg(rs):
    T = sum(r['T'] for r in rs)
    return (sum(r['lc'] for r in rs) / T, sum(r['sc'] for r in rs) / T) if T else (0, 0)


for name, rs in (("all", rows), ("no-groot", [r for r in rows if not r['groot']]), ("groot", [r for r in rows if r['groot']])):
    print(name, "n", len(rs), "calls", sum(r['n'] for r in rs), "loose calls", sum(r['loose'] for r in rs), "strict calls", sum(r['strict'] for r in rs), "loose/strict char share of session chars %.4f / %.4f" % agg(rs))
cl = collections.defaultdict(list)
for r in rows:
    cl[r['key']].append(r)
keys = list(cl); print("clusters", len(keys))
random.seed(0)
for name, f in (("all", lambda r: True), ("no-groot", lambda r: not r['groot'])):
    bs = []
    for _ in range(2000):
        rs = [r for k in random.choices(keys, k=len(keys)) for r in cl[k] if f(r)]
        if rs:
            bs.append(agg(rs)[1])
    bs.sort(); print(name, "strict share cluster-bootstrap CI [%.4f, %.4f]" % (bs[50], bs[-51]))
tc = sum(r['sc'] for r in rows); lcc = sum(r['lc'] for r in rows)
print("strict failing post-warning chars", tc, "= %.5f of fleet; loose %d = %.5f of fleet" % (tc / fleet, lcc, lcc / fleet))
