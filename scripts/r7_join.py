import sqlite3, json, collections

d = sqlite3.connect("work/tokenomics/data.db")
rows = d.execute("select session_id,arm,fired,evidence_present,platform,model,ts from decisions").fetchall()
out = {}
for p in ["tek", "poteto", "pc"]:
    s = sqlite3.connect("file:/Users/kvn/.hermes/profiles/" + p + "/state.db?mode=ro", uri=True)
    for r in rows:
        x = s.execute(
            "select source,model,started_at,ended_at,api_call_count,input_tokens,output_tokens,"
            "cache_read_tokens,estimated_cost_usd,actual_cost_usd,message_count from sessions where id=?",
            (r[0],),
        ).fetchone()
        if x:
            out[r[0]] = (p,) + tuple(x)
print(len(rows), len(out))
c = collections.Counter()
for r in rows:
    c[(r[1], r[2], r[3])] += r[0] in out
print(c)
json.dump(dict(rows=rows, sess=out), open("tracks/tokenomics/results/r7_join.json", "w"))
