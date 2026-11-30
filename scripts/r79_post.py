# POST HOC (after r79 numbers seen); verdict unchanged. Reuses r79_run.py state.
import io, contextlib, json, collections
import numpy as np
buf = io.StringIO()
g = {}
with contextlib.redirect_stdout(buf):
    exec(compile(open("/Volumes/sandbox/tek/rsi-lab/wt/failures/scripts/r79_run.py").read(), "r79_run", "exec"), g)
pos, ctrl = g["pos"], g["ctrl"]
out = {}
for sp in ["train", "te"]:
    P = [p for p in pos if p["split"] == sp]
    C = [c for c in ctrl if c[0] == sp]
    mix = collections.Counter((p["tool"], p["src"]) for p in P)
    cn = collections.Counter(); co = collections.defaultdict(collections.Counter)
    for c in C:
        cn[c[2]] += 1; co[c[2]][c[3]] += 1
    d = {}
    for o in g["OUTC"]:
        d[o] = sum(m * co[cell][o] / cn[cell] for cell, m in mix.items() if cn[cell]) / sum(m for cell, m in mix.items() if cn[cell])
    pr = collections.Counter(p["out"] for p in P)
    out[sp] = {"ctrl_out": d, "pos_out": {o: pr[o] / len(P) for o in g["OUTC"]},
               "gap_lt1s": float(np.mean([p["gap"] is not None and p["gap"] < 1 for p in P])),
               "gap_none_missing": sum(p["gap"] is None for p in P),
               "gap_by_cls_h": {c: sum(p["gap"] for p in P if p["cls"] == c and p["gap"] is not None) / 3600 for c in g["SLOW"]},
               "gap_median_s_by_cls": {c: float(np.median([p["gap"] for p in P if p["cls"] == c and p["gap"] is not None])) for c in g["SLOW"]}}
json.dump(out, open("/Volumes/sandbox/tek/rsi-lab/wt/failures/results/r79_post.json", "w"), indent=1)
print(json.dumps(out, indent=1))
