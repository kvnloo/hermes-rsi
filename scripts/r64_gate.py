import gzip, json, sys, time, collections
sys.path.insert(0, "/Volumes/sandbox/tek/rsi-lab/wt/failures/sidecar")
from pathlib import Path
from rsi_sidecar import toolfail as T

W = Path("/Volumes/sandbox/tek/rsi-lab/work/failures")
r60 = [json.loads(l) for l in gzip.open(W / "r60_rows.jsonl.gz", "rt")]
r60max = max(r["started"] for r in r60)
r60ts = max(r["ts"] for r in r60)
end = time.time() - 3600
rows = []
for p in ("tek", "poteto", "pc"):
    rows += T.extract(str(Path.home() / ".hermes/profiles" / p / "state.db"), p)
new = [r for r in rows if r["started"] > r60max and r["ts"] <= end]
seen = set()
c = collections.Counter()
n = 0
for r in sorted(new, key=lambda r: r["ts"]):
    n += 1
    if r["cls"]:
        k = (r["profile"], r["sid"], r["cls"])
        if k in seen:
            continue
        seen.add(k)
        c[r["cls"]] += 1
print("r60 rows", len(r60), "r60max started", r60max, "ts max", r60ts)
print("fresh calls", n, "first-pos", sum(c.values()), dict(c))
