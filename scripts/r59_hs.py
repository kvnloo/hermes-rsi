import sqlite3, os, collections, statistics
print("scratch dir exists:", os.path.exists("/Volumes/Ephemeral/scratch/tek"), "Ephemeral mount:", os.path.exists("/Volumes/Ephemeral"))
c = sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro", uri=True)
rows = c.execute("select id,session_id,tool_name,timestamp,substr(content,instr(content,'[Tool loop'),300) from messages where role='tool' and content like '%[Tool loop%' and content like '%hard_stop%'").fetchall()
print("hard stop rows", len(rows), collections.Counter(r[2] for r in rows))
for r in rows[:2]:
    print(r)
gaps = []
for r in rows:
    nx = c.execute("select min(timestamp) from messages where session_id=? and timestamp>?", (r[1], r[3])).fetchone()[0]
    gaps.append(None if nx is None else nx - r[3])
g = [x for x in gaps if x is not None]
print("gaps n", len(g), "none", len(gaps) - len(g), "median", statistics.median(g) if g else None, "sum_h", round(sum(g) / 3600, 2), "max", max(g) if g else None)
