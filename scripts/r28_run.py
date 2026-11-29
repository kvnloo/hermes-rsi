"""r28 outcome per scripts/r28_prereg.md. Reads work/failures/r28_rows.jsonl.gz."""
import gzip, json, sys, collections
sys.dont_write_bytecode = True
import numpy as np
from pathlib import Path
W = Path("/Volumes/sandbox/tek/rsi-lab/work/failures")
rows = [json.loads(l) for l in gzip.open(W / "r28_rows.jsonl.gz", "rt")]
t0 = min(r["ts"] for r in rows if r["kh"])
rows = [r for r in rows if r["flag"] and r["ts"] >= t0]
blocks = sum(r["kh"] for r in rows)
sess = {(r["profile"], r["sid"]) for r in rows if r["kh"]}
print("flagged calls", len(rows), "blocks", blocks, "block sessions", len(sess))
if blocks < 100 or len(sess) < 20:
    print("GATE FAIL"); sys.exit()


def stats(rs, key=lambda r: True):
    """per session: [calls_after_block, blocks_after, calls_before, blocks_before]"""
    by = collections.defaultdict(list)
    for r in rs:
        if key(r):
            by[(r["profile"], r["sid"])].append(r)
    out = []
    for v in by.values():
        v.sort(key=lambda r: r["ts"])
        seen = False
        a = [0, 0, 0, 0]
        for r in v:
            if seen:
                a[0] += 1; a[1] += r["kh"]
            else:
                a[2] += 1; a[3] += r["kh"]
            seen = seen or r["kh"]
        out.append(a)
    return np.array(out, float)


def rate(a):
    s = a.sum(0)
    return (s[1] / s[0] if s[0] else np.nan), (s[3] / s[2] if s[2] else np.nan)


def run(label, rs, key=lambda r: True):
    a = stats(rs, key)
    pa, pb = rate(a)
    rng = np.random.default_rng(28)
    rat = []
    for _ in range(2000):
        s = a[rng.integers(0, len(a), len(a))].sum(0)
        if s[0] and s[2] and s[3]:
            rat.append((s[1] / s[0]) / (s[3] / s[2]))
    lo, hi = np.percentile(rat, [2.5, 97.5])
    print(f"{label}: sessions {len(a)} P(block|earlier block) {pa:.3f} (n={int(a[:,0].sum())}) vs none-yet {pb:.3f} (n={int(a[:,2].sum())}) ratio {pa/pb:.2f} CI {lo:.2f}..{hi:.2f}")


run("primary", rows)
run("sensitivity no-header-text calls only", rows, lambda r: r["kh"] or not r["hdr"])
