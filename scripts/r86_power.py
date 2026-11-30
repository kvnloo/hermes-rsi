"""r86 POST HOC: A/B sample size for the repeat-block endpoint (0.42 -> 0.30, two-sided .05, power .8)."""
import datetime as dt
import gzip
import json
from pathlib import Path

W = Path("/Volumes/sandbox/tek/rsi-lab/work/failures")
sp = json.loads((W / "toolfail_split.json").read_text())
rows = [json.loads(l) for l in gzip.open(W / "toolfail_rows.jsonl.gz", "rt")]
u = {}
for r in rows:
    if r["ts"] <= sp["until"] and r["started"] >= sp["cutoff"] and r["cls"] == "live_guard":
        k = (r["profile"], r["sid"])
        u[k] = min(r["ts"], u.get(k, r["ts"]))
t = sorted(u.values())
ts = [r["ts"] for r in rows if r["ts"] <= sp["until"] and r["started"] >= sp["cutoff"]]
days = (sp["until"] - sp["cutoff"]) / 86400
p1, p2 = 0.42, 0.30
pb = (p1 + p2) / 2
n = (1.96 * (2 * pb * (1 - pb)) ** 0.5 + 0.8416 * (p1 * (1 - p1) + p2 * (1 - p2)) ** 0.5) ** 2 / (p1 - p2) ** 2
f = lambda x: dt.datetime.fromtimestamp(x, dt.timezone.utc).isoformat(timespec="minutes")
print("units", len(t), "first unit", f(t[0]), "last", f(t[-1]), "test window", f(min(ts)), "->", f(max(ts)))
print("window days", round(days, 2), "units/day over window", round(len(t) / days, 1),
      "units/day over unit span", round(len(t) / ((t[-1] - t[0]) / 86400), 1))
print("n per arm", round(n), "days over window rate", round(2 * n / (len(t) / days), 1))
by = {}
for x in t:
    by[f(x)[:10]] = by.get(f(x)[:10], 0) + 1
print(by)
