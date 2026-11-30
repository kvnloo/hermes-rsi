import sqlite3
db = sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro", uri=True)
cols = [r[1] for r in db.execute("pragma table_info(sessions)")]
print(cols)
for c in cols:
    if "hash" in c or "clock" in c or "api" in c or "model" in c:
        v = db.execute(f"select {c}, count(*) from sessions where source='cron' group by 1 order by 2 desc limit 4").fetchall()
        print(c, [(str(a)[:40], n) for a, n in v])
