"""r29: logged vs state.db-reconstructed evidence_present (prereg results/r29_prereg.md)."""
import ast, json, math, os, sqlite3, collections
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


def wilson(k, n):
    if n == 0:
        return (None, None)
    z = 1.96
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return round(c - h, 3), round(c + h, 3)


rows = d.execute("select session_id, ts, arm, evidence, evidence_present from decisions").fetchall()
res = []
for sid, ts, arm, kind, have in rows:
    if s.execute("select 1 from sessions where id=?", (sid,)).fetchone() is None:
        res.append(dict(sid=sid, arm=arm, joined=False, why="no session"))
        continue
    lh = s.execute("select max(timestamp) from messages where session_id=? and role='user' and timestamp<=?", (sid, ts)).fetchone()[0] or 0
    tools = []
    q = ("select tool_calls from messages where session_id=? and role='assistant' and tool_calls is not null "
         "and (active=1 or compacted=1) and timestamp>? and timestamp<=? order by id")
    for (tc,) in s.execute(q, (sid, lh, ts)):
        try:
            tools += [x["function"]["name"] for x in json.loads(tc)]
        except Exception:
            pass
    if not tools:
        res.append(dict(sid=sid, arm=arm, joined=False, why="no tools in window"))
        continue
    rec = ev(tools, kind or "run")
    res.append(dict(sid=sid, arm=arm, joined=True, kind=kind, logged=int(have), rec=int(rec), ntools=len(tools)))

J = [r for r in res if r["joined"]]
out = dict(n=len(rows), joined=len(J), join_rate=round(len(J) / len(rows), 3),
           unjoined=dict(collections.Counter(r["why"] for r in res if not r["joined"])))
flip = [r for r in J if r["logged"] != r["rec"]]
out["flip"] = dict(k=len(flip), n=len(J), share=round(len(flip) / len(J), 3) if J else None, ci=wilson(len(flip), len(J)))
out["table_logged_x_rec"] = {"L%dR%d" % (l, r): sum(1 for x in J if x["logged"] == l and x["rec"] == r) for l in (0, 1) for r in (0, 1)}
lm = [r for r in J if r["logged"] == 0]
k = sum(r["rec"] == 0 for r in lm)
out["logged_missing"] = dict(n=len(lm), agree=k, ci=wilson(k, len(lm)))
out["flip_by_arm"] = {a: dict(n=sum(r["arm"] == a for r in J), flips=sum(r["arm"] == a for r in flip)) for a in ("control", "treat")}
out["unjoined_by_arm"] = dict(collections.Counter(r["arm"] for r in res if not r["joined"]))
out["flip_by_direction"] = dict(collections.Counter("L%d->R%d" % (r["logged"], r["rec"]) for r in flip))
G = out["join_rate"] >= 0.9
out["G_pass"] = G
out["verdict_hint"] = "VOID" if not G else ("PASS" if out["flip"]["share"] <= 0.15 else "FAIL")
json.dump(dict(summary=out, rows=res), open(os.path.join(os.path.dirname(__file__), "..", "results", "r29_join.json"), "w"), indent=1)
print(json.dumps(out, indent=1))
