"""r81 post hoc: redraw hand-check (seed 81) excluding rows matching any r80 sample entry by cmd[:100] + ctx text."""
import sys, json, random
sys.argv = ["x", "score"]
exec(open("/Volumes/sandbox/tek/rsi-lab/wt/velocity/scripts/r81_parse2.py").read())
r80 = json.load(open("/Volumes/sandbox/tek/rsi-lab/wt/velocity/results/r80_out.json"))["handcheck"]
def in80(r):
    return any(r["cmd"][:100] == h["cmd"] and h["ctx"].strip()[:80] in r["o"] for h in r80)
pool = [r for r in rows if r["l1"] == "UNPARSED" and r["l2"] != "UNPARSED" and not in80(r)]
random.seed(81)
s = random.sample(pool, min(30, len(pool)))
print("pool", len(pool))
for i, r in enumerate(s):
    print(i, r["l2"], "|", r["cmd"][:80].replace("\n", " "), "|", r["o"][-230:].replace("\n", "⏎"))
