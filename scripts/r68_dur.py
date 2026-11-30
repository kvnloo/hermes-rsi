# r68: tool_timeout call-to-result duration by profile x period (row selection = r66/r67: ro, active=1, -wal lower bound).
import sys, json, sqlite3, collections, datetime
from pathlib import Path
sys.path.insert(0, "/Volumes/sandbox/tek/rsi-lab/wt/failures/sidecar")
from rsi_sidecar import toolfail as T
CUT_S = 400  # long-value cut between the 180 s and 600 s settings
res, rows_all = {}, []
for p in ("tek", "poteto", "pc"):
    c = sqlite3.connect("file:" + str(Path.home()) + "/.hermes/profiles/" + p + "/state.db?mode=ro", uri=True)
    calls = {}
    for sid, ts, tcs in c.execute("select session_id, timestamp, tool_calls from messages where role='assistant' and tool_calls is not null and active=1"):
        try:
            for tc in json.loads(tcs):
                f = tc.get("function") or {}
                a = f.get("arguments")
                try:
                    a = json.loads(a) if isinstance(a, str) else (a or {})
                except Exception:
                    a = {}
                req = a.get("timeout") if isinstance(a, dict) else None
                calls[tc.get("id") or tc.get("call_id")] = (ts, f.get("name"), req)
        except Exception:
            pass
    cut = c.execute("select max(timestamp) from messages where active=1").fetchone()[0] - 7 * 86400
    for tcid, ts2, content in c.execute("select tool_call_id, timestamp, content from messages where role='tool' and tool_call_id is not null and active=1"):
        if tcid in calls and T.classify(content) == "tool_timeout":
            ts, name, req = calls[tcid]
            rows_all.append(dict(p=p, per="recent" if ts >= cut else "earlier", d=ts2 - ts, name=name, req=req,
                                 day=datetime.datetime.utcfromtimestamp(ts).strftime("%m-%d")))


def summ(v):
    if not v:
        return {"n": 0}
    d = sorted(x["d"] for x in v)
    return {"n": len(d), "share_ge400": round(sum(1 for x in d if x >= CUT_S) / len(d), 3), "median_s": round(d[len(d) // 2], 1),
            "mean_h": round(sum(d) / len(d) / 3600, 4), "total_h": round(sum(d) / 3600, 2)}


PER = ("recent", "earlier")
res["cells"] = {p + "/" + per: summ([r for r in rows_all if r["p"] == p and r["per"] == per]) for p in ("tek", "poteto", "pc") for per in PER}
res["all"] = summ(rows_all)
res["req_timeout_values"] = collections.Counter(str(r["req"]) for r in rows_all).most_common(12)
res["by_name"] = collections.Counter(r["name"] for r in rows_all).most_common(8)
res["tek_by_req"] = {k: {per: summ([r for r in rows_all if r["p"] == "tek" and str(r["req"]) == k and r["per"] == per]) for per in PER}
                     for k in sorted({str(r["req"]) for r in rows_all if r["p"] == "tek"})}
res["tek_by_name"] = {k: {per: summ([r for r in rows_all if r["p"] == "tek" and r["name"] == k and r["per"] == per]) for per in PER}
                      for k, _ in res["by_name"][:4]}
day = collections.defaultdict(list)
for r in rows_all:
    day[(r["p"], r["day"])].append(r["d"])
res["day"] = {p + " " + d: {"n": len(v), "median_s": round(sorted(v)[len(v) // 2], 1), "share_ge400": round(sum(1 for x in v if x >= CUT_S) / len(v), 3)} for (p, d), v in sorted(day.items())}
print(json.dumps(res, indent=1))
Path("/Volumes/sandbox/tek/rsi-lab/tracks/failures/results/r68_out.json").write_text(json.dumps(res, indent=1))
