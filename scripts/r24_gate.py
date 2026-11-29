"""r24 gate: count terminal approval_timeouts (kanban+subagent) after r10 commit e9aea29 (2026-11-29T09:35:34Z) up to now-1h.
No shape is computed here; this only counts the denominator."""
import sqlite3, json, sys, time
sys.path.insert(0, "/Volumes/sandbox/tek/rsi-lab/wt/failures/sidecar")
from rsi_sidecar import toolfail as T
H = "/Users/kvn/.hermes/profiles/"
B = 1795944934.0  # 2026-11-29T09:35:34Z
END = time.time() - 3600
n = t = 0
for p in ("tek", "poteto", "pc"):
    c = sqlite3.connect("file:%s%s/state.db?mode=ro" % (H, p), uri=True)
    src = {r[0]: r[1] for r in c.execute("select id,source from sessions")}
    ids = set()
    for sid, ts, tcs in c.execute("select session_id,timestamp,tool_calls from messages where role='assistant' and tool_calls is not null and active=1 and timestamp>? and timestamp<=?", (B, END)):
        if src.get(sid) not in ("kanban", "subagent"):
            continue
        try:
            for tc in json.loads(tcs):
                if tc.get("function", {}).get("name") == "terminal":
                    ids.add(tc.get("id") or tc.get("call_id"))
        except Exception:
            pass
    pt = pn = 0
    for tcid, content in c.execute("select tool_call_id,content from messages where role='tool' and tool_call_id is not null and active=1 and timestamp>?", (B,)):
        if tcid in ids:
            pn += 1
            pt += T.classify(content) == "approval_timeout"
    print(p, "calls", pn, "timeouts", pt)
    n += pn
    t += pt
print("TOTAL calls", n, "timeouts", t, "end", END)
