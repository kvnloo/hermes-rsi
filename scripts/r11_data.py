"""r11 data: per terminal call in kanban/subagent sessions since 11-20: session, msg id, ts, outcome, shape, cmd, tool text head.
Usage: python -I r11_data.py out.json"""
import sqlite3, json, sys, re, datetime
sys.path.insert(0, "/Volumes/sandbox/tek/rsi-lab/wt/failures/sidecar")
from rsi_sidecar import toolfail as T
H = "/Users/kvn/.hermes/profiles/"
T0 = datetime.datetime(2026, 11, 20, tzinfo=datetime.UTC).timestamp()
DENY = re.compile(r"cron jobs run without a user|single-query mode|no approval channel|this session runs without|unattended", re.I)
PY = re.compile(r"python3?\b[^|;&]*\s-I?B?c\b|python3?\s+-[A-Za-z]*c\s")
out = []
for p in ("tek", "poteto", "pc"):
    c = sqlite3.connect("file:%s%s/state.db?mode=ro" % (H, p), uri=True)
    src = {r[0]: r[1] for r in c.execute("select id,source from sessions")}
    calls = {}
    for mid, sid, ts, tcs in c.execute("select id,session_id,timestamp,tool_calls from messages where role='assistant' and tool_calls is not null and active=1 and timestamp>?", (T0,)):
        if src.get(sid) not in ("kanban", "subagent"):
            continue
        try:
            for tc in json.loads(tcs):
                f = tc.get("function", {})
                if f.get("name") != "terminal":
                    continue
                try:
                    cmd = json.loads(f.get("arguments") or "{}").get("command", "")
                except Exception:
                    cmd = f.get("arguments") or ""
                calls[tc.get("id") or tc.get("call_id")] = (p, sid, mid, ts, cmd)
        except Exception:
            pass
    for tcid, ts2, content in c.execute("select tool_call_id,timestamp,content from messages where role='tool' and tool_call_id is not null and active=1 and timestamp>?", (T0,)):
        if tcid in calls:
            p_, sid, mid, ts, cmd = calls[tcid]
            cl = T.classify(content)
            ct = content or ""
            if cl == "approval_timeout":
                o = "timeout"
            elif cl is not None and "BLOCKED" in ct[:300] and DENY.search(ct[:600]):
                o = "deny"
            else:
                o = "other"
            out.append(dict(p=p_, sid=sid, mid=mid, src=src[sid], ts=ts, wait=ts2 - ts, o=o, py=bool(PY.search(cmd or "")), cmd=(cmd or "")[:400], txt=ct[:500]))
json.dump(out, open(sys.argv[1], "w"))
print(len(out))
