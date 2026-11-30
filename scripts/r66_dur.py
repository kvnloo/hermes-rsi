import sys, json, sqlite3, statistics as S
from pathlib import Path
sys.path.insert(0, "/Volumes/sandbox/tek/rsi-lab/wt/failures/sidecar")
from rsi_sidecar import toolfail as T

ASSUMED = {"approval_timeout": 0.5, "tool_timeout": 0.10}
out = {}
for p in ("tek", "poteto", "pc"):
    c = sqlite3.connect(f"file:{Path.home()}/.hermes/profiles/{p}/state.db?mode=ro", uri=True)
    calls = {}
    for sid, ts, tcs in c.execute("select session_id, timestamp, tool_calls from messages where role='assistant' and tool_calls is not null and active=1"):
        try:
            for tc in json.loads(tcs):
                calls[tc.get("id") or tc.get("call_id")] = (sid, ts)
        except Exception:
            pass
    # next message ts per session after a given ts
    for tcid, ts2, content in c.execute("select tool_call_id, timestamp, content from messages where role='tool' and tool_call_id is not null and active=1"):
        if tcid not in calls:
            continue
        cls = T.classify(content)
        if not cls:
            continue
        sid, ts = calls[tcid]
        nxt = c.execute("select min(timestamp) from messages where session_id=? and timestamp>? and role!='tool' and active=1", (sid, ts2)).fetchone()[0]
        out.setdefault(cls, []).append((ts2 - ts, (nxt - ts2) if nxt else None))

def grp(cls):
    return cls if cls in ASSUMED else "guards"
g = {}
for cls, v in out.items():
    g.setdefault(grp(cls), []).extend(v)
res = {}
for name, v in sorted(g.items()):
    d = [x[0] / 3600 for x in v]
    n2 = [x[1] / 3600 for x in v if x[1] is not None]
    cap = lambda xs: [min(x, 0.5) for x in xs]
    res[name] = {"n": len(d), "call_to_result_h_median": S.median(d), "mean": S.mean(d), "p90": sorted(d)[int(.9 * len(d))],
                 "total_h": sum(d), "zero_dur_frac": sum(1 for x in d if x <= 0) / len(d),
                 "result_to_next_h_median": S.median(n2) if n2 else None, "result_to_next_total_h_cap0.5": sum(cap(n2)),
                 "assumed": ASSUMED.get(name, 0.02)}
per = {c: {"n": len(v), "median_h": S.median([x[0] / 3600 for x in v])} for c, v in sorted(out.items())}
print(json.dumps({"groups": res, "per_class": per}, indent=1))
Path("/Volumes/sandbox/tek/rsi-lab/tracks/failures/results/r66_out.json").write_text(json.dumps({"groups": res, "per_class": per}, indent=1))
