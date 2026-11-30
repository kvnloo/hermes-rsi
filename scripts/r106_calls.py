"""r106: tool names called by assistant rows in the tek session window behind the 04:42:25Z reply (read only)."""
import calendar
import json
import sqlite3

c = sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro", uri=True)
t = calendar.timegm((2026, 11, 30, 4, 42, 25))
sid = c.execute("select session_id from messages where role='user' and timestamp>=? and timestamp<? "
                "and content like '%ya jepa is exception%'", (t, t + 1)).fetchone()[0]
names = []
for (raw,) in c.execute("select tool_calls from messages where session_id=? and timestamp>=? and timestamp<? "
                        "and tool_calls is not null order by timestamp, id",
                        (sid, calendar.timegm((2026, 11, 30, 4, 19, 57)), t + 1)):
    names += [x.get("function", {}).get("name") for x in json.loads(raw)]
print(names)
for x, in c.execute("select content from messages where role='user' and session_id=? and timestamp>=? and timestamp<?",
                    (sid, t, t + 1)):
    print(x[:700])
