"""R7 prereg: P3 (skip nudge on zero-tool turns). Metric = labelled owner-correction rate (labels.json) among evidence-missing
(lookup kind, r6_common.ev) hermes turns, zero-tool vs >=1-tool. Rule has no fitted params; all labelled hermes turns, session bootstrap.
Also test-only (started>=cutoff). Event floor 100 per stratum."""
import json, ast, sys
import numpy as np
sys.path.insert(0, "/Volumes/sandbox/tek/rsi-lab/wt/velocity/scripts")
from r6_common import WORK, ev

lab = json.loads((WORK / "labels.json").read_text())
cut = json.loads((WORK / "harness.json").read_text())["cutoff"]
R = []
for l in open(WORK / "turns.jsonl"):
    r = json.loads(l)
    if r["agent"] != "hermes" or r["key"] not in lab:
        continue
    t = r["tools"]
    if isinstance(t, str):
        t = ast.literal_eval(t)
    R.append(dict(sid=r["sid"], y=lab[r["key"]], n=len(t), miss=not ev(t, "lookup"), test=r["started"] >= cut))
rng = np.random.default_rng(7)
DEFS = (("zero", lambda r: r["miss"] and r["n"] == 0),
        ("tool", lambda r: r["miss"] and r["n"] > 0),
        ("present", lambda r: not r["miss"]))


def stats(rs):
    out = {}
    for name, f in DEFS:
        s = [r for r in rs if f(r)]
        out[name] = (len(s), int(sum(r["y"] for r in s)), float(np.mean([r["y"] for r in s])) if s else float("nan"))
    return out


def boot(rs, B=2000):
    sids = sorted({r["sid"] for r in rs})
    by = {}
    for r in rs:
        by.setdefault(r["sid"], []).append(r)
    d = []
    for _ in range(B):
        b = [x for s in rng.choice(sids, len(sids)) for x in by[s]]
        s = stats(b)
        d.append(s["zero"][2] - s["tool"][2])
    d = np.array(d)
    d = d[~np.isnan(d)]
    return np.percentile(d, [2.5, 97.5]).round(3).tolist()


res = {}
for nm, rs in (("all_labelled_hermes", R), ("test_only", [r for r in R if r["test"]])):
    res[nm] = dict(n=len(rs), sessions=len({r["sid"] for r in rs}), strata=stats(rs), ci_zero_minus_tool=boot(rs))
print(json.dumps(res, indent=1))
json.dump(res, open("/Volumes/sandbox/tek/rsi-lab/tracks/velocity/results/r7_p3.json", "w"), indent=1)
