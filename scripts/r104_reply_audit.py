"""r104: audit r102_reply.py coverage (source allowlist and keyword regex). Read only.
Prereg: metric = owner-like user-role msgs since 11-30 00:00Z in sources outside the allowlist."""
import calendar
import collections
import re
import sqlite3
import time

SINCE = calendar.timegm((2026, 11, 30, 0, 0, 0))
ALLOW = ("gui", "tui", "desktop", "local")
AUTO = ("kanban", "subagent", "cron")
SKIP = re.compile(r"^\s*(\[(?!OUT-OF-BAND)|✔|⏸|✖)")
OLD = re.compile(r"rsi.?lab|velocity track|PROPOSALS|rsi plugin|PR #?23|outcome logging|a/?b (test|split)|\bP(1|5|6|9)\b", re.I)
WIDE = re.compile(OLD.pattern + r"|velocity|\bP1[0-4]\b|\brsi\b|forward test|jepa", re.I)
for p in ("tek", "poteto", "pc"):
    c = sqlite3.connect(f"file:/Users/kvn/.hermes/profiles/{p}/state.db?mode=ro", uri=True)
    rows = c.execute(
        "select m.timestamp, s.source, m.content from messages m join sessions s on s.id=m.session_id "
        "where m.role='user' and m.timestamp>=? order by m.timestamp", (SINCE,)).fetchall()
    own = [(t, str(src), str(x)) for t, src, x in rows if x and not SKIP.match(str(x))]
    print("==", p, "by source (owner-like)", dict(collections.Counter(s for _, s, _ in own)))
    out = [r for r in own if r[1] not in ALLOW]
    print(" outside allowlist", len(out), "of which not kanban/subagent/cron", sum(r[1] not in AUTO for r in out))
    for label, pool in (("allow", [r for r in own if r[1] in ALLOW]),
                        ("other-nonauto", [r for r in out if r[1] not in AUTO])):
        old = [r for r in pool if OLD.search(r[2])]
        wide = [r for r in pool if WIDE.search(r[2])]
        print(" ", label, "pool", len(pool), "old hits", len(old), "wide hits", len(wide))
        for t, src, x in wide:
            m = WIDE.search(x)
            print("   ", time.strftime("%FT%TZ", time.gmtime(t)), src, len(x), repr(m.group(0)),
                  x[max(0, m.start() - 120): m.end() + 160].replace("\n", " "))
print("read at", time.strftime("%FT%TZ", time.gmtime()))
