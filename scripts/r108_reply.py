"""r108 reply search part A (read only, counts only): user rows after 11:03:00Z; control since 10:00Z.
Row text is listed only for a profile whose count is above 0."""
import sqlite3
import time

CUT, CONTROL = 1796036580, 1796032800  # 2026-11-30T11:03:00Z, 10:00:00Z
W = ("from messages m join sessions s on s.id=m.session_id where m.role='user' and m.timestamp>? "
     "and s.source not in ('kanban','subagent','cron') and m.display_kind is null")
for p in ("tek", "poteto", "pc"):
    c = sqlite3.connect(f"file:/Users/kvn/.hermes/profiles/{p}/state.db?mode=ro", uri=True)
    start = time.strftime("%H:%M:%SZ", time.gmtime())
    for name, cut in (("control_since_1000", CONTROL), ("A_after_1103", CUT)):
        n, last = c.execute(f"select count(*),datetime(max(m.timestamp),'unixepoch') {W}", (cut,)).fetchone()
        print(p, name, n, last, flush=True)
    if n:
        q = ("select datetime(m.timestamp,'unixepoch'),s.source,m.session_id,length(m.content),"
             f"replace(substr(m.content,1,400),char(10),' ') {W} order by m.timestamp")
        for r in c.execute(q, (CUT,)):
            print(r)
    print(p, "window", start, time.strftime("%H:%M:%SZ", time.gmtime()), flush=True)
