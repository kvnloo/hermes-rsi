"""r91 wake check (read only): arm/fired counts, kanban first-decision units new since r90, token_count."""
import calendar
import sqlite3
import time

H = "/Users/kvn/.hermes/profiles/"
R90_RUN = calendar.timegm((2026, 11, 30, 7, 0, 0, 0, 0, 0))  # approx r90 run time
d = sqlite3.connect("file:" + H + "poteto/plugin-data/rsi/data.db?immutable=1", uri=True)
print(time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
for r in d.execute("select arm,fired,count(*),datetime(max(ts),'unixepoch') from decisions group by 1,2"):
    print(r)
print("columns", [c[1] for c in d.execute("pragma table_info(decisions)")])
first = {}
for sid, plat, ts in d.execute("select session_id,platform,ts from decisions order by ts"):
    first.setdefault(sid, (plat, float(ts)))
k = [ts for p, ts in first.values() if p == "kanban"]
print("kanban first-decision sessions", len(k), "after r90 6h cutoff", sum(t > R90_RUN - 6 * 3600 for t in k))
c = sqlite3.connect("file:" + H + "tek/state.db?mode=ro", uri=True)
print("tek token_count non-null/total", c.execute("select count(token_count),count(*) from messages").fetchone())
