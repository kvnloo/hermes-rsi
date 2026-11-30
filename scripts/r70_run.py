import json, sqlite3, sys
sys.path.insert(0, "/Volumes/sandbox/tek/rsi-lab/wt/failures/sidecar")
from rsi_sidecar import toolfail as T
c = sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro", uri=True)
S = {r[0]: r[1:] for r in c.execute("select id, source, api_call_count, input_tokens, cache_read_tokens, cache_write_tokens from sessions where source!='cron'")}
calls = {}
for sid, ts, tcs in c.execute("select session_id, timestamp, tool_calls from messages where role='assistant' and tool_calls is not null and active=1"):
    if sid not in S:
        continue
    try:
        for tc in json.loads(tcs):
            calls[tc.get("id") or tc.get("call_id")] = (sid, ts)
    except Exception:
        pass
n = 0
ub = 0.0
ub_w = 0.0
per = {}
for tcid, ts2, content in c.execute("select tool_call_id, timestamp, content from messages where role='tool' and tool_call_id is not null and active=1"):
    if tcid in calls and ts2 - calls[tcid][1] >= 300 and T.classify(content) == "tool_timeout":
        sid = calls[tcid][0]
        src, ac, inp, cr, cw = S[sid]
        if not ac:
            continue
        n += 1
        ub += (inp + cr + cw) / ac
        ub_w += cw / ac
        per[src] = per.get(src, 0) + 1
tot_cw = sum(v[4] for v in S.values())
tot_all = sum(v[2] + v[3] + v[4] for v in S.values())
out = dict(waits=n, by_source=per, ub_tokens=round(ub), ub_cw_variant=round(ub_w), total_cache_write=tot_cw, total_prompt=tot_all,
           share_cw_ub=round(ub / tot_cw, 4), share_cw_variant=round(ub_w / tot_cw, 4), share_prompt_ub=round(ub / tot_all, 4))
print(json.dumps(out, indent=1))
open("/Volumes/sandbox/tek/rsi-lab/wt/tokenomics/results/r70_out.json", "w").write(json.dumps(out, indent=1))
