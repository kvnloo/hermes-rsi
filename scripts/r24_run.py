"""r24: blind replication of r5 find_root on calls after r5's last commit. See r24_prereg.md. Usage: python -I r24_run.py out.json"""
import json, re, sys, time, random, sqlite3
from pathlib import Path
sys.path.insert(0, "/Volumes/sandbox/tek/rsi-lab/wt/failures/sidecar")
from rsi_sidecar import toolfail as T
B = 1795940847.0
END = time.time() - 3600
NOSSH = r"(?s)^(?!.*\b(ssh|scp|rsync)\b)"
RULE = re.compile(NOSSH + r".*\bfind\s+(/|~|\$HOME|/Users/\w+|/Users/\w+/(workspace|\.hermes))(\s|/\s|$)")
rows = []
for p in ("tek", "poteto", "pc"):
    db = Path.home() / ".hermes/profiles" / p / "state.db"
    c = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    rts = {tcid: ts for tcid, ts in c.execute("select tool_call_id, timestamp from messages where role='tool' and tool_call_id is not null and active=1")}
    for r in T.extract(str(db), p):
        if B < r["ts"] <= END:
            r["gap"] = max(0.0, (rts.get(r["tcid"]) or r["ts"]) - r["ts"])
            rows.append(r)


def cmd(r):
    try:
        return str(json.loads(r["args"]).get("command") or "")
    except Exception:
        return r["args"]  # truncated JSON: fall back to raw text


fire = [r["tool"] == "terminal" and bool(RULE.search(cmd(r))) for r in rows]
pos = [r["cls"] == "tool_timeout" for r in rows]
nf, npos = sum(fire), sum(pos)
res = {"calls": len(rows), "fires": nf, "positives": npos, "end": END}
print(res)
if nf < 30 or npos < 30:
    res["verdict"] = "VOID gate G failed"
else:
    hits = sum(f and q for f, q in zip(fire, pos))
    by = {}
    for i, r in enumerate(rows):
        by.setdefault((r["profile"], r["sid"]), []).append(i)
    keys = list(by)
    rng = random.Random(0)
    pr = []
    for _ in range(2000):
        ii = [i for k in (keys[rng.randrange(len(keys))] for _ in keys) for i in by[k]]
        f = sum(fire[i] for i in ii)
        pr.append(sum(fire[i] and pos[i] for i in ii) / f if f else float("nan"))
    pr = sorted(x for x in pr if x == x)
    ci = [pr[int(.025 * (len(pr) - 1))], pr[int(.975 * (len(pr) - 1))]]
    prec = hits / nf
    res.update(hits=hits, prec=prec, prec_ci=ci, recall=hits / npos, base=npos / len(rows),
               hours_hit=sum(r["gap"] for r, f, q in zip(rows, fire, pos) if f and q) / 3600,
               hours_pos=sum(r["gap"] for r, q in zip(rows, pos) if q) / 3600, sessions=len(keys))
    res["verdict"] = "KEEP" if prec >= .25 and hits >= 10 else ("DROP" if ci[1] < .25 else "INCONCLUSIVE")
print(json.dumps(res, indent=1))
Path("/Volumes/sandbox/tek/rsi-lab/tracks/failures/results/r24_out.json").write_text(json.dumps(res, indent=1))
