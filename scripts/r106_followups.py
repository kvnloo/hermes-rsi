"""r106: the two read-only follow-ups left in notes/r104.md. Descriptive, no prereg, no pass bar.
1) every row of the tek session behind the 04:42:25Z reply, 04:19:57Z to that reply, any role.
2) owner-like reply search from 11-29 00:00Z to 11-30 00:00Z (P-number pattern now case-sensitive)."""
import calendar
import re
import sqlite3
import time

HOME = "/Users/kvn/.hermes/profiles/{}/state.db"
ts = lambda t: time.strftime("%m-%d %TZ", time.gmtime(t))
flat = lambda x: str(x or "").replace("\n", " ")

c = sqlite3.connect(f"file:{HOME.format('tek')}?mode=ro", uri=True)
cols = [r[1] for r in c.execute("pragma table_info(messages)")]
extra = [k for k in ("tool_calls", "tool_name") if k in cols]
reply = calendar.timegm((2026, 11, 30, 4, 42, 25))
hit = c.execute("select session_id, timestamp from messages where role='user' and timestamp>=? and timestamp<? "
                "and content like '%ya jepa is exception%'", (reply, reply + 1)).fetchall()
print("== part 1: matching replies", len(hit), "extra columns", extra)
for sid, t in hit:
    rows = c.execute(f"select timestamp, role, content, {', '.join(extra)} from messages where session_id=? "
                     "and timestamp>=? and timestamp<? order by timestamp, id",
                     (sid, calendar.timegm((2026, 11, 30, 4, 19, 57)), t)).fetchall()
    print("rows", len(rows))
    for r in rows:
        blob = " ".join(flat(x) for x in r[2:])
        q = re.search(r"ya sure|\b3[.)] |rsi.?lab|velocity|PROPOSALS", blob, re.I)
        print(ts(r[0]), r[1], "len", [len(str(x or "")) for x in r[2:]], "|", blob[:110],
              ("|| MATCH " + blob[max(0, q.start() - 150):q.end() + 200]) if q else "")

lo, hi = calendar.timegm((2026, 11, 29, 0, 0, 0)), calendar.timegm((2026, 11, 30, 0, 0, 0))
SKIP = re.compile(r"^\s*(\[(?!OUT-OF-BAND)|✔|⏸|✖)")
WORDS = re.compile(r"rsi.?lab|velocity|PROPOSALS|rsi plugin|PR #?23|outcome logging|a/?b (test|split)|\brsi\b|forward test|jepa", re.I)
PNUM = re.compile(r"\bP(1[0-4]|1|5|6|9)\b")
print("== part 2: 11-29 UTC")
for p in ("tek", "poteto", "pc"):
    d = sqlite3.connect(f"file:{HOME.format(p)}?mode=ro", uri=True)
    rows = d.execute("select m.timestamp, s.source, m.content from messages m join sessions s on s.id=m.session_id "
                     "where m.role='user' and m.timestamp>=? and m.timestamp<? order by m.timestamp", (lo, hi)).fetchall()
    own = [(t, str(s), str(x)) for t, s, x in rows if x and s not in ("kanban", "subagent", "cron") and not SKIP.match(str(x))]
    hits = [(r, m) for r in own for m in [WORDS.search(r[2]) or PNUM.search(r[2])] if m]
    print("--", p, "all user rows", len(rows), "owner-like non-auto", len(own), "hits", len(hits))
    for (t, s, x), m in hits:
        print(" ", ts(t), s, len(x), repr(m.group(0)), flat(x[max(0, m.start() - 100):m.end() + 140]))
print("read at", time.strftime("%FT%TZ", time.gmtime()))
