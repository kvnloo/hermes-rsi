"""r16: do (cron job, failure class) cells mined on train predict which test cron RUNS hit that class?
Prereg (written before test numbers were read; see notes/r16.md):
 unit = one cron session (run). job = skill named in the first user message ('invoked the "X" skill'), else 'noskill'.
 class = toolfail.classify (same as r1-r15). Run hit = run has >=1 call of that class (first occurrence only).
 cell fires if train: runs>=20, events>=10, run-rate>=0.30. Baseline = cron-wide train run-rate per class (fires every
 run of that class, same N as the cells fire is NOT matched: report precision lift vs base rate in test).
 Gate: >=30 test hit-runs in fired cells. Bar: test precision of fired cells >= 2x cron-wide test run-rate for the
 same classes, CI clustered by job (bootstrap over jobs) lower bound > 1x. Also report cost of a block.
"""
import collections, json, re, sqlite3, sys, random
sys.dont_write_bytecode = True
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sidecar"))
from rsi_sidecar import toolfail as T

work = Path(sys.argv[1])
sp = json.loads((work / "toolfail_split.json").read_text())
H = Path.home() / ".hermes/profiles"
rows, job = [], {}
for p in ("tek", "poteto", "pc"):
    db = str(H / p / "state.db")
    c = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    cron = {r[0] for r in c.execute("select id from sessions where source='cron'")}
    for sid in cron:
        u = c.execute("select content from messages where session_id=? and role='user' order by timestamp limit 1", (sid,)).fetchone()
        t = (u[0] if u else "") or ""
        m = re.search(r'invoked the "([^"]+)" skill', t)
        job[(p, sid)] = m.group(1) if m else "noskill"
    rows += [dict(r, profile=p) for r in T.extract(db, p) if r["source"] == "cron" and r["ts"] <= sp["until"]]

by = collections.defaultdict(list)
for r in rows:
    by[(r["profile"], r["sid"])].append(r)
runs = []
for k, rs in by.items():
    rs.sort(key=lambda r: r["ts"])
    st = rs[0]["started"]
    ev = collections.Counter(r["cls"] for r in rs if r["cls"])
    # success-after-block cost: calls until next non-failing call, and whether the run ever succeeded afterwards
    cost = []
    for i, r in enumerate(rs):
        if r["cls"]:
            nxt = next((j for j in range(i + 1, len(rs)) if not rs[j]["cls"]), None)
            cost.append((nxt - i if nxt else None, (rs[nxt]["ts"] - r["ts"]) if nxt else None))
    runs.append(dict(k=k, job=job.get(k, "noskill"), side="test" if st >= sp["cutoff"] else "train", st=st, ev=ev, n=len(rs), cost=cost))

classes = sorted({c for r in runs for c in r["ev"]})
# class x day table (events, runs)
day = collections.defaultdict(collections.Counter)
for r in rows:
    if r["cls"]:
        day[r["cls"]][__import__("datetime").datetime.utcfromtimestamp(r["ts"]).strftime("%m-%d")] += 1
print("== cron class x day (events, toolfail classes)")
days = sorted({d for c in day.values() for d in c})
print("class", *days)
for c in sorted(day, key=lambda c: -sum(day[c].values())):
    print(c, *[day[c][d] for d in days])
print("cutoff", __import__("datetime").datetime.utcfromtimestamp(sp["cutoff"]), "runs train/test", sum(r["side"] == "train" for r in runs), sum(r["side"] == "test" for r in runs))

tr = [r for r in runs if r["side"] == "train"]
te = [r for r in runs if r["side"] == "test"]
cells = {}
for j in {r["job"] for r in tr}:
    for cl in classes:
        jr = [r for r in tr if r["job"] == j]
        ev = sum(r["ev"][cl] for r in jr)
        hit = sum(r["ev"][cl] > 0 for r in jr)
        if len(jr) >= 20 and ev >= 10 and hit / len(jr) >= 0.30:
            cells[(j, cl)] = dict(runs=len(jr), ev=ev, rate=round(hit / len(jr), 3))
print("== fired cells (train)")
for k, v in sorted(cells.items(), key=lambda kv: -kv[1]["ev"]):
    jt = [r for r in te if r["job"] == k[0]]
    print(k, v, "test runs", len(jt), "test hit-runs", sum(r["ev"][k[1]] > 0 for r in jt))

fired = collections.Counter(); hits = collections.Counter(); basen = collections.Counter(); basehit = collections.Counter()
per_job = collections.defaultdict(lambda: [0, 0, 0, 0])  # fires, hits, base fires(runs of those classes), base hits
cls_in = {cl for _, cl in cells}
for r in te:
    for cl in cls_in:
        base_hit = r["ev"][cl] > 0
        per_job[r["job"]][2] += 1; per_job[r["job"]][3] += base_hit
        if (r["job"], cl) in cells:
            per_job[r["job"]][0] += 1; per_job[r["job"]][1] += base_hit

def agg(pj):
    f = sum(v[0] for v in pj.values()); h = sum(v[1] for v in pj.values())
    b = sum(v[2] for v in pj.values()); bh = sum(v[3] for v in pj.values())
    return f, h, b, bh, (h / f if f else float("nan")), (bh / b if b else float("nan"))
f, h, b, bh, prec, base = agg(per_job)
cov_tot = sum(1 for r in te for cl in cls_in if r["ev"][cl] > 0)
print(f"TEST fired {f} hits {h} prec {prec:.3f} | cron-wide run-rate same classes {base:.3f} ({bh}/{b}) lift {prec/base if base else float('nan'):.2f} | coverage of hit-runs {h}/{cov_tot}")
random.seed(0)
jobs = list(per_job)
lifts = []
for _ in range(2000):
    samp = {i: per_job[random.choice(jobs)] for i in range(len(jobs))}
    ff, hh, bb, bbh, pp, bs = agg(samp)
    if ff and bs:
        lifts.append(pp / bs)
lifts.sort()
if lifts:
    print("lift CI (job bootstrap)", round(lifts[int(.025 * len(lifts))], 2), round(lifts[int(.975 * len(lifts))], 2))
print("== per job test:", {j: v for j, v in per_job.items() if v[0]})
# cost of a block
print("== cost of a first-in-run block, test+train, by class: n, median calls to next success, share never recovered, median s")
import statistics as S
cc = collections.defaultdict(list)
for r in runs:
    seen = set()
    for (calls_, secs_), in [(x,) for x in r["cost"]]:
        pass
    # recompute with class
for k, rs in by.items():
    rs.sort(key=lambda r: r["ts"]); seen = set()
    for i, r in enumerate(rs):
        if r["cls"] and r["cls"] not in seen:
            seen.add(r["cls"])
            nxt = next((j for j in range(i + 1, len(rs)) if not rs[j]["cls"]), None)
            cc[r["cls"]].append((nxt - i if nxt else None, rs[nxt]["ts"] - r["ts"] if nxt else None))
for cl, v in sorted(cc.items(), key=lambda kv: -len(kv[1])):
    ok = [x for x in v if x[0]]
    print(cl, len(v), S.median(x[0] for x in ok) if ok else None, round(1 - len(ok) / len(v), 3), round(S.median(x[1] for x in ok), 1) if ok else None)
json.dump({"cells": {f"{a}|{b_}": v for (a, b_), v in cells.items()}, "test": dict(fired=f, hits=h, base=base)}, open(work.parent.parent / "tracks/failures/results/r16_cells.json", "w"), indent=1)
