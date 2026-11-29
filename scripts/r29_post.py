"""r29 post hoc (not preregistered): unjoined rows, whole-session negative control, platform/kind split."""
import ast, json, os, sqlite3, collections
from pathlib import Path

src = Path(__file__).resolve().parents[1] / "__init__.py"
text = src.read_text()
keep = [ast.get_source_segment(text, n) for n in ast.parse(text).body
        if (isinstance(n, ast.FunctionDef) and n.name == "evidence_present")
        or (isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") in ("MUTATION_TOOLS", "EVIDENCE_TOOLS"))]
ns = {}
exec("from __future__ import annotations\n" + "\n".join(keep), ns)
ev = ns["evidence_present"]
d = sqlite3.connect("file:/Users/kvn/.hermes/profiles/poteto/plugin-data/rsi/data.db?mode=ro&immutable=1", uri=True)
s = sqlite3.connect("file:" + os.path.expanduser("~/.hermes/profiles/poteto/state.db") + "?mode=ro&immutable=1", uri=True)
Q = ("select tool_calls from messages where session_id=? and role='assistant' and tool_calls is not null "
     "and (active=1 or compacted=1) and timestamp>? and timestamp<=? order by id")


def tools_between(sid, lo, hi):
    t = []
    for (tc,) in s.execute(Q, (sid, lo, hi)):
        try:
            t += [x["function"]["name"] for x in json.loads(tc)]
        except Exception:
            pass
    return t


rows = d.execute("select session_id, ts, arm, evidence, evidence_present, platform, n_changed from decisions").fetchall()
out = dict(unjoined=[], by_platform=collections.Counter(), multi_turn=0, neg_control=dict(n=0, flips=0, to_missing=0, to_present=0),
           multi_by_platform=collections.Counter(), kinds=collections.Counter())
for sid, ts, arm, kind, have, plat, nch in rows:
    lh = s.execute("select max(timestamp) from messages where session_id=? and role='user' and timestamp<=?", (sid, ts)).fetchone()[0] or 0
    win = tools_between(sid, lh, ts)
    nuser = s.execute("select count(*) from messages where session_id=? and role='user' and timestamp<=?", (sid, ts)).fetchone()[0]
    out["kinds"][kind] += 1
    if not win:
        info = s.execute("select count(*), sum(role='assistant'), sum(tool_calls is not null), sum(active=1), sum(compacted=1), min(timestamp), max(timestamp) from messages where session_id=?", (sid,)).fetchone()
        sess_exists = s.execute("select 1 from sessions where id=?", (sid,)).fetchone() is not None
        out["unjoined"].append(dict(sid=sid, arm=arm, platform=plat, n_changed=nch, ts=ts, logged=have, kind=kind, sess_exists=sess_exists,
                                    msg_count=info[0], asst=info[1], with_tc=info[2], active=info[3], compacted=info[4], tmin=info[5], tmax=info[6], user_msgs_before=nuser,
                                    all_session_tools=len(tools_between(sid, 0, 1e12))))
        continue
    out["by_platform"][plat] += 1
    if nuser > 1:
        out["multi_turn"] += 1
        out["multi_by_platform"][plat] += 1
        whole = tools_between(sid, 0, ts)
        rec = ev(whole, kind or "run")
        nc = out["neg_control"]
        nc["n"] += 1
        if int(rec) != have:
            nc["flips"] += 1
            nc["to_present" if rec else "to_missing"] += 1
for k in ("by_platform", "multi_by_platform", "kinds"):
    out[k] = dict(out[k])
json.dump(out, open(os.path.join(os.path.dirname(__file__), "..", "results", "r29_post.json"), "w"), indent=1)
print(json.dumps(out, indent=1))
