"""Round 4: does 'evidence missing at the end of a kanban session' (plugin's own evidence_present) associate with the
task being re-dispatched later? Label-free, read-only. usage: python -I kanban_reopen.py <out.json>
Unit = kanban session whose last active message is a clean assistant text (a stop-gate moment).
tools = every tool call in the session (a kanban session is one turn). Outcome = a later session with the same task id
starts after this session's last message. Kill rule: exclude tasks with >10 sessions (recurring jobs); censor sessions
within 24h of the db max. Cluster bootstrap by task id. Association only: not randomized."""
import ast, json, random, re, sqlite3, sys
from pathlib import Path

src = Path(__file__).resolve().parents[1] / "__init__.py"
text = src.read_text()
keep = []
for n in ast.parse(text).body:
    if (isinstance(n, ast.FunctionDef) and n.name == "evidence_present") or (
            isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") in ("MUTATION_TOOLS", "EVIDENCE_TOOLS")):
        keep.append(ast.get_source_segment(text, n))
ns = {}
exec("from __future__ import annotations\n" + "\n".join(keep), ns)
ev = ns["evidence_present"]

rows = []
for prof in ("tek", "poteto"):
    c = sqlite3.connect(f"file:/Users/kvn/.hermes/profiles/{prof}/state.db?mode=ro", uri=True)
    tmax = c.execute("select max(last_activity_at) from sessions").fetchone()[0] or 0
    for sid, st in c.execute("select id, started_at from sessions where source='kanban'").fetchall():
        ms = c.execute("select role, content, tool_calls, timestamp from messages where session_id=? and active=1 order by id", (sid,)).fetchall()
        if not ms or ms[0][0] != "user":
            continue
        m = re.match(r"# Kanban task (t_\w+)", ms[0][1] or "")
        if not m:
            continue
        tools = []
        for r, ct, tcs, ts in ms:
            if r == "assistant" and tcs:
                try:
                    tools += [x["function"]["name"] for x in json.loads(tcs)]
                except Exception:
                    pass
        last = ms[-1]
        clean = last[0] == "assistant" and not last[2] and bool((last[1] or "").strip())
        rows.append(dict(prof=prof, tid=m.group(1), sid=sid, start=st, end=last[3], clean=clean, tools=tools, tmax=tmax))

by = {}
for r in rows:
    by.setdefault((r["prof"], r["tid"]), []).append(r)
units = []
funnel = dict(total=len(rows), recurring_gt10=0, no_clean_end=0, last_24h=0)
for k, g in by.items():
    if len(g) > 10:
        funnel["recurring_gt10"] += len(g)
        continue
    for r in g:
        if not r["clean"]:
            funnel["no_clean_end"] += 1
            continue
        if r["end"] > r["tmax"] - 86400:
            funnel["last_24h"] += 1
            continue
        re_ = int(any(o["start"] > r["end"] for o in g if o is not r))
        nt = len(r["tools"])
        u = dict(key=k, re=re_, n=nt, prof=r["prof"],
                 bucket="0" if nt == 0 else "1-9" if nt < 10 else "10-29" if nt < 30 else "30+")
        for kd in ("lookup", "run"):
            u["miss_" + kd] = int(not ev(r["tools"], kd))
        units.append(u)

random.seed(0)


def crude(us, kd):
    a = [u["re"] for u in us if u[kd]]
    b = [u["re"] for u in us if not u[kd]]
    return (sum(a) / len(a) - sum(b) / len(b)) if a and b else None


def stratified(us, kd):
    num = den = 0
    for key in {(u["bucket"], u["prof"]) for u in us}:
        s = [u for u in us if (u["bucket"], u["prof"]) == key]
        a = [u["re"] for u in s if u[kd]]
        b = [u["re"] for u in s if not u[kd]]
        if a and b:
            w = len(a) * len(b) / (len(a) + len(b))
            num += w * (sum(a) / len(a) - sum(b) / len(b))
            den += w
    return num / den if den else None


out = dict(funnel=funnel, unit_tasks=len({u["key"] for u in units}), sessions_with_task=len(rows), tasks=len(by), units=len(units),
           reopen_events=sum(u["re"] for u in units), reopen_rate=round(sum(u["re"] for u in units) / max(1, len(units)), 3))
tids = sorted({u["key"] for u in units})
bykey = {}
for u in units:
    bykey.setdefault(u["key"], []).append(u)
for kd in ("miss_lookup", "miss_run"):
    cell = {f"miss={a},re={b}": sum(1 for u in units if u[kd] == a and u["re"] == b) for a in (0, 1) for b in (0, 1)}
    boots = []
    for _ in range(1000):
        us = [u for t in (random.choice(tids) for _ in tids) for u in bykey[t]]
        v = stratified(us, kd)
        if v is not None:
            boots.append(v)
    boots.sort()
    strata = {}
    for key in sorted({(u["bucket"], u["prof"]) for u in units}):
        s = [u for u in units if (u["bucket"], u["prof"]) == key]
        strata["/".join(key)] = {f"m{a}r{b}": sum(1 for u in s if u[kd] == a and u["re"] == b) for a in (0, 1) for b in (0, 1)}
    out[kd] = dict(cells=cell, miss_share=round(sum(u[kd] for u in units) / max(1, len(units)), 3), crude_rd=crude(units, kd),
                   strat_rd=stratified(units, kd), ci95=[boots[int(.025 * len(boots))], boots[int(.975 * len(boots))]] if boots else None,
                   strata=strata)
Path(sys.argv[1]).write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
