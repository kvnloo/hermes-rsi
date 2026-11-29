import sqlite3, collections, json

T0 = 1795186026
st = sqlite3.connect("file:/Users/kvn/.hermes/profiles/poteto/state.db?mode=ro", uri=True)
dd = sqlite3.connect("file:/Users/kvn/.hermes/profiles/poteto/plugin-data/rsi/data.db?mode=ro&immutable=1", uri=True)
dec = collections.Counter(r[0] for r in dd.execute("select session_id from decisions"))
rows = st.execute(
    "select m.session_id, s.source, date(m.timestamp,'unixepoch'), count(*) from messages m "
    "join sessions s on s.id=m.session_id where m.role='assistant' and m.timestamp>=? "
    "and (m.tool_calls is null or m.tool_calls='' or m.tool_calls='[]') "
    "and m.content is not null and m.content<>'' group by 1,2,3", (T0,)).fetchall()
sess = {}
for sid, src, d, n in rows:
    e = sess.setdefault(sid, dict(src=src, finals=0, first_day=d))
    e["finals"] += n
    e["first_day"] = min(e["first_day"], d)


def agg(key):
    g = collections.defaultdict(lambda: [0, 0, 0, 0])
    for sid, e in sess.items():
        a = g[key(e)]
        a[0] += 1
        a[1] += dec[sid] > 0
        a[2] += e["finals"]
        a[3] += dec[sid]
    return {k: dict(sessions=v[0], covered=v[1], cov=round(v[1] / v[0], 3), finals=v[2], rows=v[3])
            for k, v in sorted(g.items())}


out = dict(all=agg(lambda e: "all"), by_source=agg(lambda e: e["src"]), by_day=agg(lambda e: e["first_day"]),
           decision_sessions_not_in_denominator=sum(1 for s in dec if s not in sess), decision_sessions=len(dec))
json.dump(out, open("results/r16_coverage.json", "w"), indent=1)
print(json.dumps(out, indent=1))
