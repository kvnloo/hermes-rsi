"""r10 probe (counts only): approval_timeout events 11-20.. with session key/title/command, dumped to json."""
import sqlite3, json, collections, sys, datetime
sys.path.insert(0, "/Volumes/sandbox/tek/rsi-lab/wt/failures/sidecar")
from rsi_sidecar import toolfail as T
H = "/Users/kvn/.hermes/profiles/"
T0 = datetime.datetime(2026, 11, 20, tzinfo=datetime.UTC).timestamp()
ev = []
for p in ("tek", "poteto", "pc"):
    c = sqlite3.connect("file:%s%s/state.db?mode=ro" % (H, p), uri=True)
    S = {r[0]: r[1:] for r in c.execute("select id,source,title,parent_session_id,session_key from sessions")}
    calls = {}
    for sid, ts, tcs in c.execute("select session_id,timestamp,tool_calls from messages where role='assistant' and tool_calls is not null and active=1"):
        try:
            for tc in json.loads(tcs):
                f = tc.get("function", {})
                calls[tc.get("id") or tc.get("call_id")] = (sid, ts, f.get("name"), (f.get("arguments") or "")[:300])
        except Exception:
            pass
    for tcid, sid, ts, content in c.execute("select tool_call_id,session_id,timestamp,content from messages where role='tool' and tool_call_id is not null and active=1 and timestamp>?", (T0,)):
        if tcid in calls and T.classify(content) == "approval_timeout":
            s = S.get(sid, ("?",) * 4)
            ev.append(dict(p=p, sid=sid, src=s[0], title=s[1], parent=s[2], key=s[3], name=calls[tcid][2], args=calls[tcid][3], ts=ts, wait=ts - calls[tcid][1]))
json.dump(ev, open(sys.argv[1], "w"))


def d(e):
    return datetime.datetime.fromtimestamp(e["ts"], datetime.UTC).strftime("%m-%d")


for src in ("kanban", "subagent"):
    es = [e for e in ev if e["src"] == src]
    print(src, len(es), "sessions", len({e["sid"] for e in es}), "titles", len({e["title"] for e in es}), "parents", len({e["parent"] for e in es}))
    print(sorted(collections.Counter(d(e) for e in es).items()))
es = [e for e in ev if e["src"] == "kanban" and d(e) == "11-28"]
print("kanban 11-28", len(es), "sessions", len({e["sid"] for e in es}))
print(collections.Counter((e["p"], e["title"], e["key"]) for e in es).most_common(8))
for e in es[:8]:
    print(e["p"], e["title"], e["name"], e["args"][:200].replace("\n", " "))
