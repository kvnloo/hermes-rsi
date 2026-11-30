"""r106: read in full three tek rows that r106_followups.py or r104 surfaced (read only)."""
import calendar
import sqlite3
import time

c = sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro", uri=True)
for day, hh, mm, ss in ((30, 4, 19, 57), (29, 17, 38, 35), (29, 17, 47, 22)):
    lo = calendar.timegm((2026, 11, day, hh, mm, ss))
    for role, src, x in c.execute(
            "select m.role, s.source, m.content from messages m join sessions s on s.id=m.session_id "
            "where m.timestamp>=? and m.timestamp<? and length(m.content)>0 and m.role in ('user','assistant')", (lo, lo + 1)):
        print("==", time.strftime("%m-%d %TZ", time.gmtime(lo)), role, src, len(x))
        print(x)
