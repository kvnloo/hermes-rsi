"""R7 validity check: is tools==[] a real zero-tool turn? By month: n, zero share, correction rates among evidence-missing."""
import json, ast, sys
sys.path.insert(0, "/Volumes/sandbox/tek/rsi-lab/wt/velocity/scripts")
from r6_common import WORK, ev

lab = json.loads((WORK / "labels.json").read_text())
M = {}
S = []
for l in open(WORK / "turns.jsonl"):
    r = json.loads(l)
    if r["agent"] != "hermes" or r["key"] not in lab:
        continue
    t = r["tools"]
    if isinstance(t, str):
        t = ast.literal_eval(t)
    m = r["started"][:7]
    d = M.setdefault(m, dict(n=0, zero=0, zy=0, ty=0, tn=0))
    d["n"] += 1
    if not ev(t, "lookup"):
        if len(t) == 0:
            d["zero"] += 1; d["zy"] += lab[r["key"]]
            if len(S) < 6 and (m not in ("2026-07",) or len(S) < 3):
                S.append((m, r["ask"][:90], r["reply"][:140]))
        else:
            d["tn"] += 1; d["ty"] += lab[r["key"]]
for m in sorted(M):
    d = M[m]
    print(m, "n", d["n"], "zero-miss", d["zero"], "rate", round(d["zy"] / d["zero"], 3) if d["zero"] else None,
          "tool-miss", d["tn"], "rate", round(d["ty"] / d["tn"], 3) if d["tn"] else None)
for s in S:
    print(s)
