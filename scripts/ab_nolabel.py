"""Label-free A/B outcomes on the live decisions log (read-only, no paid calls).
usage: python -I ab_nolabel.py <work_dir> <state_db>   (run with cwd=sidecar so rsi_sidecar imports)
Unit = evidence-missing decision (first per session per 60 s). Outcomes: human replied next (yes/no),
seconds to next human message, its length, a later evidence-present decision in the same session,
and the number of human messages in the following 30 min. Bootstrap CIs on differences.
"""
import json, math, random, sqlite3, statistics, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sidecar"))
from rsi_sidecar.sources import HumanFilter

work, state = Path(sys.argv[1]), sys.argv[2]
dec = sqlite3.connect(work / "data.db")
st = sqlite3.connect(f"file:{state}?mode=ro", uri=True)
human = HumanFilter(t for (t,) in st.execute("select substr(content,1,200) from messages where role='user'"))
rows = dec.execute("select session_id, ts, arm, evidence_present from decisions order by session_id, ts").fetchall()
units, last = [], {}
for sid, ts, arm, ev in rows:
    if ev != 0 or ts - last.get(sid, -1e9) < 60:
        continue
    last[sid] = ts
    later_ok = any(s == sid and t > ts + 60 and e == 1 for s, t, a, e in rows)
    msgs = [(t, h) for t, c in st.execute("select timestamp, content from messages where session_id=? and role='user' and timestamp>? order by timestamp", (sid, ts))
            if (h := human(c or ""))]
    first = msgs[0] if msgs else None
    units.append(dict(arm=arm, replied=int(first is not None), dt=(first[0] - ts) if first else None,
                      ln=len(first[1]) if first else None, later_ok=int(later_ok),
                      n30=sum(1 for t, _ in msgs if t - ts <= 1800)))
random.seed(0)

def boot(vals_t, vals_c, f, B=4000):
    d = []
    for _ in range(B):
        a = [random.choice(vals_t) for _ in vals_t]; b = [random.choice(vals_c) for _ in vals_c]
        d.append(f(a) - f(b))
    d.sort(); return d[int(.025 * B)], d[int(.975 * B)]

out = {"n": {a: sum(u["arm"] == a for u in units) for a in ("treat", "control")}}
for name, sel, f in [("replied", lambda u: u["replied"], statistics.mean),
                     ("later_evidence_present", lambda u: u["later_ok"], statistics.mean),
                     ("human_msgs_30min", lambda u: u["n30"], statistics.mean),
                     ("median_secs_to_reply", lambda u: u["dt"], statistics.median),
                     ("median_len_reply", lambda u: u["ln"], statistics.median)]:
    t = [sel(u) for u in units if u["arm"] == "treat" and sel(u) is not None]
    c = [sel(u) for u in units if u["arm"] == "control" and sel(u) is not None]
    if t and c:
        out[name] = dict(treat=round(f(t), 3), control=round(f(c), 3), n=(len(t), len(c)),
                         diff=round(f(t) - f(c), 3), ci95=[round(x, 3) for x in boot(t, c, f)])
print(json.dumps(out, indent=1))
