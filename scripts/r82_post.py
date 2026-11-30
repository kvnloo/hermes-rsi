"""r82 post hoc (NOT prereg): why same-suite bar failed. Reuses loader from r82_run.py (source up to allS)."""
import random
src = open("/Volumes/sandbox/tek/rsi-lab/wt/velocity/scripts/r82_run.py").read().split("allS = sorted(sess)")[0]
exec(src)
pairs = []
for s, L in sess.items():
    labs = [r["l3"] for r in L]
    lab = [i for i, x in enumerate(labs) if x != "UNPARSED"]
    if not lab or labs[lab[0]] != "FAIL" or lab[0] > 0:
        continue
    pj = next((j for j in range(1, len(L)) if labs[j] == "PASS"), None)
    if pj is not None:
        pairs.append((L[0], L[pj]))
runner = lambda h: " ".join(h.split()[:1]) if not h.startswith(("npm", "yarn", "pnpm", "go", "cargo", "make")) else " ".join(h.split()[:2])
same_ts = sum(a["ts"] == b["ts"] for a, b in pairs)
same_run = sum(runner(a["h"]) == runner(b["h"]) for a, b in pairs)
later_same_run = sum(a["ts"] != b["ts"] and runner(a["h"]) == runner(b["h"]) for a, b in pairs)
print(dict(pairs=len(pairs), same_ts=same_ts, same_runner=same_run, later_msg_same_runner=later_same_run))
random.seed(82)
for a, b in random.sample(pairs, 15):
    print("SAMEts" if a["ts"] == b["ts"] else "later", "|", a["h"][:90], "||", b["h"][:90])
