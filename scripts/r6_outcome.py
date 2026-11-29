"""Round 6 outcome. FROZEN before running (see results/r6_prereg.md, committed first).
Unit: clean-end, >24h old, tek+pc interactive turn, no steer row, with a later real (non-injected) human message in the session.
Outcome: surrogate(next_real) >= 0.5. Exposure: evidence missing, primary kind=lookup (plugin predicts lookup for ~all turns), secondary run.
Estimator: Mantel-Haenszel-style weighted RD stratified by tool bucket x source; 0-tool turns are all exposed so drop out of strata. Session bootstrap 2000.
usage: python -I r6_outcome.py <turns.jsonl> <out.json>"""
import json, random, sys
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
from r6_common import *

U = load_units(sys.argv[1])
U = [t for t in U if t["clean"] and t["end"] < t["tmax"] - 86400 and t["prof"] in ("tek", "pc") and not t["steer"] and t["next_real"]]
if len(sys.argv) > 3 and sys.argv[3] == "dropinj":  # post hoc sensitivity: drop units whose own ask is an injected message
    U = [t for t in U if not injected(t["ask"])]
pred = fit_surrogate()
for t, v in zip(U, pred([t["next_real"] for t in U])): t["red"] = int(v >= THRESH)
bk = lambda n: "0" if n == 0 else "1-4" if n < 5 else "5-14" if n < 15 else "15-39" if n < 40 else "40+"
for t in U: t["bucket"] = bk(len(t["tools"]))


def strat(us, kd):
    num = den = 0
    for key in {(u["bucket"], u["src"]) for u in us}:
        s = [u for u in us if (u["bucket"], u["src"]) == key]
        a = [u["red"] for u in s if not ev(u["tools"], kd)]
        b = [u["red"] for u in s if ev(u["tools"], kd)]
        if a and b:
            w = len(a) * len(b) / (len(a) + len(b)); num += w * (sum(a) / len(a) - sum(b) / len(b)); den += w
    return num / den if den else None


def crude(us, kd):
    a = [u["red"] for u in us if not ev(u["tools"], kd)]; b = [u["red"] for u in us if ev(u["tools"], kd)]
    return (sum(a) / len(a) - sum(b) / len(b)) if a and b else None


def boot(us, kd, f):
    by = {}
    for u in us: by.setdefault(u["sid"], []).append(u)
    sids = sorted(by); bs = []
    random.seed(0)
    for _ in range(2000):
        s2 = [u for s in (random.choice(sids) for _ in sids) for u in by[s]]
        v = f(s2, kd)
        if v is not None: bs.append(v)
    bs.sort()
    return [round(bs[int(.025 * len(bs))], 3), round(bs[int(.975 * len(bs))], 3)]


def report(name, us):
    r = dict(n=len(us), events=sum(u["red"] for u in us), sessions=len({u["sid"] for u in us}))
    for kd in ("lookup", "run"):
        m = [u for u in us if not ev(u["tools"], kd)]; p = [u for u in us if ev(u["tools"], kd)]
        sr = strat(us, kd)
        r[kd] = dict(n_missing=len(m), n_present=len(p), rate_missing=round(sum(u["red"] for u in m) / max(1, len(m)), 3),
                     rate_present=round(sum(u["red"] for u in p) / max(1, len(p)), 3),
                     crude_rd=round(crude(us, kd), 3), crude_ci=boot(us, kd, crude),
                     strat_rd=round(sr, 3), strat_ci=boot(us, kd, strat), strat_rd_attn_corrected=round(sr / 0.6, 3))
    out[name] = r


out = {"distinct_next_msgs_among_events": len({(u["sid"], u["next_real"]) for u in U if u["red"]}), "events": sum(u["red"] for u in U)}
report("primary_all", U)
report("tek_only", [u for u in U if u["prof"] == "tek"])
report("no_mutation_turns", [u for u in U if not any(x in MUT for x in u["tools"])])
report("excl_r5_like_mutation_turns", [u for u in U if not (u["prof"] == "tek" and any(x in MUT for x in u["tools"]))])
report("nonzero_tools_only", [u for u in U if u["tools"]])
p = out["primary_all"]["lookup"]
lo, hi = p["strat_ci"]
out["verdict_rule"] = "KEEP if lo>0; DROP if hi<0.05; else INCONCLUSIVE (primary_all lookup strat_rd)"
out["verdict"] = "KEEP" if lo > 0 else "DROP" if hi < 0.05 else "INCONCLUSIVE"
json.dump(out, open(sys.argv[2], "w"), indent=1)
print(json.dumps(out, indent=1))
