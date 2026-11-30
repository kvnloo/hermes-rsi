"""r104 (read only): count data.db decisions and kanban first-decision sessions after the reported ~10:01Z hook change.
Counts only; no outcomes read. Kanban count here is raw sessions, not r91's matured eligible units."""
import calendar
import sqlite3

H = "/Users/kvn/.hermes/profiles/"
CUT = calendar.timegm((2026, 11, 30, 10, 1, 0, 0, 0, 0))
d = sqlite3.connect("file:" + H + "poteto/plugin-data/rsi/data.db?immutable=1", uri=True)
first = {}
n = after = 0
for sid, plat, ts in d.execute("select session_id,platform,ts from decisions order by ts"):
    n += 1
    after += float(ts) >= CUT
    first.setdefault(sid, (plat, float(ts)))
k = [ts for p, ts in first.values() if p == "kanban"]
print("decisions", n, "at/after 10:01Z", after)
print("kanban first-decision sessions", len(k), "at/after 10:01Z", sum(t >= CUT for t in k))
