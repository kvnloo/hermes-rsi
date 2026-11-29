"""r28 post hoc (not preregistered): earlier-block state over ALL kh rows; unflagged blocks by tool/source; window start."""
import gzip, json, sys, collections, datetime
sys.dont_write_bytecode = True
import numpy as np
from pathlib import Path
W = Path("/Volumes/sandbox/tek/rsi-lab/work/failures")
allr = [json.loads(l) for l in gzip.open(W / "r28_rows.jsonl.gz", "rt")]
t0 = min(r["ts"] for r in allr if r["kh"])
print("t0", datetime.datetime.fromtimestamp(t0, datetime.timezone.utc).isoformat())
rows = [r for r in allr if r["ts"] >= t0]
print("calls tool in window", len(rows), "flagged", sum(r["flag"] for r in rows), "blocks", sum(r["kh"] for r in rows),
      "unflagged blocks", sum(r["kh"] and not r["flag"] for r in rows))
print("unflagged blocks by (tool,source)", dict(collections.Counter((r["tool"], r["source"]) for r in rows if r["kh"] and not r["flag"])))
by = collections.defaultdict(list)
for r in rows:
    if r["flag"] or r["kh"]:
        by[(r["profile"], r["sid"])].append(r)
out = []
for v in by.values():
    v.sort(key=lambda r: r["ts"]); seen = False; a = [0, 0, 0, 0]
    for r in v:
        if seen: a[0] += 1; a[1] += r["kh"]
        else: a[2] += 1; a[3] += r["kh"]
        seen = seen or r["kh"]
    out.append(a)
a = np.array(out, float); s = a.sum(0)
rng = np.random.default_rng(28); rat = []
for _ in range(2000):
    q = a[rng.integers(0, len(a), len(a))].sum(0)
    if q[0] and q[2] and q[3]: rat.append((q[1] / q[0]) / (q[3] / q[2]))
print(f"flagged-or-blocked calls, state over all kh: sessions {len(a)} after {s[1]/s[0]:.3f} (n={int(s[0])}) vs none-yet {s[3]/s[2]:.3f} (n={int(s[2])}) ratio {s[1]/s[0]/(s[3]/s[2]):.2f} CI {np.percentile(rat,2.5):.2f}..{np.percentile(rat,97.5):.2f}")
print("sessions with first flagged-or-blocked call a block:", sum(1 for v in by.values() if sorted(v, key=lambda r: r['ts'])[0]['kh']), "of", len(by))
