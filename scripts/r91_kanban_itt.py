"""Prereg notes_tokenomics/r91_prereg.md. `--count` prints the eligible count only; no argument runs the single look."""
import calendar
import json
import random
import sqlite3
import statistics as st
import sys
import time

H = "/Users/kvn/.hermes/profiles/"
CUT = calendar.timegm((2026, 11, 30, 1, 4, 16, 0, 0, 0))
now = time.time()
d = sqlite3.connect("file:" + H + "poteto/plugin-data/rsi/data.db?immutable=1", uri=True)
first = {}
for sid, arm, fired, plat, ts in d.execute("select session_id,arm,fired,platform,ts from decisions order by ts"):
    first.setdefault(sid, (arm, fired, plat, float(ts)))
dbs = [sqlite3.connect("file:" + H + p + "/state.db?mode=ro", uri=True) for p in ("tek", "poteto", "pc")]
units = []
for sid, (arm, fired, plat, ts) in first.items():
    if plat != "kanban" or not CUT < ts <= now - 6 * 3600:
        continue
    c = next((c for c in dbs if c.execute("select 1 from sessions where id=?", (sid,)).fetchone()), None)
    if c is not None:
        units.append((sid, arm, fired, ts, c))
print("eligible", len(units), "bar 107")
if "--count" in sys.argv:
    sys.exit(0)
if len(units) < 107:
    sys.exit("below bar: outcomes not read")
q = "select count(*) from messages where session_id=? and role='assistant' and timestamp>?"
vals = {"treat": [], "control": []}
for sid, arm, fired, ts, c in units:
    vals[arm].append(c.execute(q, (sid, ts)).fetchone()[0])
T, C = vals["treat"], vals["control"]
share = sum(u[2] == 1 for u in units if u[1] == "treat") / len(T)
rng = random.Random(91)
b = sorted(st.mean(rng.choices(T, k=len(T))) - st.mean(rng.choices(C, k=len(C))) for _ in range(5000))
lo, hi, expected = b[125], b[4875], 6.75 * share
if expected == 0 or (hi - lo) / 2 > expected:
    verdict = "INCONCLUSIVE (power gate)"
elif lo > 0:
    verdict = "KEEP"
elif hi < expected:
    verdict = "DROP"
else:
    verdict = "INCONCLUSIVE"
print(json.dumps(dict(nT=len(T), nC=len(C), meanT=st.mean(T), meanC=st.mean(C), diff=st.mean(T) - st.mean(C),
                      lo=lo, hi=hi, fired_share=share, expected=expected, verdict=verdict), indent=1))
