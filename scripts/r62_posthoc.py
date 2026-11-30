"""POST HOC (not preregistered): OVR-alone tool_timeout recall on the frozen test split at k and k/2."""
import runpy, sys
src = open("/Volumes/sandbox/tek/rsi-lab/wt/failures/scripts/r62_run.py").read().split("res = {")[0]
g = {}
exec(compile(src, "r62_run_head", "exec"), g)
np, T = g["np"], g["T"]
rows = g["te"]
f = g["first"](rows)
keep = f | np.array([r["cls"] is None for r in rows])
rr = [r for r, k in zip(rows, keep) if k]
Xr = g["vec"].transform([T.text(r) for r in rr])
po = g["m_ovr"].predict_proba(Xr)[:, 1]
pp = g["m_pool"].predict_proba(Xr)[:, 1]
cls = np.array([r["cls"] or "" for r in rr])
m = cls == "tool_timeout"
k = int(0.10 * len(rr))
for name, s in (("ovr", po), ("pooled", pp)):
    for kk in (k, k // 2):
        top = np.argsort(-s)[:kk]
        print(name, "k", kk, "tool_timeout hits", int(m[top].sum()), "of", int(m.sum()), "recall", m[top].sum() / m.sum())
