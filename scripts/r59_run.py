import sqlite3, calendar, time, re, statistics as st
END = calendar.timegm(time.strptime("2026-11-29 22:40", "%Y-%m-%d %H:%M"))
c = sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro", uri=True)
eps = c.execute("select session_id,min(id),min(timestamp) from messages where role='tool' and tool_name='terminal' "
                "and content like '%same_tool_failure%' and content like '%count=3%' and timestamp<=? group by session_id", (END,)).fetchall()
print("episodes(sessions)", len(eps))
ids = ",".join("'%s'" % e[0] for e in eps)
print("msgs, with token_count", c.execute("select count(*),sum(token_count is not null) from messages where session_id in (%s)" % ids).fetchone())
tail = tot = 0
rows = []
for sid, mid, ts in eps:
    ms = c.execute("select id,role,length(coalesce(content,''))+length(coalesce(tool_calls,'')),content from messages "
                   "where session_id=? and timestamp<=? order by id", (sid, END)).fetchall()
    T = sum(m[2] for m in ms)
    end = next((m[0] for m in ms if m[0] > mid and m[1] == 'user'), 10**18)
    inturn = [m for m in ms if mid < m[0] < end]
    t = sum(m[2] for m in inturn)
    na = sum(1 for m in inturn if m[1] == 'assistant')
    c4 = sum(1 for m in inturn if m[1] == 'tool' and m[3] and 'same_tool_failure' in m[3] and re.search(r'count=([4-9]|\d\d)', m[3]))
    rows.append((sid, T, t, na, c4)); tail += t; tot += T
print("tail chars", tail, "total chars", tot, "share %.4f" % (tail / tot))
sh = [r[2] / r[1] for r in rows if r[1]]
print("per-session tail share median %.4f max %.4f" % (st.median(sh), max(sh)))
print("assistant msgs after count3 in same turn: median", st.median(r[3] for r in rows), "sum", sum(r[3] for r in rows),
      "| episodes with a count>=4 row", sum(1 for r in rows if r[4]))
for sid, mid, ts in eps[:5]:
    q = c.execute("select id,role,tool_name,substr(replace(coalesce(content,''),char(10),' '),1,60) from messages where session_id=? and id between ? and ? order by id", (sid, mid - 6, mid)).fetchall()
    print(sid[:8], [(r[0] - mid, r[1], r[2], r[3][:30]) for r in q])
