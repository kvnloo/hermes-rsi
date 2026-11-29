"""r23 size gate: counts only. Rows after the frozen snapshot's `until`, from sessions starting after it."""
import json, sys, time, collections
sys.path.insert(0, "/Volumes/sandbox/tek/rsi-lab/wt/failures/sidecar")
from pathlib import Path
from rsi_sidecar import toolfail as T
sp = json.load(open("/Volumes/sandbox/tek/rsi-lab/work/failures/toolfail_split.json"))
now = time.time()
tot = collections.Counter()
for p in ("tek", "poteto", "pc"):
    rows = T.extract(str(Path.home() / ".hermes/profiles" / p / "state.db"), p)
    new = [r for r in rows if r["ts"] > sp["until"]]
    newsess = [r for r in new if r["started"] > sp["until"]]
    f = [r for r in newsess if r["cls"]]
    print(p, "all", len(rows), "ts>until", len(new), "sess started>until", len(newsess), "fails", len(f),
          "max ts age h", (now - max(r["ts"] for r in rows)) / 3600)
    tot["calls"] += len(newsess)
    tot["fails"] += len(f)
print(dict(tot), "window h", (now - sp["until"]) / 3600)
# gate 2: first-in-session class positives, window ends 1 h before now
end = now - 3600
seen = set(); pos = 0; calls = 0; sess = set()
allrows = []
for p in ("tek", "poteto", "pc"):
    allrows += T.extract(str(Path.home() / ".hermes/profiles" / p / "state.db"), p)
for r in sorted(allrows, key=lambda r: r["ts"]):
    if r["started"] > sp["until"] and r["ts"] <= end:
        calls += 1
        sess.add((r["profile"], r["sid"]))
        if r["cls"]:
            k = (r["profile"], r["sid"], r["cls"])
            if k not in seen:
                pos += 1
            seen.add(k)
print("gate2 calls", calls, "sessions", len(sess), "first-in-session positives", pos)
