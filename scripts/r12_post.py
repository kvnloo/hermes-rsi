"""r12 post hoc (labelled, not prereg): non-exclusive indicators, test-only, by arm/src, retry_c sensitivity.
Usage: python -I r12_post.py rows_full.json out.json   (rows_full from r12_data.py with arglen 4000)"""
import json, sys, re, datetime, random
T = datetime.datetime(2026, 11, 28, tzinfo=datetime.UTC).timestamp()
PYC = re.compile(r"python3?\b[^|;&]*\s-I?B?c\b|python3?\s+-[A-Za-z]*c\s")
SCRIPT = re.compile(r"\.(py|sh|js|cjs|mjs|zsh)\b")
d = json.load(open(sys.argv[1]))
random.seed(2)

def ind(o, w):
    c = o["nxt"][:w]
    return dict(
        ws=any(x["name"] == "write_file" and SCRIPT.search(x["args"][:200]) for x in c),
        rc=any(x["name"] == "terminal" and PYC.search(x["args"]) for x in c),
        ec=any(x["name"] == "execute_code" for x in c))

def diff(a, b):
    if not a or not b:
        return None
    x = [int(v) for v in a]; y = [int(v) for v in b]
    ds = sorted(sum(random.choices(x, k=len(x))) / len(x) - sum(random.choices(y, k=len(y))) / len(y) for _ in range(3000))
    return [round(sum(x) / len(x), 3), round(sum(y) / len(y), 3), round(sum(x) / len(x) - sum(y) / len(y), 3), round(ds[75], 3), round(ds[2925], 3), len(x), len(y)]

out = {}
for w in (3, 8):
    for split, f in (("train", lambda o: o["ts"] < T), ("test", lambda o: o["ts"] >= T)):
        for name, sel in (("all", lambda o: True), ("deny", lambda o: o["arm"] == "deny"), ("timeout", lambda o: o["arm"] == "timeout"), ("subagent", lambda o: o["src"] == "subagent"), ("kanban", lambda o: o["src"] == "kanban")):
            B = [o for o in d if o["kind"] == "blocked" and f(o) and sel(o) and o["nxt"]]
            if name in ("deny", "timeout"):
                P = [o for o in d if o["kind"] == "pass" and f(o) and o["nxt"]]
            else:
                P = [o for o in d if o["kind"] == "pass" and f(o) and sel(o) and o["nxt"]]
            for k in ("ws", "rc", "ec"):
                out["w%d/%s/%s/%s" % (w, split, name, k)] = diff([ind(o, w)[k] for o in B], [ind(o, w)[k] for o in P])
for k, v in out.items():
    print(k, v)
json.dump(out, open(sys.argv[2], "w"), indent=1)
