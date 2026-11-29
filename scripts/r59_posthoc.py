import sqlite3, calendar, time, re
END = calendar.timegm(time.strptime("2026-11-29 22:40", "%Y-%m-%d %H:%M"))
c = sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro", uri=True)
eps = c.execute("select session_id,min(id) from messages where role='tool' and tool_name='terminal' and content like '%same_tool_failure%' "
                "and content like '%count=3%' and timestamp<=? group by session_id", (END,)).fetchall()
T = A = n = 0
lens = []
for sid, mid in eps:
    ms = c.execute("select id,role,length(coalesce(content,''))+length(coalesce(tool_calls,'')),content from messages "
                   "where session_id=? and timestamp<=? order by id", (sid, END)).fetchall()
    tot = sum(m[2] for m in ms)
    end = next((m[0] for m in ms if m[0] > mid and m[1] == 'user'), 10**18)
    it = [m for m in ms if mid < m[0] < end]
    h = [m for m in it if m[1] == 'tool' and m[3] and 'same_tool_failure' in m[3] and re.search(r'count=([4-9]|\d\d)', m[3])]
    if h:
        n += 1; T += tot
        last = max(m[0] for m in h)
        span = [m for m in it if m[0] <= last]
        A += sum(m[2] for m in span)
        lens.append((sum(1 for m in span if m[1] == 'assistant'), sum(m[2] for m in span), tot))
print(n, "episodes with count>=4; loop-span chars", A, "of their session chars", T, "share %.4f" % (A / T))
print("(assistant msgs in span, span chars, session chars):", lens)
