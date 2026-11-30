"""r112 wake checks (read only): decisions log, tek token_count, reply search after 11:32:00Z with control.
Row text is listed only for a profile whose count is above 0."""
import sqlite3
import time

H = "/Users/kvn/.hermes/profiles/"
CUT, CONTROL = 1796038320, 1796032800  # 2026-11-30T11:32:00Z, 10:00:00Z
W = ("from messages m join sessions s on s.id=m.session_id where m.role='user' and m.timestamp>? "
     "and s.source not in ('kanban','subagent','cron') and m.display_kind is null")


def clock():
    return time.strftime("%H:%M:%SZ", time.gmtime())


print("start", clock(), "cut", time.strftime("%FT%TZ", time.gmtime(CUT)))
d = sqlite3.connect(f"file:{H}poteto/plugin-data/rsi/data.db?immutable=1", uri=True)
print("arm/fired", d.execute("select arm,fired,count(*) from decisions group by 1,2").fetchall())
print("rows,fired,newest,newest_fired", d.execute(
    "select count(*),sum(fired=1),datetime(max(ts),'unixepoch'),"
    "datetime(max(case when fired=1 then ts end),'unixepoch') from decisions").fetchone())
cols = [r[1] for r in d.execute("pragma table_info(decisions)")]
print("cols", len(cols), cols)
for p in ("tek", "poteto", "pc"):
    c = sqlite3.connect(f"file:{H}{p}/state.db?mode=ro", uri=True)
    if p == "tek":
        print("tek token_count populated/total",
              c.execute("select count(token_count),count(*) from messages").fetchone())
    start = clock()
    for name, cut in (("control_since_1000", CONTROL), ("A_after_1132", CUT)):
        n, last = c.execute(f"select count(*),datetime(max(m.timestamp),'unixepoch') {W}", (cut,)).fetchone()
        print(p, name, n, last, flush=True)
    if n:
        q = ("select datetime(m.timestamp,'unixepoch'),s.source,m.session_id,length(m.content),"
             f"replace(substr(m.content,1,400),char(10),' ') {W} order by m.timestamp")
        for r in c.execute(q, (CUT,)):
            print(r)
    print(p, "window", start, clock(), flush=True)
