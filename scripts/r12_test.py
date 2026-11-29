"""r12: recovery shapes after first blocked pycmd vs after first passing pycmd. Rules fixed before test was run (see notes/r12_prereg.md).
Ordered rules over first 3 tool calls after the call. Usage: python -I r12_test.py r12_rows.json out.json"""
import json, sys, re, datetime, random, collections
T = datetime.datetime(2026, 11, 28, tzinfo=datetime.UTC).timestamp()
PYC = re.compile(r"python3?\b[^|;&]*\s-I?B?c\b|python3?\s+-[A-Za-z]*c\s")
SCRIPT = re.compile(r"\.(py|sh|js|cjs|mjs|zsh)\b")
SPECIFIC = ["retry_c", "write_script", "execute_code"]

def shape(o):
    c = o["nxt"][:3]
    if not c:
        return "abandon"
    for x in c:
        if x["name"] == "terminal" and PYC.search(x["args"]):
            return "retry_c"
    for x in c:
        if x["name"] == "write_file" and SCRIPT.search(x["args"][:200]):
            return "write_script"
    for x in c:
        if x["name"] == "execute_code":
            return "execute_code"
    return "other"

d = json.load(open(sys.argv[1]))
res = {}
for kind in ("blocked", "pass"):
    for split, f in (("train", lambda o: o["ts"] < T), ("test", lambda o: o["ts"] >= T)):
        rows = [o for o in d if o["kind"] == kind and f(o)]
        res[(kind, split)] = [shape(o) for o in rows]
out = {}
for k, v in res.items():
    cnt = collections.Counter(v)
    out["%s_%s" % k] = dict(n=len(v), **{s: cnt.get(s, 0) for s in SPECIFIC + ["other", "abandon"]})
    print(k, len(v), dict(cnt))
trb = collections.Counter(res[("blocked", "train")])
top3 = sorted(SPECIFIC, key=lambda s: -trb[s])[:3]
out["top3"] = top3
tb, tp = res[("blocked", "test")], res[("pass", "test")]
hb = [1 if s in top3 else 0 for s in tb]
hp = [1 if s in top3 else 0 for s in tp]
random.seed(0)
diffs = []
for _ in range(4000):
    a = [random.choice(hb) for _ in hb]
    b = [random.choice(hp) for _ in hp]
    diffs.append(sum(a) / len(a) - sum(b) / len(b))
diffs.sort()
sb, sp = sum(hb) / len(hb), sum(hp) / len(hp)
out["blocked_share"] = sb
out["control_share"] = sp
out["diff"] = sb - sp
out["ci"] = [diffs[100], diffs[3899]]
oa = sum(1 for s in tb if s in ("other", "abandon")) / len(tb)
out["other_abandon_blocked_test"] = oa
print("top3", top3, "blocked", round(sb, 3), "control", round(sp, 3), "diff", round(sb - sp, 3), "CI", [round(x, 3) for x in out["ci"]], "other+abandon", round(oa, 3))
json.dump(out, open(sys.argv[2], "w"), indent=1)
