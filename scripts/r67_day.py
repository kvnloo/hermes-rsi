# post hoc (after r67 result): approval_timeout counts by profile x UTC day x duration bucket
import sys, json, sqlite3, datetime
from pathlib import Path
sys.path.insert(0, "/Volumes/sandbox/tek/rsi-lab/wt/failures/sidecar")
from rsi_sidecar import toolfail as T
out = {}
for p in ("tek", "poteto", "pc"):
    c = sqlite3.connect("file:" + str(Path.home()) + "/.hermes/profiles/" + p + "/state.db?mode=ro", uri=True)
    calls = {}
    for sid, ts, tcs in c.execute("select session_id, timestamp, tool_calls from messages where role='assistant' and tool_calls is not null and active=1"):
        try:
            for tc in json.loads(tcs):
                calls[tc.get("id") or tc.get("call_id")] = ts
        except Exception:
            pass
    for tcid, ts2, content in c.execute("select tool_call_id, timestamp, content from messages where role='tool' and tool_call_id is not null and active=1"):
        if tcid in calls and T.classify(content) == "approval_timeout":
            d = ts2 - calls[tcid]
            b = "~300" if d < 450 else ("~604" if d < 1000 else "~1805")
            day = datetime.datetime.fromtimestamp(calls[tcid], datetime.timezone.utc).strftime("%m-%d")
            k = out.setdefault(p + " " + day, {"~300": 0, "~604": 0, "~1805": 0})
            k[b] += 1
for k in sorted(out):
    print(k, out[k])
Path("/Volumes/sandbox/tek/rsi-lab/wt/failures/results/r67_day.json").write_text(json.dumps(out, indent=1))
