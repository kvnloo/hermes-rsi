import calendar
import json
import random
import sqlite3
import statistics as st
import time

H = "/Users/kvn/.hermes/profiles/"
now = time.time()
R7 = calendar.timegm((2026, 11, 29, 8, 55, 0, 0, 0, 0))
d = sqlite3.connect("file:" + H + "poteto/plugin-data/rsi/data.db?immutable=1", uri=True)
rows = d.execute(
    "select session_id,arm,fired,evidence_present,platform,ts from decisions order by ts"
).fetchall()
first, arms = {}, {}
for r in rows:
    first.setdefault(r[0], r)
    arms.setdefault(r[0], set()).add(r[1])
dbs = [sqlite3.connect("file:" + H + p + "/state.db?mode=ro", uri=True) for p in ("tek", "poteto", "pc")]
units, young, unjoined = [], 0, 0
for sid, (_, arm, fired, ev, plat, ts) in first.items():
    ts = float(ts)
    if ts > now - 6 * 3600:
        young += 1
        continue
    c = next((c for c in dbs if c.execute("select 1 from sessions where id=?", (sid,)).fetchone()), None)
    if c is None:
        unjoined += 1
        continue
    q = "select count(*) from messages where session_id=? and role='assistant' and timestamp"
    units.append(dict(arm=arm, fired=fired, ev=ev, plat=plat, ts=ts,
                      post=c.execute(q + ">?", (sid, ts)).fetchone()[0],
                      pre=c.execute(q + "<=?", (sid, ts)).fetchone()[0]))


def compare(us, key):
    t = [u[key] for u in us if u["arm"] == "treat"]
    c = [u[key] for u in us if u["arm"] == "control"]
    if len(t) < 2 or len(c) < 2:
        return dict(nT=len(t), nC=len(c))
    rng = random.Random(90)
    b = sorted(st.mean(rng.choices(t, k=len(t))) - st.mean(rng.choices(c, k=len(c))) for _ in range(5000))
    return dict(nT=len(t), nC=len(c), meanT=st.mean(t), meanC=st.mean(c), diff=st.mean(t) - st.mean(c),
                lo=b[125], hi=b[4875], medT=st.median(t), medC=st.median(c))


T = [u for u in units if u["arm"] == "treat"]
C = [u for u in units if u["arm"] == "control"]
share = sum(u["fired"] == 1 for u in T) / len(T)
main = compare(units, "post")
expected = 6.75 * share
half = (main["hi"] - main["lo"]) / 2
if half > expected:
    verdict = "INCONCLUSIVE (power gate)"
elif main["lo"] > 0:
    verdict = "KEEP"
elif main["hi"] < expected:
    verdict = "DROP"
else:
    verdict = "INCONCLUSIVE"
out = dict(run_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now)), rows=len(rows), sessions=len(first),
           young=young, unjoined=unjoined, mixed_arm=sum(len(a) > 1 for a in arms.values()),
           treat_fired_share=share, control_ev0_share=sum(u["ev"] == 0 for u in C) / len(C),
           expected=expected, ci_half=half, verdict=verdict, post=main, pre=compare(units, "pre"),
           post_after_r7=compare([u for u in units if u["ts"] > R7], "post"),
           post_kanban=compare([u for u in units if u["plat"] == "kanban"], "post"))
print(json.dumps(out, indent=1))
