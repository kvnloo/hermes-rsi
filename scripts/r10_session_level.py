"""r10 post hoc (advisor): same as r10_labelcurve but subsample whole SESSIONS. Usage: r10_session_level.py <work>"""
import sys
from pathlib import Path
import numpy as np

src = open(Path(__file__).with_name("r10_labelcurve.py")).read().split("res = {}")[0]
exec(compile(src, "r10", "exec"))
sids = np.array([t.sid for t in d.turns])
usid = np.unique(sids[tri])
for variant in ("base", "base+hist"):
    for frac in (0.25, 0.5):
        vals = []
        for s in range(10):
            rng = np.random.default_rng(s)
            keep = set(rng.choice(usid, int(len(usid) * frac), replace=False))
            sub = np.array([i for i in tri if sids[i] in keep])
            vals.append(gate(sub, variant))
        v = np.array(vals)
        print(variant, frac, "sessions", len(usid), "n~", len(sub), "auc %.3f sd %.3f rec %.3f sd %.3f" % (v[:, 0].mean(), v[:, 0].std(), v[:, 1].mean(), v[:, 1].std()))
