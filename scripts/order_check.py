"""R3 check: is file order within a sid the real turn order? Fraction of consecutive kept turns where T[i].next matches T[i+1].ask (fwd) vs reversed."""
import sys, collections
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sidecar"))
from rsi_sidecar import labels as L
from rsi_sidecar.__main__ import turns_of

work = Path(sys.argv[1])
lab = L.load(work / "labels.json")
T = [t for t in turns_of(work) if t.key in lab]
by = collections.defaultdict(list)
for t in T:
    by[t.sid].append(t)


def norm(s):
    return " ".join((s or "").split())[:80]


fw = bw = tot = 0
for ts in by.values():
    for a, b in zip(ts, ts[1:]):
        tot += 1
        fw += norm(a.next) != "" and norm(a.next) == norm(b.ask)
        bw += norm(b.next) != "" and norm(b.next) == norm(a.ask)
print({"pairs": tot, "forward_match": fw, "reverse_match": bw, "fwd_frac": fw / max(tot, 1), "rev_frac": bw / max(tot, 1)})
