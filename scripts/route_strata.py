"""Round 3: Opus vs Sonnet subagents within parent-source strata. Read-only. usage: route_strata.py DB OUT.json"""
import sqlite3, sys, json, re, math, datetime

db, out = sys.argv[1], sys.argv[2]
con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
FAIL = re.compile(r"(i was unable|could not complete|failed to|cannot proceed|blocked|error:)", re.I)
T0 = datetime.datetime(2026, 11, 22, tzinfo=datetime.timezone.utc).timestamp()
rows = con.execute("""select c.id,p.source,c.model,c.started_at,c.end_reason,c.api_call_count,c.cache_read_tokens,
  c.output_tokens,c.estimated_cost_usd from sessions c join sessions p on p.id=c.parent_session_id
  where c.source='subagent' and c.started_at>=? and c.model in ('claude-opus-5-5','claude-sonnet-5-5')
  and c.end_reason is not null""", (T0,)).fetchall()
rows.sort(key=lambda r: r[3])
cut = rows[len(rows) // 2][3]
data = []
for sid, ps, m, st, er, calls, cr, o, usd in rows:
    last = con.execute("select content from messages where session_id=? and role='assistant' and content is not null "
                       "and content!='' order by id desc limit 1", (sid,)).fetchone()
    txt = (last[0] if last else "") or ""
    bad = er != "agent_close" or len(txt.strip()) < 40 or bool(FAIL.search(txt[-600:]))
    data.append(dict(ps=ps, m="opus" if "opus" in m else "sonnet", half="late" if st >= cut else "early",
                     bad=bad, calls=calls or 0, cr=cr or 0, usd=usd or 0))


def summ(rs):
    n = len(rs)
    b = sum(r["bad"] for r in rs)
    return dict(n=n, bad=b, rate=b / n if n else None, calls=sum(r["calls"] for r in rs) / n if n else None,
                cr_m=sum(r["cr"] for r in rs) / n / 1e6 if n else None, usd=sum(r["usd"] for r in rs) / n if n else None)


res = {}
for ps in ["cron", "gui", "kanban"]:
    for half in ["early", "late", "all"]:
        sel = lambda m: [r for r in data if r["ps"] == ps and r["m"] == m and (half == "all" or r["half"] == half)]
        so, ss = summ(sel("opus")), summ(sel("sonnet"))
        d = lo = hi = None
        if so["n"] and ss["n"]:
            d = ss["rate"] - so["rate"]
            se = math.sqrt(ss["rate"] * (1 - ss["rate"]) / ss["n"] + so["rate"] * (1 - so["rate"]) / so["n"])
            lo, hi = d - 1.96 * se, d + 1.96 * se
        res[f"{ps}/{half}"] = dict(opus=so, sonnet=ss, diff=d, ci=[lo, hi])
json.dump(dict(cut=cut, res=res), open(out, "w"), indent=1)
f = lambda x: "-" if x is None else f"{x:.3f}"
for k, v in res.items():
    o, s = v["opus"], v["sonnet"]
    print(k, f"opus n={o['n']} bad={f(o['rate'])} calls={f(o['calls'])} crM={f(o['cr_m'])} | sonnet n={s['n']} "
          f"bad={f(s['rate'])} calls={f(s['calls'])} crM={f(s['cr_m'])} | diff={f(v['diff'])} ci=[{f(v['ci'][0])},{f(v['ci'][1])}]")
