"""r81 post hoc (after score, advisor review): (1) r80 exclusion check vs results/r80_out.json; (2) v1PASS->v2FAIL flips and rc-only FAILs; (3) session-level gain."""
import sys, json
sys.argv = ["x", "score"]
exec(open("/Volumes/sandbox/tek/rsi-lab/wt/velocity/scripts/r81_parse2.py").read())
r80 = json.load(open("/Volumes/sandbox/tek/rsi-lab/wt/velocity/results/r80_out.json"))["handcheck"]
hit = 0
for h in r80:
    if any(r["cmd"][:100] == h["cmd"] and h["ctx"][:60] in r["o"] for r in B):
        hit += 0
inhc = 0
for h in r80:
    for x in hc:
        pass
# which of my 30 hc rows match an r80 entry
for x in hc:
    for h in r80:
        if x["cmd"][:100] == h["cmd"] and h["ctx"].strip()[:80] in x["o"]:
            inhc += 1
            break
print("r80 entries", len(r80), "of my hc matching r80 sample:", inhc)
rows_in_r80 = sum(1 for r in rows if any(r["cmd"][:100] == h["cmd"] and h["ctx"].strip()[:80] in r["o"] for h in r80))
print("score-half rows matching any r80 sample entry:", rows_in_r80, "; of those in my excl:", sum(1 for r in rows if (r["cmd"], r["o"][-200:]) in excl))
flip = [r for r in rows if r["l1"] == "PASS" and r["l2"] == "FAIL"]
rconly = [r for r in rows if r["l1"] != "FAIL" and r["l2"] == "FAIL" and any(int(m.group(1)) > 0 for m in RC.finditer(r["o"])) and not any(k == "fail" and int(x) > 0 for k, x in [(m.group(1), m.group(2)) for m in NODE.finditer(r["o"])])]
print("v1PASS->v2FAIL", len(flip), "rc-only FAIL (v1 not FAIL)", len(rconly))
for r in rconly:
    print("--", r["l1"], r["cmd"][:110].replace("\n", " "), "||", r["o"][-220:].replace("\n", "⏎"))
for tag in ("l1", "l2"):
    s = collections.defaultdict(set)
    for r in rows:
        if r[tag] != "UNPARSED":
            s["lab"].add(r["sid"])
        if r[tag] == "PASS":
            s["pass"].add(r["sid"])
    print(tag, "sessions>=1 label", len(s["lab"]), "sessions>=1 PASS", len(s["pass"]))
