"""POST HOC refinement (after r16 primary read 0.203): the hook only logs turns with changed files
(all 152 rows have n_changed>0), so restrict the denominator to sessions that called patch/write_file."""
import sqlite3, collections, json

T0 = 1795186026
st = sqlite3.connect("file:/Users/kvn/.hermes/profiles/poteto/state.db?mode=ro", uri=True)
dd = sqlite3.connect("file:/Users/kvn/.hermes/profiles/poteto/plugin-data/rsi/data.db?mode=ro&immutable=1", uri=True)
dec = collections.Counter(r[0] for r in dd.execute("select session_id from decisions"))
edit = {r[0]: r[1] for r in st.execute(
    "select m.session_id, count(*) from messages m, json_each(m.tool_calls) j where m.role='assistant' and m.timestamp>=? "
    "and m.tool_calls like '[%' and json_extract(j.value,'$.function.name') in ('patch','write_file') group by 1", (T0,))}
fin = {r[0]: (r[1], r[2], r[3]) for r in st.execute(
    "select m.session_id, s.source, min(date(m.timestamp,'unixepoch')), count(*) from messages m join sessions s on s.id=m.session_id "
    "where m.role='assistant' and m.timestamp>=? and (m.tool_calls is null or m.tool_calls='' or m.tool_calls='[]') "
    "and m.content is not null and m.content<>'' group by 1,2", (T0,))}
g = collections.defaultdict(lambda: [0, 0])
d = collections.defaultdict(lambda: [0, 0])
missing_edit_final = 0
for sid, (src, day, n) in fin.items():
    if sid not in edit:
        continue
    for key, tab in ((src, g), (day, d), ("all", g)):
        tab[key][0] += 1
        tab[key][1] += dec[sid] > 0
out = dict(
    by_source={k: dict(sessions=v[0], covered=v[1], cov=round(v[1] / v[0], 3)) for k, v in sorted(g.items())},
    by_day={k: dict(sessions=v[0], covered=v[1], cov=round(v[1] / v[0], 3)) for k, v in sorted(d.items())},
    decision_sessions_without_edit_call=sum(1 for s in dec if s not in edit))
json.dump(out, open("results/r16b_coverage_edit.json", "w"), indent=1)
print(json.dumps(out))
