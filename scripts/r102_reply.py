"""r102: read-only search for owner messages that address the lab or a velocity proposal (wake d)."""
import re
import sqlite3
import time

import calendar

SINCE = calendar.timegm((2026, 11, 30, 0, 0, 0))
SKIP = re.compile(r"^\s*(\[(?!OUT-OF-BAND)|✔|⏸|✖)")
LAB = re.compile(r"rsi.?lab|velocity track|PROPOSALS|rsi plugin|PR #?23|outcome logging|a/?b (test|split)|\bP(1|5|6|9)\b", re.I)
for p in ("tek", "poteto", "pc"):
    c = sqlite3.connect(f"file:/Users/kvn/.hermes/profiles/{p}/state.db?mode=ro", uri=True)
    rows = c.execute(
        "select m.timestamp, s.source, m.content from messages m join sessions s on s.id=m.session_id "
        "where m.role='user' and m.timestamp>=? and s.source in ('gui','tui','desktop','local') order by m.timestamp",
        (SINCE,),
    ).fetchall()
    own = [(t, src, str(x)) for t, src, x in rows if x and not SKIP.match(str(x))]
    hits = [r for r in own if LAB.search(r[2])]
    print("==", p, "unfiltered-prefix owner-like msgs", len(own), "keyword hits", len(hits))
    for t, src, x in hits:
        m = LAB.search(x)
        print(" ", time.strftime("%FT%TZ", time.gmtime(t)), src, len(x), x[max(0, m.start() - 100): m.end() + 150].replace("\n", " "))
