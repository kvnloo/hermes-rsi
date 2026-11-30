"""r88 post hoc (counts only, no outcomes): is the zero fire count a parser miss? Any sleep literal, any position."""
import collections
import json
import pickle
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r88_run as R  # noqa: E402

tr, te, _ = R.load()
full = {(r["profile"], r["sid"], r["cts"], r["tool"], r["args"][:500]): r["args"]
        for r in pickle.load(open(R.W / "r5_calls.pkl", "rb"))}
out = {}
for name, rows in (("train", tr), ("test", te)):
    c, ratio, strata = collections.Counter(), [], collections.Counter()
    for r in rows:
        if r["tool"] != "terminal":
            continue
        d = json.loads(full[(r["profile"], r["sid"], r["ts"], r["tool"], r["args"])])
        v = [float(a) * R.UNIT[u] for a, u in R.ANY_SLEEP.findall(d["command"])]
        c["rule_fires"] += R.flag(r)
        if not v:
            continue
        c["terminal_with_sleep_literal"] += 1
        if r["info"][0]:
            c["background"] += 1
            continue
        lim = r["info"][1]
        ratio.append(sum(v) / lim)
        c["fg_max_ge_limit"] += max(v) >= lim
        if sum(v) >= lim:
            c["fg_sum_ge_limit"] += 1
            strata[r["info"][2]] += 1
    q = sorted(ratio)
    out[name] = {**c, "sum_ge_limit_by_stratum": dict(strata), "fg_n": len(q),
                 "sum_over_limit_p50_p90_p99_max": [round(q[int(len(q) * p)], 3) for p in (.5, .9, .99)]
                 + [round(q[-1], 3)]}
print(json.dumps(out, indent=1))
Path(__file__).with_name("r88_post.json").write_text(json.dumps(out, indent=1))
