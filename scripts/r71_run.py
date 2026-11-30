import json, sqlite3, sys
sys.path.insert(0, "/Volumes/sandbox/tek/rsi-lab/wt/failures/sidecar")
from rsi_sidecar import toolfail as T
c = sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro", uri=True)
S = {r[0]: r[1:] for r in c.execute("select id, source, api_call_count, input_tokens, cache_read_tokens, cache_write_tokens from sessions where source!='cron'")}
calls = {}; asst = {}; cur = {}
for sid, role, ts, tcs, ct, tcl in c.execute("select session_id, role, timestamp, tool_calls, coalesce(length(content),0), coalesce(length(tool_calls),0) from messages where active=1 order by session_id, id"):
    if sid not in S: continue
    cur[sid] = cur.get(sid, 0) + ct + tcl
    if role == 'assistant':
        asst.setdefault(sid, []).append(cur[sid])
        if tcs:
            try:
                for tc in json.loads(tcs):
                    calls[tc.get("id") or tc.get("call_id")] = (sid, ts, cur[sid])
            except Exception: pass
res = {"w1": 0.0, "wcap": 0.0, "wraw": 0.0}; n = 0; ws = []
for tcid, ts2, content in c.execute("select tool_call_id, timestamp, content from messages where role='tool' and tool_call_id is not null and active=1"):
    if tcid in calls and ts2 - calls[tcid][1] >= 300 and T.classify(content) == "tool_timeout":
        sid, _, cc = calls[tcid]
        src, ac, inp, cr, cw = S[sid]
        if not ac: continue
        base = (inp + cr + cw) / ac
        m = sum(asst[sid]) / len(asst[sid])
        w = cc / m if m else 1
        n += 1; ws.append(w)
        res["w1"] += base; res["wraw"] += base * w; res["wcap"] += base * min(w, 3)
tot_cw = sum(v[4] for v in S.values()); tot_all = sum(v[2]+v[3]+v[4] for v in S.values())
ws.sort()
out = dict(waits=n, tokens={k: round(v) for k, v in res.items()},
  share_cw={k: round(v/tot_cw, 4) for k, v in res.items()}, share_prompt={k: round(v/tot_all, 5) for k, v in res.items()},
  w_median=round(ws[len(ws)//2], 2), w_max=round(ws[-1], 2), w_mean=round(sum(ws)/len(ws), 2))
print(json.dumps(out, indent=1))
open("/Volumes/sandbox/tek/rsi-lab/wt/tokenomics/results/r71_out.json", "w").write(json.dumps(out, indent=1))
