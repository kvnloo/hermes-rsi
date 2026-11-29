"""Round 4 sanity checks for kanban_reopen.py: task-id coverage, filter funnel, follow-up opening text, logged-vs-reconstructed
evidence_present agreement (control arm). usage: python -I kanban_checks.py <work_dir>"""
import ast, collections, json, re, sqlite3, sys
from pathlib import Path

src = Path(__file__).resolve().parents[1] / "__init__.py"
text = src.read_text()
keep = [ast.get_source_segment(text, n) for n in ast.parse(text).body
        if (isinstance(n, ast.FunctionDef) and n.name == "evidence_present")
        or (isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") in ("MUTATION_TOOLS", "EVIDENCE_TOOLS"))]
ns = {}
exec("from __future__ import annotations\n" + "\n".join(keep), ns)
ev = ns["evidence_present"]
work = Path(sys.argv[1])


def tools_of(c, sid):
    t = []
    for (tcs,) in c.execute("select tool_calls from messages where session_id=? and role='assistant' and tool_calls is not null and (active=1 or compacted=1) order by id", (sid,)):
        try:
            t += [x["function"]["name"] for x in json.loads(tcs)]
        except Exception:
            pass
    return t


for prof in ("tek", "poteto"):
    c = sqlite3.connect(f"file:/Users/kvn/.hermes/profiles/{prof}/state.db?mode=ro", uri=True)
    sess = c.execute("select id, started_at from sessions where source='kanban'").fetchall()
    openers = collections.Counter()
    tid_of = {}
    for sid, st in sess:
        r = c.execute("select content from messages where session_id=? and role='user' and (active=1 or compacted=1) order by id limit 1", (sid,)).fetchone()
        s = (r[0] or "") if r else ""
        m = re.search(r"Kanban task (t_\w+)", s[:300])
        if m:
            tid_of[sid] = m.group(1)
        else:
            openers[re.sub(r"\d+", "N", s[:50])] += 1
    print(prof, "kanban sessions", len(sess), "with task id (active|compacted)", len(tid_of), "tasks", len(set(tid_of.values())))
    print(" top non-task openers:", openers.most_common(5))
    # control-arm agreement (poteto only; decisions log is poteto)
    if prof == "poteto":
        d = sqlite3.connect(work / "data.db")
        agree = tot = 0
        for sid, kind, have in d.execute("select session_id, evidence, evidence_present from decisions where arm='control'"):
            if c.execute("select 1 from sessions where id=?", (sid,)).fetchone() is None:
                continue
            tot += 1
            agree += int(ev(tools_of(c, sid), kind or "run") == bool(have))
        print(" control-arm agreement logged vs reconstructed (all sources, whole-session tools):", agree, "/", tot)
