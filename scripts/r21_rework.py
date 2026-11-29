"""r21: rework calls after a correction vs fire cost per catch. Prereg: notes/r21_prereg.md. No hermes calls, writes only results/."""
import sys, json
from pathlib import Path
import numpy as np
sys.path.insert(0, "/Volumes/sandbox/tek/rsi-lab/wt/tokenomics/sidecar")
from rsi_sidecar import harness as H, __main__ as CLI, labels as L

ROOT = Path("/Volumes/sandbox/tek/rsi-lab/wt/tokenomics")
work = Path("/Volumes/sandbox/tek/rsi-lab/work/tokenomics")
RES = Path("/Volumes/sandbox/tek/rsi-lab/tracks/tokenomics/results")
src = (ROOT / "__init__.py").read_text()
ns = {}
exec(src[src.index("MUTATION_TOOLS"):src.index("def arm_of")], ns)
ev = ns["evidence_present"]
turns = CLI.turns_of(work)
d = H.load(work, turns, L.load(work / "labels.json"))
T, y, te = d.turns, d.y, d.test
n = len(T)
sid = np.array([t.sid for t in T])
# following turn: next turn in the same sid whose ask is this turn's `next`
foll = np.full(n, -1)
for i in range(n - 1):
    if T[i + 1].sid == T[i].sid and T[i + 1].ask.strip() == T[i].next.strip():
        foll[i] = i + 1
ntools = np.array([len(t.tools) for t in T], float)
hermes = np.array([t.agent == "hermes" for t in T]) & te
w = np.array([hermes[i] and not ev(list(T[i].tools), "run") for i in range(n)])
A_f, A_c = int(w.sum()), int((w & (y == 1)).sum())
fpc = A_f / A_c
bar = fpc * 6.92
print("n", n, "test", int(te.sum()), "hermes test", int(hermes.sum()), "would-fire", A_f, "catches", A_c, "fires/catch %.3f bar %.2f" % (fpc, bar))
rng = np.random.default_rng(0)
out = {"would_fire": A_f, "catches": A_c, "fires_per_catch": fpc, "bar": bar}
for name, m in [("primary_wouldfire_catches", w & (y == 1)), ("all_test_positives", te & (y == 1)),
                ("control_uncorrected_test_with_following", te & (y == 0))]:
    idx = np.where(m)[0]
    has = foll[idx] >= 0
    cov = has.mean()
    print(name, "n", len(idx), "coverage of following turn %.3f" % cov)
    ii = idx[has]
    v = ntools[foll[ii]]
    ids = sorted(set(sid[ii]))
    by = {u: v[sid[ii] == u] for u in ids}
    bs = []
    for _ in range(2000):
        pick = np.concatenate([by[u] for u in rng.choice(ids, len(ids))])
        bs.append(pick.mean())
    ci = np.percentile(bs, [2.5, 97.5])
    r = {"n": len(idx), "coverage": float(cov), "n_follow": int(has.sum()), "mean": float(v.mean()), "median": float(np.median(v)),
         "ci": ci.tolist(), "sids": len(ids)}
    out[name] = r
    print("  ", json.dumps(r))
# context: same-turn tools of the corrected turn itself
for name, m in [("primary_own_tools", w & (y == 1))]:
    print(name, "mean own tools %.2f" % ntools[m].mean())
(RES / "r21_rework.json").write_text(json.dumps(out, indent=1))
