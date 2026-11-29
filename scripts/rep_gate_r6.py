"""R6 gate check, TRAIN rows only: share of slow-class hours that are within-session repeats (an earlier same-class
failure had RETURNED before this call was issued). Usage: python -I rep_gate_r6.py"""
import json, pickle
from pathlib import Path
from collections import defaultdict
W = Path("/Volumes/sandbox/tek/rsi-lab/work/failures")
rows = pickle.load(open(W / "r5_calls.pkl", "rb"))
sp = json.loads((W / "toolfail_split.json").read_text())
tr = [r for r in rows if r["cts"] <= sp["until"] and r["started"] < sp["cutoff"]]
by = defaultdict(list)
for r in tr:
    by[(r["profile"], r["sid"])].append(r)
for cls in ("approval_timeout", "tool_timeout"):
    n = rep = same = 0
    h = hrep = hsame = 0.0
    for k, rs in by.items():
        fails = [r for r in rs if r["cls"] == cls]
        for r in fails:
            prior = [p for p in fails if p is not r and (p["rts"] or 9e18) <= (r["cts"] or 0)]
            g = r["gap"] / 3600
            n += 1; h += g
            if prior:
                rep += 1; hrep += g
                if any(p["tool"] == r["tool"] for p in prior):
                    same += 1; hsame += g
    print(cls, "fails", n, "hours", round(h, 1), "repeat calls", rep, "hours", round(hrep, 1),
          "share_h", round(hrep / max(h, 1e-9), 3), "same-tool share_h", round(hsame / max(h, 1e-9), 3))
