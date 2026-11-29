"""Round 9 probe (descriptive, before the pre-registered test): per day x source, tool-row error prefixes (first 70 chars, digits masked),
and cron session / tool-call counts per day. Usage: python -I cron_probe_r9.py"""
import collections, json, re, sqlite3, datetime
from pathlib import Path
H = Path.home() / ".hermes/profiles"
day = lambda t: datetime.datetime.fromtimestamp(t, datetime.UTC).strftime("%m-%d")
pref = collections.defaultdict(collections.Counter)
sess = collections.defaultdict(set)
for p in ("tek", "poteto", "pc"):
    c = sqlite3.connect(f"file:{H / p / 'state.db'}?mode=ro", uri=True)
    src = {s: so for s, so in c.execute("select id, source from sessions")}
    for sid, ts, content in c.execute("select session_id, timestamp, content from messages where role='tool' and active=1 and timestamp>strftime('%s','now')-12*86400"):
        s = src.get(sid, "?")
        d = day(ts)
        sess[(d, s)].add((p, sid))
        if content and ("approval" in content[:400].lower()) and "BLOCKED" in content[:200]:
            try:
                e = str(json.loads(content).get("error") or "")
            except Exception:
                e = content
            pref[(d, s)][re.sub(r"\d+", "N", e)[:90]] += 1
print("sessions with tool rows by day for cron/subagent/kanban")
for d in sorted({k[0] for k in sess}):
    print(d, {s: len(sess[(d, s)]) for s in ("cron", "subagent", "kanban", "gui") if (d, s) in sess})
for k in sorted(pref):
    if k[1] in ("cron", "subagent", "kanban"):
        print(k, pref[k].most_common(3))
