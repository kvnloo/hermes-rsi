"""r12: post-nudge yield on treated evidence-missing fires (poteto, read-only).
usage: python -I r12_yield.py <decisions_db> <state_db> <out.json>"""
import json, sqlite3, sys
d = sqlite3.connect(f"file:{sys.argv[1]}?mode=ro&immutable=1", uri=True)
s = sqlite3.connect(f"file:{sys.argv[2]}?mode=ro&immutable=1", uri=True)
rows = d.execute("select session_id, ts, arm, evidence_present from decisions order by session_id, ts").fetchall()
last, units = {}, []
for sid, ts, arm, ev in rows:
    if ev != 0 or ts - last.get(sid, -1e9) < 60:
        continue
    last[sid] = ts
    if arm == "treat":
        units.append((sid, ts))
out = []
for sid, ts in units:
    msgs = s.execute("select role, tool_calls, substr(content,1,800), timestamp from messages where session_id=? and timestamp>? order by timestamp", (sid, ts)).fetchall()
    calls = []
    for role, tc, c, t in msgs:
        if role == "assistant" and tc:
            try:
                for x in json.loads(tc):
                    f = x.get("function", x)
                    calls.append([f.get("name"), str(f.get("arguments") or "")[:300]])
            except Exception:
                calls.append(["?", tc[:200]])
    final = [c for r, tc, c, _ in msgs if r == "assistant" and not tc and c]
    out.append(dict(sid=sid, ts=ts, n_msgs=len(msgs), calls=calls, final=final[-1] if final else None))
json.dump(out, open(sys.argv[3], "w"), indent=1)
print(len(out), "treated evidence-missing units")
for u in out:
    print(u["sid"][:8], u["n_msgs"], [c[0] for c in u["calls"]])
