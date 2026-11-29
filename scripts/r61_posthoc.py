import gzip, json
from pathlib import Path
W = Path("/Volumes/sandbox/tek/rsi-lab/work/failures")
sp = json.load(open(W / "toolfail_split.json"))
rd = lambda p: [json.loads(l) for l in gzip.open(p, "rt")]
allr = rd(W / "toolfail_rows.jsonl.gz")
te = [r for r in allr if r["ts"] <= sp["until"] and r["started"] >= sp["cutoff"]]
r60 = rd(W / "r60_rows.jsonl.gz")
r23 = rd(W / "r23_rows.jsonl.gz")
for n, rows in (("test", te), ("r60", r60), ("r23", r23)):
    pos = sum(r["cls"] is not None for r in rows)
    print(n, "calls", len(rows), "all-call positives", pos, "share", round(pos / len(rows), 4),
          "sessions", len({(r["profile"], r["sid"]) for r in rows}),
          "min started", min(r["started"] for r in rows), "max started", max(r["started"] for r in rows))
print("until", sp["until"], "cutoff", sp["cutoff"])
print("r23 min started > until:", min(r["started"] for r in r23) > sp["until"])
print("r60 min started > r23 max started:", min(r["started"] for r in r60) > max(r["started"] for r in r23))
