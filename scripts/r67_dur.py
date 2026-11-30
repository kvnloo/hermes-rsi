import sys, json, sqlite3, statistics as S
from pathlib import Path
sys.path.insert(0, "/Volumes/sandbox/tek/rsi-lab/wt/failures/sidecar")
from rsi_sidecar import toolfail as T
res = {}
allv = []
for p in ("tek", "poteto", "pc"):
    c = sqlite3.connect("file:" + str(Path.home()) + "/.hermes/profiles/" + p + "/state.db?mode=ro", uri=True)
    calls = {}
    for sid, ts, tcs in c.execute("select session_id, timestamp, tool_calls from messages where role='assistant' and tool_calls is not null and active=1"):
        try:
            for tc in json.loads(tcs):
                calls[tc.get("id") or tc.get("call_id")] = (sid, ts)
        except Exception:
            pass
    cut = c.execute("select max(timestamp) from messages where active=1").fetchone()[0] - 7 * 86400
    cells = {"recent": [], "earlier": []}
    for tcid, ts2, content in c.execute("select tool_call_id, timestamp, content from messages where role='tool' and tool_call_id is not null and active=1"):
        if tcid in calls and T.classify(content) == "approval_timeout":
            ts = calls[tcid][1]
            cells["recent" if ts >= cut else "earlier"].append(ts2 - ts)
    for k, v in cells.items():
        if not v:
            res[p + "/" + k] = {"n": 0}
            continue
        allv += v
        res[p + "/" + k] = {"n": len(v), "share_ge1000s": sum(1 for x in v if x >= 1000) / len(v),
                            "mean_h": S.mean(v) / 3600, "median_s": S.median(v), "p10_s": sorted(v)[int(.1 * len(v))],
                            "p90_s": sorted(v)[int(.9 * len(v))], "total_h": sum(v) / 3600}
res["all"] = {"n": len(allv), "mean_h": S.mean(allv) / 3600, "total_h": sum(allv) / 3600, "share_ge1000s": sum(1 for x in allv if x >= 1000) / len(allv)}
print(json.dumps(res, indent=1))
Path("/Volumes/sandbox/tek/rsi-lab/tracks/failures/results/r67_out.json").write_text(json.dumps(res, indent=1))
