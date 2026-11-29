"""R6 TRAIN-ONLY mining: precision/hours-covered of each trigger definition for slow-class calls. Picks the definition by
highest precision subject to >=100 train fires and >=15% of train slow hours. Usage: python -I rep_mine_r6.py"""
import numpy as np
import rep_common_r6 as C
tr, _ = C.load()
y = np.array([r["cls"] in C.SLOW for r in tr]); g = np.array([r["gap"] for r in tr]) / 3600
T = C.triggers(tr)
print("train calls", len(tr), "slow", int(y.sum()), "hours", round(float(g[y].sum()), 1))
for d, f in T.items():
    f = np.array(f); h = f & y
    print(d, "fires", int(f.sum()), "hits", int(h.sum()), "prec", round(h.sum() / max(1, f.sum()), 3), "hours", round(float(g[h].sum()), 1), "cov", round(float(g[h].sum() / g[y].sum()), 3))
