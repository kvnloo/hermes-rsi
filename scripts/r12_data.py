"""r12 data: per session, first blocked pycmd (terminal, deny/timeout) from r11_rows.json, then next calls (all tools) up to 8.
Control: first PASSING pycmd call per session in sessions with no blocked pycmd.
Usage: python -I r12_data.py rows.json out.json"""
import sqlite3, json, sys
H = "/Users/kvn/.hermes/profiles/"
rows = json.load(open(sys.argv[1]))
first = {}
bysid = {}
for r in rows:
    if r["py"]:
        bysid.setdefault((r["p"], r["sid"]), []).append(r)
for k, lst in bysid.items():
    lst.sort(key=lambda r: (r["ts"], r["mid"]))
    b = next((r for r in lst if r["o"] in ("deny", "timeout")), None)
    if b:
        first[k] = ("blocked", b["mid"], b["ts"], b["o"], b["src"])
    elif lst[0]["o"] == "other":
        first[k] = ("pass", lst[0]["mid"], lst[0]["ts"], "pass", lst[0]["src"])
out = []
for p in ("tek", "poteto", "pc"):
    c = sqlite3.connect("file:%s%s/state.db?mode=ro" % (H, p), uri=True)
    for (pp, sid), (kind, mid, ts, arm, src) in first.items():
        if pp != p:
            continue
        calls = []
        for m, t, tcs in c.execute("select id,timestamp,tool_calls from messages where session_id=? and role='assistant' and tool_calls is not null and active=1 and id>? order by id limit 8", (sid, mid)):
            try:
                for tc in json.loads(tcs):
                    f = tc.get("function", {})
                    calls.append(dict(mid=m, ts=t, name=f.get("name"), args=(f.get("arguments") or "")[:int(sys.argv[3]) if len(sys.argv) > 3 else 350]))
            except Exception:
                pass
        out.append(dict(p=p, sid=sid, kind=kind, arm=arm, src=src, ts=ts, mid=mid, nxt=calls[:8]))
json.dump(out, open(sys.argv[2], "w"))
print(len(out), sum(1 for o in out if o["kind"] == "blocked"))
