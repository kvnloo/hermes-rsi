"""r23: re-edit outcome, missing vs present evidence, tek edit turns (prereg results/r23_prereg.md).
usage: python -I r23_reedit.py <r23_units.json> <out_prefix>"""
import json, sys, collections, random

D = json.load(open(sys.argv[1]))
U = [u for u in D["units"] if not u["cens"]]
cnt = collections.Counter(p for u in D["units"] for p in u["paths"])
hot = {p for p, n in cnt.items() if n >= 5}
V = []
for u in U:
    ps = [p for p in u["paths"] if p not in hot]
    if not ps:
        continue
    lp = {p for p in u["later_paths"]}
    V.append(dict(sid=u["sid"], ev=u["ev"], opp=u["n_later_turns"] > 0, y=bool(set(ps) & lp)))
out = ["# r23 results (prereg results/r23_prereg.md)", "",
       f"units total {len(D['units'])}, uncensored {len(U)}, after hot-path filter (paths in >=5 units: {len(hot)}) {len(V)}", ""]
res = {}
for name, flag in (("missing", False), ("present", True)):
    g = [v for v in V if v["ev"] == flag]
    o = [v for v in g if v["opp"]]
    y = sum(v["y"] for v in o)
    res[name] = dict(n=len(g), opp=len(o), y=y, opp_share=len(o) / len(g) if g else None, rate=y / len(o) if o else None)
    out.append(f"- {name}: n {len(g)}, opportunity {len(o)} ({res[name]['opp_share']:.3f}), Y {y} ({res[name]['rate']:.3f})")


def diff(vs):
    a = [v for v in vs if v["opp"] and not v["ev"]]
    b = [v for v in vs if v["opp"] and v["ev"]]
    if not a or not b:
        return None
    return sum(v["y"] for v in a) / len(a) - sum(v["y"] for v in b) / len(b)


by = collections.defaultdict(list)
for v in V:
    by[v["sid"]].append(v)
sids = sorted(by)
rng = random.Random(0)
bs = []
for _ in range(2000):
    s = [x for sid in (rng.choice(sids) for _ in sids) for x in by[sid]]
    d = diff(s)
    if d is not None:
        bs.append(d)
bs.sort()
d0 = diff(V)
lo, hi = bs[int(0.025 * len(bs))], bs[int(0.975 * len(bs)) - 1]
out.append(f"- diff missing - present = {d0:+.3f} (session bootstrap CI {lo:+.3f}..{hi:+.3f}, {len(sids)} sessions)")
b1 = all(res[k]["opp_share"] >= 0.70 for k in res)
b2 = 0.10 <= res["present"]["rate"] <= 0.85
b3 = res["missing"]["opp"] >= 60
b4 = d0 >= 0.10 and lo > 0
out.append(f"- bars: opportunity>=0.70 {b1}; present rate in [0.10,0.85] {b2}; n missing opp>=60 {b3}; diff>=0.10 & CI>0 {b4}")
verdict = "VOID" if not (b1 and b3) else ("PASS" if (b2 and b4) else "NULL/FAIL")
out.append(f"- verdict by prereg: {verdict}")
open(sys.argv[2] + ".md", "w").write("\n".join(out) + "\n")
json.dump(dict(res=res, diff=d0, ci=[lo, hi], verdict=verdict), open(sys.argv[2] + ".json", "w"), indent=1)
print("\n".join(out))
