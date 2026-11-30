"""r104: read-only dump of the oneshot rows (first 100 chars) and two full tek gui messages."""
import calendar
import re
import sqlite3
import time

SINCE = calendar.timegm((2026, 11, 30, 0, 0, 0))
SKIP = re.compile(r"^\s*(\[(?!OUT-OF-BAND)|✔|⏸|✖)")
for p in ("tek", "poteto", "pc"):
    c = sqlite3.connect(f"file:/Users/kvn/.hermes/profiles/{p}/state.db?mode=ro", uri=True)
    q = ("select m.timestamp, s.source, m.content from messages m join sessions s on s.id=m.session_id "
         "where m.role='user' and m.timestamp>=? order by m.timestamp")
    for t, src, x in c.execute(q, (SINCE,)):
        if not x or SKIP.match(str(x)):
            continue
        x, ts = str(x), time.strftime("%T", time.gmtime(t))
        if src == "oneshot" and t <= calendar.timegm((2026, 11, 30, 10, 40, 54)):
            print(p, ts, len(x), x[:100].replace("\n", " "))
        if p == "tek" and src == "gui" and ts in ("04:42:25", "08:18:43"):
            print("FULL", ts, len(x), x)
