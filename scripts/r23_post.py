"""r23 POST HOC (after the prereg verdict VOID): file-type confound and exposure length. usage: python -I r23_post.py <r23_units.json> <out.md>"""
import json, sys, collections, random

D = json.load(open(sys.argv[1]))
DOC = (".md", ".txt", ".jsonl", ".json", ".yaml", ".yml", ".tsv")
cnt = collections.Counter(p for u in D["units"] for p in u["paths"])
hot = {p for p, n in cnt.items() if n >= 5}
V = []
for u in D["units"]:
    if u["cens"]:
        continue
    ps = [p for p in u["paths"] if p not in hot]
    if not ps or u["n_later_turns"] == 0:
        continue
    V.append(dict(sid=u["sid"], ev=u["ev"], y=bool(set(ps) & set(u["later_paths"])), nl=u["n_later_turns"],
                  alldoc=all(p.lower().endswith(DOC) for p in ps)))


def rate(vs):
    return (sum(v["y"] for v in vs), len(vs))


def boot(vs):
    by = collections.defaultdict(list)
    for v in vs:
        by[v["sid"]].append(v)
    s = sorted(by)
    r = random.Random(0)
    ds = []
    for _ in range(2000):
        x = [e for k in (r.choice(s) for _ in s) for e in by[k]]
        a = [v for v in x if not v["ev"]]
        b = [v for v in x if v["ev"]]
        if a and b:
            ds.append(sum(v["y"] for v in a) / len(a) - sum(v["y"] for v in b) / len(b))
    ds.sort()
    return ds[int(0.025 * len(ds))], ds[int(0.975 * len(ds)) - 1]


out = ["# r23 post hoc (after VOID verdict; not preregistered; opportunity units only)", "", f"tmax {D['tmax']:.0f}", ""]
for arm, f in (("missing", False), ("present", True)):
    g = [v for v in V if v["ev"] == f]
    out.append(f"- {arm}: n {len(g)}, all-doc share {sum(v['alldoc'] for v in g)/len(g):.3f}, mean later turns {sum(v['nl'] for v in g)/len(g):.2f}, Y {rate(g)}")
for lab, sub in (("units with >=1 non-doc path", [v for v in V if not v["alldoc"]]), ("all-doc units", [v for v in V if v["alldoc"]]),
                 ("later turns ==1", [v for v in V if v["nl"] == 1]), ("later turns >=2", [v for v in V if v["nl"] >= 2])):
    a = [v for v in sub if not v["ev"]]
    b = [v for v in sub if v["ev"]]
    if a and b:
        d = sum(v["y"] for v in a) / len(a) - sum(v["y"] for v in b) / len(b)
        lo, hi = boot(sub)
        out.append(f"- {lab}: missing {rate(a)} vs present {rate(b)}, diff {d:+.3f} (CI {lo:+.3f}..{hi:+.3f})")
open(sys.argv[2], "w").write("\n".join(out) + "\n")
print("\n".join(out))
