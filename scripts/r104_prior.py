"""r104: read-only, last assistant text before the tek 04:42:25Z numbered reply (what '3 ya sure' answers)."""
import calendar
import sqlite3
import time

c = sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro", uri=True)
lo = calendar.timegm((2026, 11, 30, 4, 42, 25))
for sid, t, x in c.execute(
        "select session_id, timestamp, content from messages where role='user' and timestamp>=? and timestamp<? "
        "and content like '%ya jepa is exception%'", (lo, lo + 1)).fetchall():
    rows = c.execute(
        "select timestamp, content from messages where session_id=? and role='assistant' and timestamp<? "
        "and length(content)>0 order by timestamp desc limit 2", (sid, t)).fetchall()
    for at, a in rows:
        print("== assistant", time.strftime("%T", time.gmtime(at)), len(a))
        print(a[-1500:])
