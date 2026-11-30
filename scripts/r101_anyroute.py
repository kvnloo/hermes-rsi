"""r101 post hoc, exposure only: skill BODY string in any user row or the joined system prompt. Same windows as r101_run.py."""
import json
import sqlite3
import sys

H = "/Users/kvn/.hermes/profiles/"
BODY = "Unattended work without approval waits"
W = {"PRE": (1795824000.0, 1795944934.0), "POST": (1795944934.0, 1796032800.0), "LAST6": (1796011200.0, 1796032800.0)}
Q = ("select count(*), ifnull(sum(u),0), ifnull(sum(sp),0), ifnull(sum(u or sp),0) from (select "
     "exists(select 1 from messages m where m.session_id=s.id and m.role='user' and instr(m.content,?1)>0) u, "
     "instr(coalesce(p.prompt, s.system_prompt, ''),?1)>0 sp from sessions s "
     "left join system_prompts p on p.hash=s.system_prompt_hash "
     "where s.source='kanban' and s.started_at>=?2 and s.started_at<?3)")
out = {}
for p in ("tek", "poteto", "pc"):
    c = sqlite3.connect("file:%s%s/state.db?mode=ro" % (H, p), uri=True)
    for name, (lo, hi) in W.items():
        out["%s %s" % (name, p)] = dict(zip(("n", "user_row", "system_prompt", "any"), c.execute(Q, (BODY, lo, hi)).fetchone()))
for name in W:
    out[name + " pooled"] = {k: sum(out["%s %s" % (name, p)][k] for p in ("tek", "poteto", "pc")) for k in ("n", "user_row", "system_prompt", "any")}
print(json.dumps(out, indent=1))
with open(sys.argv[1], "w") as f:
    json.dump(out, f, indent=1)
