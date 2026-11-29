"""Round 6 step 2 (before any outcome-vs-exposure comparison): funnel, event counts, exposure degeneracy.
usage: python -I r6_count.py <turns.jsonl> <out.json>. Prints no redirect-by-exposure numbers."""
import json, sys, collections
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
from r6_common import *

U = load_units(sys.argv[1])
fun = {"all": len(U)}
U = [t for t in U if t["clean"]]; fun["clean"] = len(U)
U = [t for t in U if t["end"] < t["tmax"] - 86400]; fun["not_last_24h"] = len(U)
fun["by_prof"] = dict(collections.Counter(t["prof"] for t in U))
fun["steer"] = sum(t["steer"] for t in U)
P = [t for t in U if t["prof"] in ("tek", "pc") and not t["steer"]]; fun["tek_pc_nosteer"] = len(P)
fun["tek_nosteer"] = sum(t["prof"] == "tek" for t in P)
W = [t for t in P if t["next_real"]]; fun["with_next_real"] = len(W)
fun["with_next_real_tek"] = sum(t["prof"] == "tek" for t in W)
pred = fit_surrogate()
p = pred([t["next_real"] for t in W])
for t, v in zip(W, p): t["red"] = int(v >= THRESH)
fun["events_all"] = sum(t["red"] for t in W)
fun["events_tek"] = sum(t["red"] for t in W if t["prof"] == "tek")
bk = lambda n: "0" if n == 0 else "1-4" if n < 5 else "5-14" if n < 15 else "15-39" if n < 40 else "40+"
ex = {}
for kd in ("run", "lookup"):
    miss = [not ev(t["tools"], kd) for t in W]
    ex[kd] = dict(miss_share=round(sum(miss) / len(W), 3),
                  miss_by_bucket={b: [sum(m for m, t in zip(miss, W) if bk(len(t["tools"])) == b), sum(1 for t in W if bk(len(t["tools"])) == b)]
                                  for b in ("0", "1-4", "5-14", "15-39", "40+")},
                  miss_by_src={s: [sum(m for m, t in zip(miss, W) if t["src"] == s), sum(1 for t in W if t["src"] == s)] for s in {t["src"] for t in W}},
                  miss_with_edit=sum(m and any(x in MUT for x in t["tools"]) for m, t in zip(miss, W)))
fun["exposure"] = ex
print(json.dumps(fun, indent=1))
json.dump(fun, open(sys.argv[2], "w"), indent=1)
