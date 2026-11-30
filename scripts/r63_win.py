import sqlite3, sys, time, collections, datetime
P = "/Users/kvn/.hermes/profiles/%s/state.db" % sys.argv[1]
c = sqlite3.connect("file:%s?mode=ro" % P, uri=True, timeout=10)
end_base = datetime.datetime(2026, 11, 22, 8, 55, tzinfo=datetime.timezone(datetime.timedelta(hours=-6))).timestamp()
now = time.time()
wins = {"base": (end_base - 7 * 86400, end_base), "new": (now - 7 * 86400, now)}
src = dict(c.execute("select id, source from sessions"))
PAT = "%\"error\": \"BLOCKED: Command timed out without user response%"
for k, (a, b) in wins.items():
    tot = c.execute("select count(*) from messages where role='tool' and timestamp>=? and timestamp<?", (a, b)).fetchone()[0]
    rows = c.execute("select session_id, timestamp, substr(content,1,160) from messages where role='tool' and timestamp>=? and timestamp<? and content like ?", (a, b, PAT)).fetchall()
    bysrc = collections.Counter(src.get(r[0], "?") for r in rows)
    byday = collections.Counter(datetime.datetime.utcfromtimestamp(r[1]).strftime("%m-%d") for r in rows)
    nsess = c.execute("select count(distinct session_id) from messages where timestamp>=? and timestamp<?", (a, b)).fetchone()[0]
    print(k, "tool_rows", tot, "sessions", nsess, "approval_TO", len(rows), "per1k_tool", round(1000 * len(rows) / max(tot, 1), 2))
    print(" bysrc", dict(bysrc)); print(" byday", dict(sorted(byday.items())))
    if k == "new":
        for r in rows[:5]: print(" ROW", r[2])
