# r67 count gate: approval_timeout counts per profile x period (no durations read). Row selection = r66_dur.py.
import sys, json, sqlite3
from pathlib import Path
sys.path.insert(0, "/Volumes/sandbox/tek/rsi-lab/wt/failures/sidecar")
from rsi_sidecar import toolfail as T
res = {}
for p in ("tek", "poteto", "pc"):
    c = sqlite3.connect("file:" + str(Path.home()) + "/.hermes/profiles/" + p + "/state.db?mode=ro", uri=True)
    calls = {}
    for sid, ts, tcs in c.execute("select session_id, timestamp, tool_calls from messages where role='assistant' and tool_calls is not null and active=1"):
        try:
            for tc in json.loads(tcs):
                calls[tc.get("id") or tc.get("call_id")] = (sid, ts)
        except Exception:
            pass
    mx = c.execute("select max(timestamp), min(timestamp) from messages where active=1").fetchone()
    cut = mx[0] - 7 * 86400
    n = {"recent": 0, "earlier": 0}
    tsl = []
    for tcid, ts2, content in c.execute("select tool_call_id, timestamp, content from messages where role='tool' and tool_call_id is not null and active=1"):
        if tcid in calls and T.classify(content) == "approval_timeout":
            n["recent" if calls[tcid][1] >= cut else "earlier"] += 1
            tsl.append(calls[tcid][1])
    res[p] = dict(store_min=mx[1], store_max=mx[0], cut=cut, first_timeout=min(tsl) if tsl else None, **n)
print(json.dumps(res, indent=1))
print("total", sum(r["recent"] + r["earlier"] for r in res.values()))
