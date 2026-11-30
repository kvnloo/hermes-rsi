"""r92: P9 wake conditions (b) and (c). Counts only, read only. data.db is read immutable (lower bound)."""
import collections
import sqlite3
import time
from datetime import datetime, timezone

R57 = datetime(2026, 11, 29, 22, 35, 30, tzinfo=timezone.utc).timestamp()
P = "file:/Users/kvn/.hermes/profiles/poteto/"
d = sqlite3.connect(P + "plugin-data/rsi/data.db?immutable=1", uri=True)
s = sqlite3.connect(P + "state.db?mode=ro", uri=True)
iso = lambda t: time.strftime("%FT%TZ", time.gmtime(t))
print("now", iso(time.time()))
cols = [r[1] for r in d.execute("pragma table_info(decisions)")]
rows = [dict(zip(cols, r)) for r in d.execute("select * from decisions order by ts")]
fired = [r for r in rows if r["fired"]]
new = [r for r in fired if r["ts"] > R57]
print("rows", len(rows), "fired", len(fired))
print("(b) new fired since r57", len(new), "sessions", len({r["session_id"] for r in new}),
      "non-kanban", sum(r["platform"] != "kanban" for r in new), "(bar >=10, >=5, >=3)")
nk = [r for r in fired if r["platform"] != "kanban"]
hit = 0
for r in nk:
    n = s.execute("select count(*) from messages where session_id=?", (r["session_id"],)).fetchone()[0]
    later = s.execute("select count(*) from messages where session_id=? and role='user' and timestamp>?",
                      (r["session_id"], r["ts"])).fetchone()[0]
    hit += later > 0
    print(" ", iso(r["ts"]), r["platform"], "session msgs", n, "later user-role msgs (unfiltered)", later)
print("(c) non-kanban fired", len(nk), "with a later user-role msg", hit, "(upper bound, no HumanFilter)")
print("platforms of fired", dict(collections.Counter(r["platform"] for r in fired)))
