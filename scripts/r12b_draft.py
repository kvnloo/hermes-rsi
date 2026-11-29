"""r12b: per treated unit, the draft (last assistant text, no tool calls, at/before ts) vs the post-nudge final,
truncated at the first non-nudge user message. usage: python -I r12b_draft.py <decisions_db> <state_db> <out.json>"""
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
    pre = s.execute("select role, tool_calls, content, timestamp from messages where session_id=? and timestamp<=? order by timestamp", (sid, ts)).fetchall()
    drafts = [(c, t) for r, tc, c, t in pre if r == "assistant" and not tc and c]
    post = s.execute("select role, tool_calls, content, timestamp from messages where session_id=? and timestamp>? order by timestamp", (sid, ts)).fetchall()
    users, span, cut = [], [], None
    for r, tc, c, t in post:
        if r == "user":
            users.append((t - ts, (c or "")[:300]))
            if cut is None:
                cut = t
        if cut is None or t < cut:
            span.append((r, tc, c, t))
    calls = []
    for r, tc, c, t in span:
        if r == "assistant" and tc:
            try:
                for x in json.loads(tc):
                    f = x.get("function", x)
                    calls.append([f.get("name"), str(f.get("arguments") or "")[:400]])
            except Exception:
                calls.append(["?", tc[:200]])
    fin = [c for r, tc, c, t in span if r == "assistant" and not tc and c]
    out.append(dict(sid=sid, ts=ts, draft=drafts[-1][0][:2500] if drafts else None,
                    draft_age_s=(ts - drafts[-1][1]) if drafts else None,
                    final=fin[-1][:2500] if fin else None, n_calls=len(calls), calls=calls,
                    first_user_after=users[:1], n_span=len(span)))
json.dump(out, open(sys.argv[3], "w"), indent=1)
for u in out:
    print(u["sid"][:8], "draft" if u["draft"] else "NODRAFT", u["draft_age_s"], "final" if u["final"] else "NOFINAL", u["n_calls"], u["first_user_after"][:1])
