# post hoc (no model fit): missing result timestamps and hours by class on train first-pos; guards-at-0 hours total
import sqlite3
from pathlib import Path as P
src = open("/Volumes/sandbox/tek/rsi-lab/wt/failures/scripts/r62_run.py").read().split("def evalset")[0]
g = {}
exec(compile(src, "r62_head", "exec"), g)
np, first, tr = g["np"], g["first"], g["tr"]
RT = {}
for p in ("tek", "poteto", "pc"):
    c = sqlite3.connect(f"file:{P.home()}/.hermes/profiles/{p}/state.db?mode=ro", uri=True)
    for tcid, ts in c.execute("select tool_call_id, timestamp from messages where role='tool' and tool_call_id is not null and active=1"):
        RT[(p, tcid)] = ts
f = first(tr)
rr = [r for r, k in zip(tr, f) if k]
tot, miss, hrs = {}, {}, {}
for r in rr:
    c = r["cls"]
    tot[c] = tot.get(c, 0) + 1
    k = (r["profile"], r["tcid"])
    if k not in RT:
        miss[c] = miss.get(c, 0) + 1
    else:
        hrs[c] = hrs.get(c, 0) + max(0.0, (RT[k] - r["ts"]) / 3600)
for c in sorted(tot):
    print(c, "n", tot[c], "missing_ts", miss.get(c, 0), "own_h", round(hrs.get(c, 0), 2))
big = hrs.get("approval_timeout", 0) + hrs.get("tool_timeout", 0)
guards = sum(v for c, v in tot.items() if c not in ("approval_timeout", "tool_timeout"))
print("big h", round(big, 2), "guard n", guards, "guard floor h", round(guards * 0.02, 2), "total", round(big + guards * 0.02, 2))
