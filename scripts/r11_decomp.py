"""r11 post hoc (labelled): decompose repeat into attempt rate x block rate; block reason; summed wait; cluster bootstrap by day-hour parent proxy.
Usage: python -I r11_decomp.py rows.json"""
import json, sys, datetime, collections, re, random
CUT = datetime.datetime(2026, 11, 28, tzinfo=datetime.UTC).timestamp()
R = json.load(open(sys.argv[1]))
by = collections.defaultdict(list)
for r in R:
    by[(r["p"], r["sid"])].append(r)
S = []
for k, rs in by.items():
    rs.sort(key=lambda r: (r["mid"], r["ts"]))
    blk = [r for r in rs if r["py"] and r["o"] in ("deny", "timeout")]
    if not blk or blk[0]["ts"] < CUT:
        continue
    f = blk[0]
    later = [r for r in rs if r["mid"] > f["mid"] and r["py"]]
    S.append((k, f, later))
reason = lambda t: (re.search(r"flagged as dangerous \(([^)]*)\)", t) or [0, "timeout" if "timed out" in t else "?"])[1]
for arm in ("deny", "timeout"):
    x = [s for s in S if s[1]["o"] == arm]
    att = [len(s[2]) for s in x]
    blocked = [sum(1 for r in s[2] if r["o"] in ("deny", "timeout")) for s in x]
    print(arm, "n", len(x), "sessions w/ later pycmd attempt", sum(1 for a in att if a), "attempts/session", round(sum(att) / len(x), 2),
          "block rate per later attempt", round(sum(blocked) / max(1, sum(att)), 3), "later blocked total", sum(blocked))
    print("  first-block reason", collections.Counter(reason(s[1]["txt"]) for s in x).most_common(4))
    print("  repeat reason", collections.Counter(reason(r["txt"]) for s in x for r in s[2] if r["o"] in ("deny", "timeout")).most_common(4))
    print("  summed first-block wait s", round(sum(s[1]["wait"] for s in x)), "median", sorted(s[1]["wait"] for s in x)[len(x) // 2])
    gaps = [r["ts"] - s[1]["ts"] for s in x for r in s[2] if r["o"] in ("deny", "timeout")]
    print("  repeat gaps s (first per session)", sorted(round(min(r["ts"] - s[1]["ts"] for r in s[2] if r["o"] in ("deny", "timeout"))) for s in x if any(r["o"] in ("deny", "timeout") for r in s[2])))
# whole-window block rate by source for context
for src in ("kanban", "subagent"):
    for lo, hi, nm in ((0, CUT, "train"), (CUT, 9e12, "test")):
        x = [r for r in R if r["py"] and r["src"] == src and lo <= r["ts"] < hi]
        print(src, nm, "pycmd calls", len(x), "blocked", round(sum(1 for r in x if r["o"] != "other") / max(1, len(x)), 3))
# cluster bootstrap by (profile, 2-hour bucket) as parent-run proxy
cl = collections.defaultdict(list)
for s in S:
    cl[(s[0][0], int(s[1]["ts"] // 7200), s[1]["o"])].append(s)
ids = sorted(set((k[0], k[1]) for k in cl))
rnd = random.Random(1)
d = []
for _ in range(3000):
    pick = [rnd.choice(ids) for _ in ids]
    a = [s for i in pick for s in cl.get((i[0], i[1], "deny"), [])]
    b = [s for i in pick for s in cl.get((i[0], i[1], "timeout"), [])]
    if a and b:
        d.append(sum(any(r["o"] in ("deny", "timeout") for r in s[2]) for s in a) / len(a) - sum(any(r["o"] in ("deny", "timeout") for r in s[2]) for s in b) / len(b))
d.sort()
print("cluster(profile,2h) clusters", len(ids), "diff CI", round(d[int(.025 * len(d))], 3), round(d[int(.975 * len(d))], 3))
