"""r86: repeat-block share after first block, live_guard vs other instant guards (see r86_prereg.md)."""
import collections
import gzip
import json
from pathlib import Path

import numpy as np

W = Path("/Volumes/sandbox/tek/rsi-lab/work/failures")
OUT = Path("/Volumes/sandbox/tek/rsi-lab/tracks/failures/results/r86_out.json")
CTRL = ("kevin_header", "sysgraph_guard", "leave_no_trace")
sp = json.loads((W / "toolfail_split.json").read_text())
rows = [json.loads(l) for l in gzip.open(W / "toolfail_rows.jsonl.gz", "rt")]
te = [r for r in rows if r["ts"] <= sp["until"] and r["started"] >= sp["cutoff"]]
sess = collections.defaultdict(list)
for r in te:
    sess[(r["profile"], r["sid"])].append(r)

units = []
for key, v in sess.items():
    v.sort(key=lambda r: r["ts"])
    for c in ("live_guard",) + CTRL:
        first = next((r for r in v if r["cls"] == c), None)
        if first is None:
            continue
        later = [r for r in v if r["ts"] > first["ts"]]
        ok = next((i for i, r in enumerate(later) if r["cls"] is None), None)
        units.append({"key": key, "profile": key[0], "cls": c, "live": c == "live_guard",
                      "rep": any(r["cls"] == c for r in later[:20]), "later": len(later),
                      "rows_to_ok": None if ok is None else ok + 1,
                      "secs_to_ok": None if ok is None else later[ok]["ts"] - first["ts"]})


def strat(us):
    per, num, den = {}, 0.0, 0
    for p in sorted({u["profile"] for u in us}):
        a = [u["rep"] for u in us if u["profile"] == p and u["live"]]
        b = [u["rep"] for u in us if u["profile"] == p and not u["live"]]
        inc = len(a) >= 10 and len(b) >= 10
        per[p] = {"live_n": len(a), "live_k": sum(a), "ctrl_n": len(b), "ctrl_k": sum(b), "included": inc,
                  "diff": float(np.mean(a) - np.mean(b)) if a and b else None}
        if inc:
            num += per[p]["diff"] * len(a)
            den += len(a)
    return (num / den if den else None), per


def analyse(us):
    d, per = strat(us)
    by = collections.defaultdict(list)
    for u in us:
        by[u["key"]].append(u)
    keys = sorted(by)
    rng = np.random.default_rng(86)
    boot = []
    for _ in range(2000):
        s = [u for j in rng.integers(0, len(keys), len(keys)) for u in by[keys[j]]]
        b = strat(s)[0]
        if b is not None:
            boot.append(b)
    ci = [float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))] if boot else None
    return {"diff": d, "ci": ci, "boot_used": len(boot), "per_profile": per}


res = {"test_rows": len(te), "primary": analyse(units), "restricted_ge20_later": analyse([u for u in units if u["later"] >= 20])}
med = lambda x: float(np.median(x)) if x else None
res["by_class"] = {}
for c in ("live_guard",) + CTRL:
    u = [x for x in units if x["cls"] == c]
    res["by_class"][c] = {"units": len(u), "repeat": sum(x["rep"] for x in u),
                          "share": sum(x["rep"] for x in u) / len(u) if u else None,
                          "mean_later_rows": float(np.mean([x["later"] for x in u])) if u else None,
                          "median_rows_to_ok": med([x["rows_to_ok"] for x in u if x["rows_to_ok"] is not None]),
                          "median_secs_to_ok": med([x["secs_to_ok"] for x in u if x["secs_to_ok"] is not None]),
                          "never_ok": sum(x["rows_to_ok"] is None for x in u)}
p = res["primary"]
inc = [v for v in p["per_profile"].values() if v["included"]]
if p["diff"] is None:
    res["verdict"] = "INCONCLUSIVE"
elif p["diff"] >= 0.10 and p["ci"][0] > 0 and all(v["diff"] > 0 for v in inc):
    res["verdict"] = "KEEP"
elif p["ci"][1] < 0.10:
    res["verdict"] = "DROP"
else:
    res["verdict"] = "INCONCLUSIVE"
OUT.write_text(json.dumps(res, indent=1))
print(json.dumps(res, indent=1))
