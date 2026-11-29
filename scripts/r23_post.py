"""r23 post hoc (not preregistered): per-class and per-profile hits at the same 10% cut; excl kevin_header."""
import runpy, json, collections
import numpy as np
from pathlib import Path
import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    g = runpy.run_path("/Volumes/sandbox/tek/rsi-lab/wt/failures/scripts/r23_run.py")
new, y, p, prior = g["new"], g["y"], g["p"], g["prior"]
k = max(1, int(len(p) * 0.10))
fl = np.zeros(len(p), bool); fl[np.argsort(-p)[:k]] = True
fp = np.zeros(len(p), bool); fp[np.argsort(-prior)[:k]] = True
out = {"fires": int(k), "lr_hits": int((fl & y).sum()), "prior_hits": int((fp & y).sum())}
cls = collections.defaultdict(lambda: [0, 0, 0])
for r, yy, a, b in zip(new, y, fl, fp):
    if yy:
        c = cls[r["cls"]]
        c[0] += 1
        c[1] += int(a)
        c[2] += int(b)
out["per_class[n, lr_hit, prior_hit]"] = dict(cls)
prof = collections.defaultdict(lambda: [0, 0, 0, 0])
for r, yy, a, b in zip(new, y, fl, fp):
    c = prof[r["profile"]]
    c[0] += 1
    c[1] += int(yy)
    c[2] += int(a and yy)
    c[3] += int(b and yy)
out["per_profile[calls, pos, lr_hit, prior_hit]"] = dict(prof)
nk = np.array([r["cls"] != "kevin_header" for r in new])
yk = y & nk
out["excl_kevin_header"] = {"pos": int(yk.sum()), "lr": float((fl & yk).sum() / yk.sum()), "prior": float((fp & yk).sum() / yk.sum())}
sl = np.array([r["cls"] in ("approval_timeout", "tool_timeout") for r in new])
out["slow"] = {"pos": int(sl.sum()), "lr_hit": int((fl & sl).sum()), "prior_hit": int((fp & sl).sum())}
Path("/Volumes/sandbox/tek/rsi-lab/tracks/failures/results/r23_post.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
